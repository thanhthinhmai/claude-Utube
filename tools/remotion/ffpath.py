"""The fframes render path of a Remotion film (specs/082): its video jobs drawn without Chrome.

film.json "renderer": "fframes" → engine.browser(doc) returns {"path": "fframes", ...} and engine.run() sends the
film's video jobs here: Node draws each frame of the composition as SVG (tools/remotion/svg/, research R2, R3) into
<win_dir>\\jobs\\<film>\\<job>\\svg, studio-ff (tools/fframes/) draws them on the GPU on the Windows side and encodes one
H.264 clip per job (research R6), the clip is moved to the job's output and the frames are removed. Stills (specs/084)
take the same way as one clip of lossless PNG frames, for every composition of the film (Board, Design, Cam, CamEdge). The audio job is an
ffmpeg mix of the timeline's sound files (research R8) when the film's own code plays no <Audio>.
"""
import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import film as F
import plates
import stage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fframes"))         # the code's own folder: in a job of the app STUDIO_ROOT is the job folder
sys.path.insert(0, str(HERE.parent))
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


RETRY_AFTER = (5, 20)                                    # seconds before a failed clip is tried again, twice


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
    hold(doc)
    return {"browser": "", "gl": None, "renderer": _STATE["gpu"], "path": "fframes"}


def hold(doc: dict) -> None:
    """The fast path's lock for this film, waiting for another film's run; engine.run gives it back after each run, so
    a long-lived process never keeps others out and two films take turns (specs/084 FR-006)."""
    if not _STATE["lock"]:
        try:
            _STATE["lock"] = ff.lock(doc["dir"].name, wait=ff.LOCK_WAIT, say=lambda m: print(m, file=sys.stderr, flush=True))
        except ff.FFError as e:
            raise F.RmError("check", e.message)
        atexit.register(release)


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
    own = F._hash_files(p for p in SVG.iterdir() if p.is_file())[:8]      # a new converter draws with a new bundle (specs/084)
    out = rm / ".ffbundle" / f"{key}-{own}" / "frames.cjs"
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


def where(doc: dict, frame, comp: str = None) -> str:
    """What a frame shows, for an error: its shot, or on the Board and Design (one frame per shot, per sheet) that one."""
    if comp and frame is not None:
        if comp.endswith("Board"):
            ids = [s["id"] for s in doc["timeline"].get("shots") or []]
            return ids[frame] if frame < len(ids) else "?"
        if comp.endswith("Design"):
            return f"model sheet {frame + 1}"
    return shot_at(doc, frame)


def frames(doc: dict, prog: Path, a: int, b: int, out: Path, comp: str = None, only: list = None) -> dict:
    """Frames a..b (inclusive) as f<NNNNNN>.svg.gz in `out`, or the frames of `only` numbered from 0 in its order;
    RmError naming the shot on an unsupported thing."""
    cmd = ["node", str(prog), str(a), str(b), str(out)] + (["--id", comp] if comp else [])
    if only is not None:
        out.mkdir(parents=True, exist_ok=True)
        lst = out.parent / "frames.json"
        lst.write_text(json.dumps(only))
        cmd = ["node", str(prog), "--frames", str(lst), str(out)] + (["--id", comp] if comp else [])
        a, b = 0, len(only) - 1
    fake = os.environ.get("STUDIO_FF_FRAMES_FAKE")                  # tests: a script writing tiny SVGs
    if fake:
        cmd = [sys.executable, fake, str(a), str(b), str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    rows = [json.loads(x) for x in r.stdout.splitlines() if x.strip().startswith("{")]
    row = rows[-1] if rows else {}
    if r.returncode or "error" in row:
        f = row.get("frame")
        if row.get("unsupported"):
            raise F.RmError("check", f"{where(doc, f, comp)} (frame {f}): {row['error']}; draw it in SVG or render this "
                                     f"film with Remotion (remove \"renderer\" from film.json)")
        raise F.RmError("check", f"drawing the frames failed at {where(doc, f, comp)} (frame {f}): {row.get('error') or r.stderr.strip()[-600:]}")
    return row


def shown(doc: dict, svg: Path, shot_of) -> dict:
    """specs/085: the plates of the frames in `svg` ({file number: [src]}), checked against the film's views."""
    p = svg / "hrefs.json"
    return plates.shown(doc, json.loads(p.read_text()), shot_of) if p.is_file() else {}


def with_plates(doc: dict, clips: list, show: dict, jd: Path) -> list:
    """specs/085: the clips with the pictures their frames show, copied to the Windows side; a clip whose pictures pass
    plates.CAP becomes several (`of`: the clip it is a part of), joined by _join without a new encode."""
    if not show:
        return [{**c, "of": c["out"]} for c in clips]
    size, img, name, out = plates.weights(doc), jd / "img", {}, []
    img.mkdir(parents=True, exist_ok=True)
    for c in clips:
        runs = plates.split(c["from"], c["to"], show, size)
        for k, (a, b, srcs) in enumerate(runs):
            for s in srcs:
                name.setdefault(s, f"{len(name):05d}{Path(s).suffix.lower()}")
            o = c["out"] if len(runs) == 1 else re.sub(r"(\.\w+)$", rf"_{k:03d}\1", c["out"])
            out.append({**c, "name": f"{c['name']}_{k}" if len(runs) > 1 else c["name"], "from": a, "to": b, "out": o, "of": c["out"],
                        "images": [{"name": plates.href(s), "path": ff.to_win(img / name[s])} for s in srcs]})
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda s: shutil.copyfile(plates.file_of(doc, s), img / name[s]), name))
    return out


