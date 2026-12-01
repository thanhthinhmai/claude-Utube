"""Full render and shot fix of a Remotion film (specs/044 FR-010, FR-011, research R4, R5).

render: parts that start on shot starts (about PART frames each), muted, with a key frame at every shot start; a run
        that stops keeps its finished parts and the next run goes on from there. Parts are joined by copy, the sound
        is rendered on its own and muxed in.
fix:    only the named shots' frames, spliced into the current raw video by frame (tools/ae/splice.py), the sound
        rendered again and muxed in, frame count checked, one previous version kept in out/.prev/.
"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import engine
import film as F

sys.path.insert(0, str(F.ROOT / "tools"))
from ae import splice  # noqa: E402


def parts(doc: dict, size: int = engine.PART) -> list:
    """[(a, b, [shot starts inside, relative])] groups of whole shots of about `size` frames."""
    out, cur = [], None
    for s in doc["timeline"]["segments"]:
        if cur is None or cur[1] - cur[0] >= size:
            cur = [s["a"], s["b"], []]
            out.append(cur)
        else:
            cur[2].append(s["a"] - cur[0])
            cur[1] = s["b"]
    return [tuple(p) for p in out]


def _concat(files: list, out: Path) -> None:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    lst.unlink()


def mux(video: Path, audio: Path, out: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(out)], check=True)


def check_frames(video: Path, total: int) -> None:
    n = splice.frame_count(video)
    if n != total:
        raise F.RmError("check", f"{video.name} has {n} frames, the timeline has {total}")


def black_frames(video: Path) -> list:
    """Seconds where the picture is black for ≥ 0.5 s (tier 3)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(video), "-vf", "blackdetect=d=0.5:pix_th=0.06", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x.split("black_start:")[1].split()[0]) for x in r.stderr.splitlines() if "black_start:" in x]


def keep_prev(raw: Path) -> None:
    if raw.is_file():
        prev = raw.parent / ".prev"
        shutil.rmtree(prev, ignore_errors=True)
        prev.mkdir()
        shutil.move(str(raw), str(prev / raw.name))


def sound(doc: dict, br: dict, out: Path) -> Path:
    engine.run(doc, [{"kind": "audio", "out": str(out)}], br)
    return out


def render(doc: dict, fresh: bool = False, scale: float = 1, log=print) -> dict:
    tl, raw = doc["timeline"], F.raw(doc)
    br = engine.browser()
    h = F.hashes(doc)
    work = F.out_dir(doc) / ".parts" / (h["kit_hash"] + h["film_hash"] + (f"-s{scale}" if scale != 1 else ""))
    if fresh:
        shutil.rmtree(work.parent, ignore_errors=True)
    for old in work.parent.glob("*") if work.parent.is_dir() else []:
        if old != work:
            shutil.rmtree(old, ignore_errors=True)                # parts of an older version of the code
    work.mkdir(parents=True, exist_ok=True)
    plan = parts(doc)
    todo = [(i, a, b, k) for i, (a, b, k) in enumerate(plan) if not (work / f"p{i:04d}.mp4").is_file()]
    log(f"render: {len(plan)} parts, {len(todo)} to draw, renderer {br['renderer']}")
    t0 = time.time()
    for i, a, b, k in todo:
        engine.run(doc, [{"kind": "video", "from": a, "to": b - 1, "out": str(work / f"p{i:04d}.mp4"), "muted": True,
                          "keys": k, "scale": scale}], br)
        log(f"  part {i + 1}/{len(plan)} frames {a}–{b - 1} ({time.time() - t0:.0f} s)")
    video = work / "video.mp4"
    _concat([work / f"p{i:04d}.mp4" for i in range(len(plan))], video)
    check_frames(video, tl["total"])
    black = black_frames(video)
    new = work / "raw.mp4"
    mux(video, sound(doc, br, work / "sound.aac"), new)
    keep_prev(raw)
    shutil.move(str(new), str(raw))
    shutil.rmtree(work.parent, ignore_errors=True)
    rec = {"kind": "render", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **h, "total": tl["total"], "shots": [],
           "renderer": "software" if br["renderer"] == "software" else "gpu", "frames_ok": True, "black": black,
           "shot_hashes": F.shot_hashes(doc), "kit_files": F.kit_hashes(),
           "prev": str(raw.parent / ".prev" / raw.name) if (raw.parent / ".prev" / raw.name).is_file() else None}
    F.write_record(doc, rec)
    return rec


def changed_shots(doc: dict) -> list:
    """Shots whose source in shots.tsx differs from the last render or fix (FR-011: fix without shot ids)."""
    old = F.build_record(doc).get("shot_hashes") or {}
    now = F.shot_hashes(doc)
    return [s for s in F.shots(doc) if s in now and old.get(s) != now[s]]


def fix(doc: dict, wanted: list, log=print) -> dict:
    tl, raw = doc["timeline"], F.raw(doc)
    if not raw.is_file():
        raise F.RmError("bad", f"no video yet ({raw.name}); run sh bin/studio remotion render {doc['dir'].name} first")
    n = splice.frame_count(raw)
    if n != tl["total"]:
        raise F.RmError("bad", f"{raw.name} has {n} frames but the timeline has {tl['total']}: shot lengths changed,"
                               f" so a fix cannot splice; run sh bin/studio remotion render {doc['dir'].name}")
    rows = F.ranges(doc, wanted)
    br = engine.browser()
    work = F.out_dir(doc) / ".fix"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    t0 = time.time()
    jobs = [{"kind": "video", "from": a, "to": b - 1, "out": str(work / f"{s}.mp4"), "muted": True} for s, a, b in rows]
    engine.run(doc, jobs, br, on_line=lambda o: log(f"  {Path(o['done']).stem}: {o['frames']} frames ({time.time() - t0:.0f} s)"))
    marks = F.marks(doc)
    pieces = {s: (work / f"{s}.mp4", 0) for s, _, _ in rows}
    spliced = work / "spliced.mp4"
    res = splice.splice(raw, marks, pieces, spliced, crf=16)
    check_frames(spliced, tl["total"])
    new = work / "raw.mp4"
    mux(spliced, sound(doc, br, work / "sound.aac"), new)
    check_frames(new, tl["total"])
    keep_prev(raw)
    shutil.move(str(new), str(raw))
    shutil.rmtree(work, ignore_errors=True)
    rec = F.build_record(doc)
    hashes = rec.get("shot_hashes") or {}
    now = F.shot_hashes(doc)
    for s, _, _ in rows:
        if s in now:
            hashes[s] = now[s]
    rec.update({"kind": "fix", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **F.hashes(doc), "total": tl["total"],
                "shots": [s for s, _, _ in rows], "renderer": "software" if br["renderer"] == "software" else "gpu",
                "frames_ok": True, "shot_hashes": hashes, "exact": bool(res.get("exact")) if isinstance(res, dict) else False,
                "prev": str(raw.parent / ".prev" / raw.name)})
    F.write_record(doc, rec)
    return rec
