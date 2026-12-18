"""Approvals that follow the pictures (specs/075 FR-011, made general by specs/076 R5).

Approving an item (a Board part, a Design group, a part video) stores a small grey copy of each of its pictures.
When the item's fingerprint later differs but every picture is drawn again from the current code, the item's checks and
open notes (aux) are as approved, and each picture matches its copy, the approval moves to the new fingerprint: an edit
that does not change what the owner saw never asks for a second approval.

Snapshot file: {"aux": str, "pictures": {name: base64 grey raw}, "no": last fingerprint that did not match}.
Approval: checks.json → reviews.approved[key] = {fingerprint, at, by, source, carried_at?}."""
import base64
import json
import subprocess
from pathlib import Path

SCALE = 12          # a grey copy at 1/12 of the still: JPEG noise averages out, a moved or removed object does not
TOL_MAX, TOL_MEAN = 12, 1.0


def thumb(p: Path):
    """The picture at 1/SCALE in grey (raw bytes, one per pixel), or None."""
    p = Path(p)
    if not p.is_file():
        return None
    vf = f"scale=trunc(iw/{SCALE}/2)*2:trunc(ih/{SCALE}/2)*2:flags=area,format=gray"
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"],
                           capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode or not r.stdout:
        return None
    return r.stdout


def fit_thumb(p: Path, crop_bottom: int = 0, w: int = 160, h: int = 90):
    """The picture (less crop_bottom rows) scaled to w×h in grey, raw bytes; None when it cannot be read. To compare two
    pictures of the same frame drawn at different sizes (a Board still with its label band and a Design sheet)."""
    p = Path(p)
    if not p.is_file():
        return None
    vf = (f"crop=iw:ih-{int(crop_bottom)}:0:0," if crop_bottom else "") + f"scale={w}:{h}:flags=area,format=gray"
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-"],
                           capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return None if r.returncode or not r.stdout else r.stdout


def same_picture(a: bytes, b: bytes) -> bool:
    if not a or not b or len(a) != len(b):
        return False
    diff = [abs(x - y) for x, y in zip(a, b)]
    return max(diff) <= TOL_MAX and sum(diff) / len(diff) <= TOL_MEAN


def safe(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in str(name))


def load(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def snapshot(path: Path, pics: dict, aux: str) -> dict:
    """pics: {name: picture path}. Writes the snapshot; returns it."""
    out = {}
    for name, p in pics.items():
        t = thumb(p) if p else None
        if t:
            out[name] = base64.b64encode(t).decode()
    snap = {"aux": aux, "pictures": out}
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(snap) + "\n", encoding="utf-8")
    return snap


def matches(snap: dict, pics: dict) -> dict:
    """{name: True|False} for each picture of pics (None path = not drawn from the current code = False)."""
    old = snap.get("pictures") or {}
    out = {}
    for name, p in pics.items():
        o = old.get(name)
        out[name] = bool(p and o and same_picture(base64.b64decode(o), thumb(p) or b""))
    return out


def carry(film_dir: Path, key: str, path: Path, pics: dict, aux: str, fp: str) -> bool:
    """True when the approved item still looks the same: the approval `key` then moves to fingerprint fp.
    pics: {name: picture path, or None when that picture is not drawn from the current code}."""
    snap = load(path)
    if not snap or snap.get("no") == fp or snap.get("aux") != aux or not pics:
        return False
    if not all(matches(snap, pics).values()):
        if all(p for p in pics.values()):                 # a real compare that differs: remember this fingerprint
            snap["no"] = fp                               # (a picture not drawn yet may still match once it is)
            Path(path).write_text(json.dumps(snap) + "\n", encoding="utf-8")
        return False
    restamp(film_dir, key, fp)
    return True


def restamp(film_dir: Path, key: str, fp: str, source: str = None) -> None:
    from filmcheck import points

    def f(rv):
        a = rv["approved"].get(key)
        if a:
            a["fingerprint"], a["carried_at"] = fp, points.now()
            if source:
                a["source"] = source
    points._save(Path(film_dir), f)
