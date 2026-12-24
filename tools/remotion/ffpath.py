"""The fframes render path of a Remotion film (specs/082): its video jobs drawn without Chrome.

film.json "renderer": "fframes" → engine.browser(doc) returns {"path": "fframes", ...} and engine.run() sends the
film's video jobs here: Node draws each frame of the composition as SVG (tools/remotion/svg/, research R2, R3) into
<win_dir>\\jobs\\<film>\\<job>\\svg, studio-ff (tools/fframes/) draws them on the GPU on the Windows side and encodes one
H.264 clip per job (research R6), the clip is moved to the job's output and the frames are removed. The audio job is an
ffmpeg mix of the timeline's sound files (research R8) when the film's own code plays no <Audio>.
"""
import atexit
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import film as F
import stage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(F.ROOT / "tools" / "fframes"))
sys.path.insert(0, str(F.ROOT / "tools"))
import ff  # noqa: E402
from ae import splice  # noqa: E402

SVG = HERE / "svg"
ENCODER = "nvenc"     # specs/083 R1: the LGPL FFmpeg of the app has NVENC, not libx264; one encoder for every part
STAGES = {"svg": 0.0, "transfer": 0.0, "draw": 0.0, "sound": 0.0}     # seconds, summed for the render record
_STATE = {"lock": None, "gpu": None, "bundles": {}}


def available() -> bool:
    return ff.available()


def notice() -> str:
    return "fast path not available on this machine: rendering with Remotion"


def _err(e: "ff.FFError") -> F.RmError:
    code = {"software": "software", "deps": "deps", "bad": "bad"}.get(e.code, "check")
    return F.RmError(code, e.message)


def browser(doc: dict) -> dict:
    """Check every part before anything is drawn (FR-004, SC-006), take the lock for this process, and answer like
    engine.browser(): {"browser": "", "gl": None, "renderer": <GPU>, "path": "fframes"}."""
    if not _STATE["gpu"]:
        st = ff.status()
        if not st["usable"]:
            bad = [p for p in st["parts"] if not p["ok"] and p.get("needed", True)]
            code = "software" if st["exit"] == 3 else "deps"
            raise F.RmError(code, "the fast path cannot run: " + "; ".join(f"{p['name']}: {p['info']} → {p['fix']}" for p in bad))
        gpu = next((p["info"] for p in st["parts"] if p["name"] == "gpu"), "gpu")
        _STATE["gpu"] = gpu.split(" (")[0]
    if not _STATE["lock"]:
        try:
            _STATE["lock"] = ff.lock(doc["dir"].name)
        except ff.FFError as e:
            raise F.RmError("check", e.message)
        atexit.register(release)
    return {"browser": "", "gl": None, "renderer": _STATE["gpu"], "path": "fframes"}


def release() -> None:
    if _STATE["lock"]:
        ff.unlock(_STATE["lock"])
        _STATE["lock"] = None


def bundle(doc: dict, key: str) -> Path:
    """The film's frames program for Node (svg/build.mjs), one per bundle key."""
    if key in _STATE["bundles"]:
        return _STATE["bundles"][key]
    if os.environ.get("STUDIO_FF_FRAMES_FAKE"):                     # tests: no Node bundle
        return Path("frames.cjs")
    rm = stage.build(doc["dir"], doc["slug"])
    out = rm / ".ffbundle" / key / "frames.cjs"
    if not out.is_file():
        shutil.rmtree(rm / ".ffbundle", ignore_errors=True)
        out.parent.mkdir(parents=True)
        r = subprocess.run(["node", str(SVG / "build.mjs"), str(rm), str(out)], capture_output=True, text=True)
        if r.returncode or not out.is_file():
            raise F.RmError("check", "the frames bundle failed:\n  " + (r.stderr or r.stdout).strip()[-1200:])
    _STATE["bundles"][key] = out
    return out


def shot_at(doc: dict, frame) -> str:
    for s in doc["timeline"].get("segments") or []:
        if frame is not None and s["a"] <= frame < s["b"]:
            return s["shot"]
    return "?"


