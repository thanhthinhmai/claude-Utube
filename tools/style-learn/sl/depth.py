"""specs/042 US3: measured depth of every reference shot (`learn depth`), from 3 frames of its strip (first, middle,
last) with tools/filmcheck/depthmeasure.py. Films are measured the same way at the same size (qc depth), so numbers
compare like with like. Writes `depth_m` on each shot of profile/<v>/shots.json; the style's block is built by
`measured_block` at `learn save`."""
import sys
from pathlib import Path

from PIL import Image

from . import refset
from .shots import _videos_with_shots, shots_file
from .strips import GAP, H, W

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmcheck import depthmeasure as dm  # noqa: E402

SIZES = ("ecu", "cu", "med", "wide", "huge")
STATS = ("layers", "spread", "flat", "ramp", "fg")
MIN_N = 5                       # sizes with fewer measured shots only warn in qc depth (FR-007)


def strip_frames(path: Path) -> list:
    """First, middle and last frame of a shot strip."""
    im = Image.open(path).convert("RGB")
    k = (im.width + GAP) // (W + GAP)
    idx = sorted({0, k // 2, k - 1})
    return [im.crop((i * (W + GAP), 0, i * (W + GAP) + W, H)) for i in idx]


def _merge_write(f: Path, got: dict) -> None:
    """Write depth_m into the file as it is now: other steps (labels) may write the same shots.json meanwhile."""
    d = refset.read_json(f)
    for r in d["shots"]:
        if r["id"] in got:
            r["depth_m"] = got[r["id"]]
    refset.write_json(f, d)


def depth_set(name: str, only=None, log=print) -> int:
    if not dm.available():
        raise dm.DepthMissing("the depth model is not installed: sh bin/studio deps learn --depth")
    n = 0
    for v in _videos_with_shots(name):
        if only and v["id"] not in only:
            continue
        f = shots_file(name, v["id"])
        d = refset.read_json(f)
        prof = refset.profile_dir(name, v["id"])
        todo = [r for r in d["shots"] if r.get("strip") and (prof / r["strip"]).exists() and not r.get("depth_m")]
        got_m = {}
        for k, r in enumerate(todo):
            got_m[r["id"]] = dm.measure(strip_frames(prof / r["strip"]))
            n += 1
            if k % 25 == 24:
                _merge_write(f, got_m)                     # resume point
        _merge_write(f, got_m)
        got = sum(1 for r in refset.read_json(f)["shots"] if r.get("depth_m"))
        log(f"✓ {v['id']}: depth on {got} shot(s) ({len(todo)} new)")
    return n


def _q(v: list, q: float) -> float:
    v = sorted(v)
    i = q * (len(v) - 1)
    lo = int(i)
    hi = min(lo + 1, len(v) - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (i - lo), 3)


def measured_block(rows: list) -> dict:
    """rows: shots with "_vid", an agreed "scale" and "depth_m". {by_size: {size: {n, <stat>: {p25, p50, p75},
    evidence}}}; evidence = the 5 shots nearest the size's median spread and flatness."""
    by = {}
    for size in SIZES:
        rs = [r for r in rows if r.get("scale") == size and r.get("depth_m") and not r.get("short")]
        if not rs:
            continue
        blk = {"n": len(rs)}
        for k in STATS:
            v = [r["depth_m"][k] for r in rs if r["depth_m"].get(k) is not None]
            if v:
                blk[k] = {"p25": _q(v, .25), "p50": _q(v, .5), "p75": _q(v, .75)}
        med = (blk.get("spread", {}).get("p50", 0), blk.get("flat", {}).get("p50", 0))
        near = sorted(rs, key=lambda r: abs(r["depth_m"].get("spread", 0) - med[0]) + abs(r["depth_m"].get("flat", 0) - med[1]))
        blk["evidence"] = [f"{r['_vid']}:{r['id']}" for r in near[:5] if r.get("_vid")]
        by[size] = blk
    return {"version": 1, "tool": "depth-anything-v2-small", "frame": f"{W}x{H}", "by_size": by} if by else {}


def set_rows(name: str) -> list:
    rows = []
    for v in _videos_with_shots(name):
        for r in refset.read_json(shots_file(name, v["id"]))["shots"]:
            if r.get("depth_m"):
                rows.append({**r, "_vid": v["id"]})
    return rows