def _join(jd: Path, clips: list) -> None:
    """The parts of each split clip into the clip, stream copy (every part starts on a key frame)."""
    by = {}
    for c in clips:
        by.setdefault(c["of"], []).append(c["out"])
    for of, outs in by.items():
        if outs == [of]:
            continue
        here = lambda o: jd / re.split(r"[\\/]", o)[-1]  # noqa: E731
        lst = jd / "join.txt"
        lst.write_text("".join(f"file '{here(o)}'\n" for o in outs))
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-map", "0:v", "-c", "copy",
                            str(here(of))], capture_output=True, text=True)
        if r.returncode:
            raise F.RmError("check", f"joining {here(of).name}: {r.stderr.strip()[-300:]}")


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
    jd = ff.win_dir() / "jobs" / doc["dir"].name / ((comp or "") + Path(jobs[0]["out"]).stem)
    shutil.rmtree(jd, ignore_errors=True)
    svg = jd / "svg"
    t0 = time.time()
    row, have, show = {}, set(), {}
    for j in jobs:
        a, b = int(j["from"]), int(j["to"])
        if not set(range(a, b + 1)) <= have:
            row = frames(doc, prog, a, b, svg, comp)
            have |= set(range(a, b + 1))
            show.update(shown(doc, svg, lambda f: where(doc, f, comp)))
            (svg / "hrefs.json").unlink(missing_ok=True)
    t1 = time.time()
    W, H = _size(doc, row)
    scales = {float(j.get("scale") or 1) for j in jobs}
    if len(scales) > 1:
        raise F.RmError("bad", "fast path: jobs of one run must share a scale")
    clips = [{"name": f"c{i}", "from": int(j["from"]), "to": int(j["to"]), "out": ff.to_win(jd / f"c{i}.mp4")}
             for i, j in enumerate(jobs)]
    total = max(c["to"] for c in clips) + 1
    clips = with_plates(doc, clips, show, jd)
    spec = {"width": W, "height": H, "fps": int(doc["timeline"].get("fps") or doc.get("fps") or 30),
            "frames": ff.to_win(svg), "fonts": ff.to_win(ff.fonts_dir()), "crf": int(jobs[0].get("crf") or 16),
            "preset": "medium", "encoder": ENCODER, "scale": scales.pop(), "total": total, "clips": clips}
    _run(doc, spec, jd, at=lambda f: shot_at(doc, f))
    _join(jd, clips)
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


def _run(doc: dict, spec: dict, jd: Path, at=None) -> None:
    """studio-ff on `spec`; a failed clip is tried again, with the clips after it: while other programs fill the GPU's
    memory, it runs out ("AllocImageMemory", NVENC's "No capable devices found") and works a moment later (specs/084)."""
    made = set()
    for wait in (*RETRY_AFTER, None):
        todo = {**spec, "clips": [c for c in spec["clips"] if c["out"] not in made]}
        try:
            ff.run_job(todo, jd / "job.json", on_line=lambda r: made.add(r["done"]))
            return
        except ff.FFError as e:
            f = getattr(e, "frame", None)
            if wait is not None and e.code == "check":
                print(f"{e.message.strip()}: trying again in {wait} s", file=sys.stderr, flush=True)
                time.sleep(wait)
                continue
            raise _err(ff.FFError(e.code, e.message + (f" ({at(f)})" if f is not None and at else "")))


