"""specs/042 US2: a strip of 3–5 frames for every shot (first, ¼, ½, ¾, last; 3 frames under 1.5 s), 320×180 each,
one row image per shot in profile/<vid>/shot-strips/<sid>.jpg (craft keeps its own strips/), kept after `learn clean`. The video is decoded once at
320×180 and the wanted frames are kept as they stream by (no seek per frame). Strip sheets (rows of strips with
captions) are what the strip labeler reads: profile/<vid>/strip-sheets/<prefix>-NN.jpg."""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import refset
from .shots import SHORT_S, shots_file

W, H, GAP = 320, 180, 4
EDGE = 0.08            # seconds kept away from the cut at each end (a dissolve frame is not the shot)
FIVE_MIN = 1.5         # shots shorter than this get 3 frames
ROWS = 6               # strips per sheet
CAP = 22               # caption band of a strip on a sheet


def times(t0: float, t1: float) -> list:
    a, b = t0 + min(EDGE, (t1 - t0) / 4), t1 - min(EDGE, (t1 - t0) / 4)
    fr = [0, .5, 1] if t1 - t0 < FIVE_MIN else [0, .25, .5, .75, 1]
    return [round(a + (b - a) * f, 3) for f in fr]


def strip_image(frames: list, reverse: bool = False) -> Image.Image:
    fs = list(reversed(frames)) if reverse else list(frames)
    out = Image.new("RGB", (len(fs) * W + (len(fs) - 1) * GAP, H), (255, 255, 255))
    for k, f in enumerate(fs):
        out.paste(f, (k * (W + GAP), 0))
    return out


def _decode(path: Path, want: dict, fps: float) -> dict:
    """want {frame index: key}; returns {key: PIL image} decoding the whole video once at W×H."""
    need = sorted(want)
    got = {}
    if not need:
        return got
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(path), "-vf",
                          f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)
    size, i, j = W * H * 3, 0, 0
    try:
        while j < len(need):
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            while j < len(need) and need[j] == i:
                got[want[need[j]]] = Image.fromarray(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy())
                j += 1
            i += 1
    finally:
        p.stdout.close()
        p.kill()
        p.wait()
    if j < len(need) and i:                      # the last frames lie past the end: use the last frame read
        last = Image.fromarray(np.frombuffer(buf if len(buf) == size else bytes(size), np.uint8).reshape(H, W, 3).copy())
        for k in need[j:]:
            got.setdefault(want[k], last)
    return got


def video_strips(name: str, v: dict, log=print) -> int:
    prof = refset.profile_dir(name, v["id"])
    d = refset.read_json(shots_file(name, v["id"]))
    path = refset.video_path(name, v)
    if not path.exists():
        raise refset.StepError(f"{v['id']}: the video is not on this machine (learn strips runs before clean)")
    fps = float(v.get("fps") or refset.read_json(prof / "video.json").get("fps") or 30)
    rows = [r for r in d["shots"] if not r.get("short") and r["t1"] - r["t0"] >= SHORT_S]
    want = {}
    for r in rows:
        r["strip_t"] = times(r["t0"], r["t1"])
        for k, t in enumerate(r["strip_t"]):
            want.setdefault(int(round(t * fps)), []).append((r["id"], k))
    flat = {}
    for idx, keys in want.items():
        flat[idx] = idx
    pics = _decode(path, flat, fps)
    out = prof / "shot-strips"
    out.mkdir(parents=True, exist_ok=True)
    for r in rows:
        frames = [pics.get(int(round(t * fps))) for t in r["strip_t"]]
        if any(f is None for f in frames):
            continue
        strip_image(frames).save(out / f"{r['id']}.jpg", quality=88)
        r["strip"] = f"shot-strips/{r['id']}.jpg"
    refset.write_json(shots_file(name, v["id"]), d)
    n = sum(1 for r in rows if r.get("strip"))
    log(f"✓ {v['id']}: {n} strips")
    return n


def strips_set(name: str, only=None, log=print) -> int:
    data = refset.load(name)
    total = 0
    for v in data["videos"]:
        if only and v["id"] not in only:
            continue
        f = shots_file(name, v["id"])
        if not f.exists():
            continue
        d = refset.read_json(f)
        rows = [r for r in d["shots"] if not r.get("short")]
        prof = refset.profile_dir(name, v["id"])
        if rows and all(r.get("strip") and (prof / r["strip"]).exists() for r in rows):
            continue                              # resume
        total += video_strips(name, v, log)
    return total


def sheets(prof: Path, rows: list, out_dir: Path, prefix: str, reverse: bool = False) -> list:
    """Strip sheets for the labeler: ROWS strips per sheet, each captioned with its id and the frame order.
    reverse=True draws every strip right-to-left (pass B). Returns [(sheet path, [ids])]."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob(f"{prefix}-*.jpg"):
        old.unlink()
    groups = []
    rows = [r for r in rows if r.get("strip") and (prof / r["strip"]).exists()]
    for n in range(0, len(rows), ROWS):
        part = rows[n:n + ROWS]
        strips = []
        for r in part:
            im = Image.open(prof / r["strip"]).convert("RGB")
            k = (im.width + GAP) // (W + GAP)
            frames = [im.crop((i * (W + GAP), 0, i * (W + GAP) + W, H)) for i in range(k)]
            strips.append((r["id"], strip_image(frames, reverse), k))
        wmax = max(s[1].width for s in strips)
        sheet = Image.new("RGB", (wmax + 12, len(strips) * (H + CAP + 8) + 8), (255, 255, 255))
        dr = ImageDraw.Draw(sheet)
        y = 8
        for sid, im, k in strips:
            order = " ".join(str(i + 1) for i in (reversed(range(k)) if reverse else range(k)))
            dr.text((8, y + 4), f"{sid}   frames {order}", fill=(0, 0, 0))
            sheet.paste(im, (6, y + CAP))
            y += H + CAP + 8
        f = out_dir / f"{prefix}-{n // ROWS + 1:02d}.jpg"
        sheet.save(f, quality=85)
        groups.append((f, [s[0] for s in strips]))
    return groups
