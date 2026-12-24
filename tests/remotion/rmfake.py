"""Helpers: a temporary studio with a Remotion film, and a fake renderer (ffmpeg colour clips) so the fix logic runs
without Chrome or a GPU."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RM = ROOT / "tools" / "remotion"
sys.path.insert(0, str(RM))
sys.path.insert(0, str(ROOT / "tools"))

import engine  # noqa: E402
import film as F  # noqa: E402

COLORS = {"S1": "red", "S2": "blue", "S3": "green"}
COUNT = {"video_frames": 0, "audio": 0, "fail_after": None}     # specs/050: what the fake renderer was asked to do


def make_film(base: Path, name="demo", shots=(("S1", 0, 30), ("S2", 30, 60), ("S3", 60, 90))) -> Path:
    d = base / "films" / name
    shutil.copytree(RM / "template" / "episode", d / "episode")
    (d / "public").mkdir()
    (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": name, "fps": 30}))
    tl = {"slug": name, "title": "T", "fps": 30, "total": shots[-1][2], "fx": [], "audio": {},
          "segments": [{"shot": s, "a": a, "b": b, "t0": 0, "t1": b - a} for s, a, b in shots],
          "shots": [{"id": s, "size": "wide", "key": 0, "len": b - a, "first": a} for s, a, b in shots]}
    (d / "episode" / "timeline.json").write_text(json.dumps(tl))
    src = "import React from 'react';\n" + "".join(
        f"export const {s}: React.FC = () => <g />; // {COLORS.get(s, 'gray')}\n" for s, _, _ in shots)
    (d / "episode" / "shots.tsx").write_text(src)
    return d


def color_of(doc, frame):
    for s in doc["timeline"]["segments"]:
        if s["a"] <= frame < s["b"]:
            src = (doc["dir"] / "episode" / "shots.tsx").read_text()
            for line in src.splitlines():
                if line.startswith(f"export const {s['shot']}:"):
                    return line.split("// ")[-1].strip()
    return "black"


def fake_run(doc, jobs, br=None, on_line=None):
    """Draw each job with ffmpeg: a shot's frames in the colour written after its export in shots.tsx."""
    done = []
    for j in jobs:
        if COUNT["fail_after"] is not None:
            if COUNT["fail_after"] <= 0:
                raise F.RmError("check", "render failed: fake stop")
            COUNT["fail_after"] -= 1
        COUNT["audio" if j["kind"] == "audio" else "video_frames"] += 1 if j["kind"] == "audio" else \
            (j["to"] - j["from"] + 1 if j["kind"] == "video" else 0)
        out = Path(j["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        if j["kind"] == "audio":
            dur = doc["timeline"]["total"] / doc["fps"]
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f=440:d={dur}", "-c:a", "aac", str(out)], check=True)
        elif j["kind"] == "video":
            parts, f = [], j["from"]
            while f <= j["to"]:
                c = color_of(doc, f)
                n = 1
                while f + n <= j["to"] and color_of(doc, f + n) == c:
                    n += 1
                parts.append((c, n))
                f += n
            inputs, filt = [], ""
            for i, (c, n) in enumerate(parts):
                inputs += ["-f", "lavfi", "-i", f"color=c={c}:s=320x180:r=30:d={n / 30}"]
                filt += f"[{i}:v]"
            filt += f"concat=n={len(parts)}:v=1:a=0[v]"
            keys = ["-force_key_frames", "expr:" + "+".join(f"eq(n,{k})" for k in [0, *(j.get("keys") or [])]),
                    "-x264-params", "scenecut=0:open-gop=0"]
            subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", filt, "-map", "[v]",
                            "-frames:v", str(j["to"] - j["from"] + 1), "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_trc", "bt709",
                            "-color_primaries", "bt709", *keys, str(out)], check=True)
        done.append({"done": str(out), "frames": (j["to"] - j["from"] + 1) if j["kind"] == "video" else 0})
        if on_line:
            on_line(done[-1])
    return done


class FakeEngine:
    """Context: fake renderer and browser, STUDIO_DATA in a temp folder."""
    def __enter__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="rmtest-"))
        self.old = engine.run, engine.browser, os.environ.get("STUDIO_DATA")
        engine.run = fake_run
        COUNT.update(video_frames=0, audio=0, fail_after=None)
        engine.browser = lambda *a, **k: {"browser": "", "gl": None, "renderer": "fake"}
        os.environ["STUDIO_DATA"] = str(self.tmp / "data")
        return self.tmp

    def __exit__(self, *a):
        engine.run, engine.browser, data = self.old
        if data is None:
            os.environ.pop("STUDIO_DATA", None)
        else:
            os.environ["STUDIO_DATA"] = data
        shutil.rmtree(self.tmp, ignore_errors=True)


def frame_md5(video) -> list:
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-f", "framemd5", "-"], capture_output=True, text=True)
    return [l.split(",")[-1].strip() for l in r.stdout.splitlines() if l and not l.startswith("#")]


def add_sound(d: Path, name="demo", secs=3) -> None:
    """specs/050: timeline "audio" with voice, sfx and music files in public/ (silence made by ffmpeg)."""
    for k in ("voice", "sfx", "music"):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono", "-t", str(secs),
                        str(d / "public" / f"{k}.wav")], check=True)
    p = d / "episode" / "timeline.json"
    tl = json.loads(p.read_text())
    tl["audio"] = {"voice": f"{name}/voice.wav", "sfx": f"{name}/sfx.wav", "music": f"{name}/music.wav",
                   "voiceVol": 0.8, "sfxVol": 0.3, "musicVol": 0.1}
    p.write_text(json.dumps(tl))