def frames(doc: dict, prog: Path, a: int, b: int, out: Path, comp: str = None) -> dict:
    """Frames a..b (inclusive) as f<NNNNNN>.svg.gz in `out`; RmError naming the shot on an unsupported thing."""
    cmd = ["node", str(prog), str(a), str(b), str(out)] + (["--id", comp] if comp else [])
    fake = os.environ.get("STUDIO_FF_FRAMES_FAKE")                  # tests: a script writing tiny SVGs
    if fake:
        cmd = [sys.executable, fake, str(a), str(b), str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    rows = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
    row = rows[-1] if rows else {}
    if r.returncode or "error" in row:
        f = row.get("frame")
        if row.get("unsupported"):
            raise F.RmError("check", f"{shot_at(doc, f)} (frame {f}): {row['error']}; draw it in SVG or render this "
                                     f"film with Remotion (remove \"renderer\" from film.json)")
        raise F.RmError("check", f"drawing the frames failed at frame {f}: {row.get('error') or r.stderr.strip()[-600:]}")
    return row


def _tag_sar(src: Path, out: Path) -> None:
    """Copy a clip, writing square pixels (SAR 1:1) into its H.264 header: fframes leaves the aspect ratio unset, and
    splice.py copies the old video only when a new shot's stream parameters equal the old ones (a fix would encode
    the whole film again). No new encode: the bitstream filter rewrites the header only."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:v", "-c", "copy",
                        "-bsf:v", "h264_metadata=sample_aspect_ratio=1/1", str(out)], capture_output=True, text=True)
    if r.returncode:
        raise F.RmError("check", f"tagging {src.name}: {r.stderr.strip()[-300:]}")


def _size(doc: dict, row: dict) -> tuple:
    return int(row.get("width") or 1920), int(row.get("height") or 1080)


def video(doc: dict, job: dict, key: str, comp: str = None, on_line=None) -> dict:
    """One video job of render.mjs's shape ({"from", "to", "out", "scale"}) on the fast path."""
    return videos(doc, [job], key, comp, on_line)[0]


def videos(doc: dict, jobs: list, key: str, comp: str = None, on_line=None) -> list:
    """Video jobs of render.mjs's shape on the fast path, in one run of studio-ff (T019): Node writes the frames of
    every job into one folder, then each job is one clip (its first frame a key frame: research R6)."""
    if not jobs:
        return []
    prog = bundle(doc, key)
    jd = ff.win_dir() / "jobs" / doc["dir"].name / Path(jobs[0]["out"]).stem
    shutil.rmtree(jd, ignore_errors=True)
    svg = jd / "svg"
    t0 = time.time()
    row, have = {}, set()
    for j in jobs:
        a, b = int(j["from"]), int(j["to"])
        if not set(range(a, b + 1)) <= have:
            row = frames(doc, prog, a, b, svg, comp)
            have |= set(range(a, b + 1))
    t1 = time.time()
    W, H = _size(doc, row)
    scales = {float(j.get("scale") or 1) for j in jobs}
    if len(scales) > 1:
        raise F.RmError("bad", "fast path: jobs of one run must share a scale")
    clips = [{"name": f"c{i}", "from": int(j["from"]), "to": int(j["to"]), "out": ff.to_win(jd / f"c{i}.mp4")}
             for i, j in enumerate(jobs)]
    spec = {"width": W, "height": H, "fps": int(doc["timeline"].get("fps") or doc.get("fps") or 30),
            "frames": ff.to_win(svg), "fonts": ff.to_win(ff.fonts_dir()), "crf": int(jobs[0].get("crf") or 16),
            "preset": "medium", "encoder": ENCODER, "scale": scales.pop(), "total": max(c["to"] for c in clips) + 1, "clips": clips}
    try:
        ff.run_job(spec, jd / "job.json")
    except ff.FFError as e:
        f = getattr(e, "frame", None)
        raise _err(ff.FFError(e.code, e.message + (f" ({shot_at(doc, f)})" if f is not None else "")))
    t2 = time.time()
    done = []
    for i, j in enumerate(jobs):
        a, b, out = int(j["from"]), int(j["to"]), Path(j["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        tmp = out.with_suffix(".part.mp4")
        _tag_sar(jd / f"c{i}.mp4", tmp)
        n = splice.frame_count(tmp)
        if n != b - a + 1:
            tmp.unlink(missing_ok=True)
            raise F.RmError("check", f"{out.name}: {n} frames drawn, {b - a + 1} asked")
        tmp.replace(out)
        done.append({"done": str(out), "frames": b - a + 1})
        if on_line:
            on_line(done[-1])
    shutil.rmtree(jd, ignore_errors=True)
    STAGES["svg"] += t1 - t0
    STAGES["draw"] += t2 - t1
    STAGES["transfer"] += time.time() - t2
    return done


def sound_files(doc: dict) -> list:
    """[(path, volume)] of the timeline's voice, sfx and music (research R8); RmError when a file is missing."""
    a = doc["timeline"].get("audio") or {}
    pre = doc["slug"] + "/"
    out = []
    for k in ("voice", "sfx", "music"):
        rel = a.get(k)
        if not rel:
            continue
        p = doc["dir"] / "public" / (rel[len(pre):] if rel.startswith(pre) else rel)
        if not p.is_file():
            raise F.RmError("bad", f"timeline audio {k}: {p} is missing")
        out.append((p, float(a.get(f"{k}Vol", 1) if a.get(f"{k}Vol") is not None else 1)))
    return out


def sound_cmd(doc: dict, out: Path) -> list:
    tl = doc["timeline"]
    secs = tl["total"] / (tl.get("fps") or doc.get("fps") or 30)
    files = sound_files(doc)
    if not files:
        return ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{secs:.6f}",
                "-c:a", "aac", "-b:a", "320k", str(out)]
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p, _ in files:
        cmd += ["-i", str(p)]
    pre = ";".join(f"[{i}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v:.6f}[a{i}]"
                   for i, (_, v) in enumerate(files))
    mix = "".join(f"[a{i}]" for i in range(len(files)))
    # Remotion plays each file from frame 0 and the film's sound lasts the whole film: pad, then cut at its length
    flt = (f"{pre};{mix}amix=inputs={len(files)}:normalize=0:duration=longest," if len(files) > 1 else f"{pre};[a0]") + \
        f"apad=whole_dur={secs:.6f}[m]"
    return cmd + ["-filter_complex", flt, "-map", "[m]", "-t", f"{secs:.6f}", "-ar", "48000", "-ac", "2",
                  "-c:a", "aac", "-b:a", "320k", str(out)]


def sound(doc: dict, out: Path):
    """The film's sound mixed by ffmpeg, or None when its own code plays sound (then Remotion's audio pass runs)."""
    if not F.audio_cacheable(doc):
        return None
    t0 = time.time()
    r = subprocess.run(sound_cmd(doc, Path(out)), capture_output=True, text=True)
    if r.returncode:
        raise F.RmError("check", f"sound mix failed: {r.stderr.strip()[-400:]}")
    STAGES["sound"] += time.time() - t0
    return {"done": str(out), "frames": 0}


def stages() -> dict:
    return {k: round(v, 1) for k, v in STAGES.items()}