def stills(doc: dict, jobs: list, key: str, comp: str = None, on_line=None) -> list:
    """Still jobs of render.mjs's shape ({"frame", "out", "scale"}) on the fast path (specs/084): Node writes just those
    frames, studio-ff draws them in one run as lossless PNG frames of a .mov, ffmpeg takes the PNGs out (copied, not
    decoded) and makes the JPEGs. No video codec in between: H.264 breaks fine detail (research R2)."""
    if not jobs:
        return []
    prog = bundle(doc, key)
    jd = ff.win_dir() / "jobs" / doc["dir"].name / f"stills-{os.getpid()}"
    done = []
    try:
        for scale in sorted({float(j.get("scale") or 1) for j in jobs}):
            todo = [j for j in jobs if float(j.get("scale") or 1) == scale]
            nums = [int(j["frame"]) for j in todo]
            shutil.rmtree(jd, ignore_errors=True)
            t0 = time.time()
            row = frames(doc, prog, 0, 0, jd / "svg", comp, only=nums)
            t1 = time.time()
            W, H = _size(doc, row)
            clips = [{"name": "stills", "from": 0, "to": len(nums) - 1, "out": ff.to_win(jd / "stills.mov")}]
            clips = with_plates(doc, clips, shown(doc, jd / "svg", lambda i: where(doc, nums[i], comp)), jd)
            _run(doc, {"width": W, "height": H, "fps": int(doc["timeline"].get("fps") or doc.get("fps") or 30),
                       "frames": ff.to_win(jd / "svg"), "fonts": ff.to_win(ff.fonts_dir()), "encoder": "png",
                       "scale": scale, "total": len(nums), "clips": clips},
                 jd, at=lambda i: where(doc, nums[i], comp) if i < len(nums) else "?")
            _join(jd, clips)
            t2 = time.time()
            for i, j in enumerate(_cut(jd / "stills.mov", todo)):
                done.append({"done": str(j["out"]), "frames": 1})
                if on_line:
                    on_line(done[-1])
            STAGES["svg"] += t1 - t0
            STAGES["draw"] += t2 - t1
            STAGES["transfer"] += time.time() - t2
    finally:
        shutil.rmtree(jd, ignore_errors=True)
    return done


def _cut(mov: Path, jobs: list) -> list:
    """Frame i of the .mov to the out of job i (.png as it is, .jpg at high quality)."""
    with tempfile.TemporaryDirectory(prefix="ffstills-") as td:
        kinds = {("jpg" if Path(j["out"]).suffix.lower() in (".jpg", ".jpeg") else "png") for j in jobs}
        for k in kinds:
            enc = ["-c:v", "copy"] if k == "png" else ["-q:v", "2", "-pix_fmt", "yuvj420p"]
            r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mov), "-map", "0:v", "-fps_mode", "passthrough",
                                *enc, "-f", "image2", "-start_number", "0", f"{td}/%06d.{k}"], capture_output=True, text=True)
            n = len(list(Path(td).glob(f"*.{k}")))
            if r.returncode or n != len(jobs):
                raise F.RmError("check", f"stills: {n} pictures drawn, {len(jobs)} asked {r.stderr.strip()[-300:]}")
        for i, j in enumerate(jobs):
            out = Path(j["out"])
            out.parent.mkdir(parents=True, exist_ok=True)
            k = "jpg" if out.suffix.lower() in (".jpg", ".jpeg") else "png"
            shutil.copyfile(f"{td}/{i:06d}.{k}", out)
    return jobs


def camdata(doc: dict, out: Path, key: str) -> dict:
    """camera.json of a 3D-camera film (specs/065) from Node, without a browser (specs/084)."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["node", str(bundle(doc, key)), "--camdata", str(out)], capture_output=True, text=True)
    if r.returncode:
        raise F.RmError("check", f"camera data failed: {(r.stdout or r.stderr).strip()[-600:]}")
    return {"done": str(out), "frames": 1}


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
