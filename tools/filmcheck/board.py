"""The Board of an After Effects film (specs/045 US1, data-model "Board", research R9).

One key-frame still per shot, drawn with the real set, characters and the chosen camera, without motion, before the
voice. Claude looks at every still with the 11-item check of boardcheck.py, fixes, and sends the Board; the owner pins
notes or approves. Voice and Animatic wait for the Board (points.gate(d, "board")).

Files (films/<f>/board/):
  S#.jpg          the key frame (960×540): the shot drawn at camera scale 1 (like `camera stills`), cut to the
                  chosen camera's window at `at`
  checks.json     {version, round, shots: {S#: {still, at, src_sha, built_at, items, checked_at}}, sent_at}
  history.jsonl   one line per check written (FR-004)
  notes.json      pinned notes (pins.py, group "shots")

Exit codes: 2 bad input or blocked · 3 no After Effects / Blender / GPU · 1 the build failed."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from filmcheck import boardcheck, camstills, camsuggest, pins, shotnotes

HERE = Path(__file__).resolve().parent
SIZE = (960, 540)
AT = 0.4                                   # default key frame: 40 % into the shot
NOTES = pins.Book("board/notes.json", "shots")


class BoardError(Exception):
    def __init__(self, message: str, exit_code: int = 2, code: str = "bad"):
        super().__init__(message)
        self.message, self.code, self._exit = message, code, exit_code

    def exit_code(self) -> int:
        return self._exit


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def bdir(d: Path) -> Path:
    return Path(d) / "board"


def cpath(d: Path) -> Path:
    return bdir(d) / "checks.json"


def _filmdoc():
    sys.path.insert(0, str(HERE.parent))
    from ae import film as filmdoc
    return filmdoc


def film(d: Path) -> dict:
    try:
        return _filmdoc().require_ae(Path(d))
    except Exception as e:                       # noqa: BLE001 (FilmError)
        raise BoardError(getattr(e, "message", str(e))) from None


def load(d: Path) -> dict:
    try:
        doc = json.loads(cpath(d).read_text(encoding="utf-8"))
        if isinstance(doc, dict) and isinstance(doc.get("shots"), dict):
            return doc
    except FileNotFoundError:
        pass
    except ValueError as e:
        raise BoardError(f"board/checks.json cannot be read: {e}") from None
    return {"version": 1, "round": 0, "shots": {}, "sent_at": None}


def save(d: Path, doc: dict) -> None:
    shotnotes.write_atomic(cpath(d), (json.dumps(doc, ensure_ascii=False, indent=1) + "\n").encode())


def _history(d: Path, row: dict) -> None:
    p = bdir(d) / "history.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"t": now(), **row}, ensure_ascii=False) + "\n")


# ---------- sources and freshness ----------
def src_sha(d: Path, doc: dict, sid: str) -> str:
    """What the still is drawn from: the shot's code, its plan (camera block), the cast."""
    d = Path(d)
    h = hashlib.sha256()
    eng = _filmdoc().engine_of(doc, sid)
    files = [d / "blender" / f"{sid}.py"] if eng == "blender" else [d / "ae" / f for f in doc.get("ae_files") or []]
    files += [d / "cast" / "cast.json"]
    for f in files:
        h.update(f.name.encode() + b"\0" + (f.read_bytes() if f.is_file() else b"-") + b"\0")
    plan = (doc.get("shot_plan") or {}).get(sid) or {}
    h.update(json.dumps(plan, sort_keys=True).encode())
    h.update(json.dumps(at_of(doc, sid)).encode())
    return h.hexdigest()[:16]


def at_of(doc: dict, sid: str) -> float:
    """Share of the shot where the key frame is (shot_plan.<S>.board_at, default 0.4)."""
    v = ((doc.get("shot_plan") or {}).get(sid) or {}).get("board_at")
    try:
        return min(0.95, max(0.0, float(v)))
    except (TypeError, ValueError):
        return AT


def stale(d: Path, doc: dict, b: dict = None) -> list:
    b = b or load(d)
    out = []
    for s in doc.get("shots") or []:
        row = b["shots"].get(s)
        if not row or not (Path(d) / (row.get("still") or "-")).is_file() or row.get("src_sha") != src_sha(d, doc, s):
            out.append(s)
    return out


# ---------- drawing ----------
def window(cam: dict, u: float, w: int, h: int) -> tuple:
    """Crop box (x0, y0, x1, y1) of the camera block at share u of the shot, on a frame w×h drawn at scale 1.
    cam: start {scale, cx, cy} (cx, cy in % of the picture), zoom_pct, drift_px (1080p pixels by the end)."""
    cam = cam or {}
    st = cam.get("start") or {}
    s0 = float(st.get("scale") or 1.0)
    cx0, cy0 = float(st.get("cx", 50.0)), float(st.get("cy", 50.0))
    z = float(cam.get("zoom_pct") or 0) / 100
    s = s0 * (1 + z * u)
    se = s0 * (1 + z)
    dx, dy = (cam.get("drift_px") or [0, 0])[:2]
    cx = cx0 + u * float(dx) / 1920 * 100 / se
    cy = cy0 + u * float(dy) / 1080 * 100 / se
    cw, ch = w / s, h / s
    x0 = min(max(0.0, cx / 100 * w - cw / 2), w - cw)
    y0 = min(max(0.0, cy / 100 * h - ch / 2), h - ch)
    return (x0, y0, x0 + cw, y0 + ch)


def default_ae_build(d: Path, shots: list) -> dict:
    return camstills.default_ae_build(d, shots)


def default_blender_build(d: Path, doc: dict, shots: list, frames: dict) -> dict:
    sys.path.insert(0, str(HERE.parent))
    from blender import bundle as bbundle
    from blender import cli as bcli
    req = bbundle.request(d, doc, shots, quarter=True, still=frames)
    return bcli.runner()(d, req)


def _ae_frames(d: Path, shots: list, at: dict, ae_build, tmp: Path) -> dict:
    """{shot: png}: one AE draft build with the camera at scale 1 (CU.CAMSTILL), the frame at `at` of each shot."""
    old = os.environ.get("STUDIO_AE_CAMSTILL")
    os.environ["STUDIO_AE_CAMSTILL"] = "1"
    try:
        r = ae_build(d, shots)
    finally:
        if old is None:
            os.environ.pop("STUDIO_AE_CAMSTILL", None)
        else:
            os.environ["STUDIO_AE_CAMSTILL"] = old
    out = {}
    for m in r.get("marks") or []:
        sid = str(m[3])
        if sid not in shots:
            continue
        a, b = float(m[0]), float(m[1]) if len(m) > 1 else float(m[0]) + 1
        t = a + max(0.0, b - a) * at[sid] + 0.5 / 30
        png = tmp / f"{sid}.png"
        p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(r["master"]), "-frames:v", "1",
                            str(png)], capture_output=True, text=True)
        if p.returncode or not png.is_file():
            raise BoardError(f"{sid}: no key frame in the AE build ({p.stderr.strip()[-200:]})", 1)
        out[sid] = png
    missing = [s for s in shots if s not in out]
    if missing:
        raise BoardError(f"the AE build has no {', '.join(missing)}", 1)
    return out


def _blender_frames(d: Path, doc: dict, shots: list, at: dict, blender_build) -> dict:
    doc = json.loads(json.dumps(doc))
    lengths = camsuggest.durations(d, doc)
    fps = float(doc.get("fps") or 30)
    frames = {}
    for s in shots:                                    # the camera at scale 1, the 2D camera cuts the window after
        p = doc.setdefault("shot_plan", {}).setdefault(s, {})
        p.pop("camera", None)
        p["move"] = "static"
        frames[s] = max(1, int(round(lengths[s] * fps * at[s])) + 1)
    r = blender_build(d, doc, shots, frames)
    gpu = r.get("gpu")
    if not gpu or str(gpu).lower() in ("none", "cpu", "software", "false"):
        raise BoardError(f"Blender drew without a GPU ({gpu}): stop and ask the owner before any software render", 3)
    return {s: Path(p) for s, p in r["shots"].items()}


def _engine_error(e: Exception) -> BoardError:
    code = getattr(e, "exit_code", None)
    code = code() if callable(code) else code
    return BoardError(f"{type(e).__name__}: {getattr(e, 'message', e)}", 3 if code == 3 else (code or 1), "engine")


def build(d: Path, shots=None, say=print, ae_build=None, blender_build=None, force: bool = False) -> dict:
    """Draw the key frame of the named shots, or of every shot whose sources changed (SC-004: only those)."""
    from PIL import Image
    d = Path(d)
    t0 = time.time()
    doc = film(d)
    fd = _filmdoc()
    allshots = list(doc.get("shots") or [])
    if shots:
        bad = [s for s in shots if s not in allshots]
        if bad:
            raise BoardError(f"no shot {', '.join(bad)} in film.json")
        want = list(shots)
    else:
        want = allshots if force else stale(d, doc)
    if not want:
        return {"built": [], "missing": {}, "seconds": 0.0}
    eng = {s: fd.engine_of(doc, s) for s in want}
    todo = [s for s in want if not camstills.written(d, doc, s, eng[s])]
    if todo:
        raise BoardError(f"{', '.join(todo)} not written yet: write each shot's code before the Board")
    at = {s: at_of(doc, s) for s in want}
    ae = [s for s in want if eng[s] == "ae"]
    bl = [s for s in want if eng[s] == "blender"]
    bdir(d).mkdir(parents=True, exist_ok=True)
    missing = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        bases = {}
        if ae:
            say(f"… AE: key frames of {len(ae)} shot(s)")
            try:
                bases.update(_ae_frames(d, ae, at, ae_build or default_ae_build, tmp))
            except BoardError:
                raise
            except Exception as e:                     # noqa: BLE001: AE not ready → the Board says so, no other way
                raise _engine_error(e) from None
        if bl:
            say(f"… Blender: key frames of {len(bl)} shot(s)")
            try:
                bases.update(_blender_frames(d, doc, bl, at, blender_build or default_blender_build))
            except BoardError as e:
                if e.exit_code() != 3 or "GPU" in e.message:
                    raise
                missing.update({s: "missing plate: " + e.message for s in bl})
            except Exception as e:                     # noqa: BLE001: no Blender → those shots show "missing plate"
                err = _engine_error(e)
                if err.exit_code() != 3:
                    raise err from None
                missing.update({s: "missing plate: " + err.message for s in bl})
        b = load(d)
        built = []
        for s in want:
            if s not in bases:
                continue
            base = Image.open(bases[s]).convert("RGB")
            cam = ((doc.get("shot_plan") or {}).get(s) or {}).get("camera") or {}
            box = window(cam, at[s], *base.size)
            img = base.crop(tuple(round(x) for x in box)).resize(SIZE)
            rel = f"board/{s}.jpg"
            img.save(d / rel, quality=88)
            old = b["shots"].get(s) or {}
            b["shots"][s] = {"still": rel, "at": at[s], "src_sha": src_sha(d, doc, s), "built_at": now(),
                             "items": boardcheck.machine(d, doc, s, eng[s]), "checked_at": None,
                             "previous": {k: old.get(k) for k in ("items", "checked_at")} if old else None}
            built.append(s)
        for s, why in missing.items():
            b["shots"][s] = {"still": None, "missing": why, "at": at[s], "src_sha": None, "built_at": now(), "items": {},
                             "checked_at": None}
        b["sent_at"] = None
        save(d, b)
    return {"built": built, "missing": missing, "seconds": round(time.time() - t0, 1)}


# ---------- checking ----------
def record(d: Path, sid: str, item: str, ok: bool, note: str = "", at=None, by: str = "claude") -> dict:
    d = Path(d)
    doc = film(d)
    lv = boardcheck.level(item)
    if not ok and not (note or "").strip():
        raise BoardError("a failed item needs a short description of what is wrong")
    if at is not None:
        at = list(pins.xy(*at))
    with shotnotes.locked(cpath(d)):
        b = load(d)
        row = b["shots"].get(sid)
        if not row or not row.get("still"):
            raise BoardError(f"{sid} has no Board still yet (sh bin/studio board build {d.name} {sid})")
        if row.get("src_sha") != src_sha(d, doc, sid):
            raise BoardError(f"{sid}: the still is older than the shot's code; build it again first")
        row["items"][item] = {"ok": bool(ok), "level": lv, "note": (note or "").strip(), "at": at, "by": by}
        if all(k in row["items"] for k in boardcheck.ITEMS):
            row["checked_at"] = now()
        b["sent_at"] = None
        save(d, b)
    _history(d, {"round": b.get("round", 0), "shot": sid, "item": item, "ok": bool(ok), "note": (note or "").strip(),
                 "by": by})
    return row["items"][item]


def shot_state(row: dict) -> str:
    if not row or not row.get("still"):
        return "missing"
    items = row.get("items") or {}
    if any(not r["ok"] and r.get("level") == "block" for r in items.values()):
        return "failing"
    if not all(k in items for k in boardcheck.ITEMS):
        return "unchecked"
    return "clean"


def summary(d: Path) -> dict:
    """{state, shots: {S#: {state, block, remind, pending[], stale}}, open_notes, fg_blur} for status and the app."""
    d = Path(d)
    doc = film(d)
    b = load(d)
    old = set(stale(d, doc, b))
    rows = {}
    for s in doc.get("shots") or []:
        row = b["shots"].get(s) or {}
        items = row.get("items") or {}
        st = shot_state(row)
        if s in old and st != "missing":
            st = "stale"
        rows[s] = {"state": st, "still": row.get("still"), "missing": row.get("missing"),
                   "block": sum(1 for r in items.values() if not r["ok"] and r.get("level") == "block"),
                   "remind": sum(1 for r in items.values() if not r["ok"] and r.get("level") != "block"),
                   "pending": [k for k in boardcheck.ITEMS if k not in items], "items": items}
    on = open_notes(d)
    states = {r["state"] for r in rows.values()}
    if not rows or "missing" in states or "stale" in states:
        st = "missing"
    elif "failing" in states or on:
        st = "failing"
    elif "unchecked" in states:
        st = "unchecked"
    else:
        st = "sent" if b.get("sent_at") else "clean"
    share, n = boardcheck.fg_blur_share(d, doc)
    fg = None
    if n:
        lo, hi = boardcheck.FG_BLUR_RANGE
        fg = {"share": round(share, 3), "shots": n, "ok": lo <= share <= hi}
    return {"state": st, "round": b.get("round", 0), "sent_at": b.get("sent_at"), "shots": rows,
            "open_notes": {s: len(v) for s, v in on.items()}, "fg_blur": fg}


def problems(d: Path) -> list:
    """Why the Board cannot be sent or approved (FR-004): [] when it can."""
    try:
        s = summary(d)
    except BoardError as e:
        return [e.message]
    why = []
    for sid, r in s["shots"].items():
        if r["state"] == "missing":
            why.append(f"{sid}: {r.get('missing') or 'no still'} (sh bin/studio board build {Path(d).name})")
        elif r["state"] == "stale":
            why.append(f"{sid}: the still is older than the shot (sh bin/studio board build {Path(d).name})")
        elif r["block"]:
            why.append(f"{sid}: {r['block']} blocking item(s) fail")
        elif r["pending"]:
            why.append(f"{sid}: not checked yet ({', '.join(r['pending'][:3])}{'…' if len(r['pending']) > 3 else ''})")
    why += [f"{sid}: {n} open Board note(s)" for sid, n in s["open_notes"].items()]
    return why


def send(d: Path) -> dict:
    why = problems(d)
    if why:
        raise BoardError("the Board cannot be sent: " + "; ".join(why[:6]))
    with shotnotes.locked(cpath(d)):
        b = load(d)
        b["round"] = int(b.get("round") or 0) + 1
        b["sent_at"] = now()
        save(d, b)
    _history(d, {"round": b["round"], "sent": True})
    return b


def fingerprint(d: Path) -> str:
    """The stills' sources, the check results and the open notes: any change asks for the review again."""
    d = Path(d)
    h = hashlib.sha256()
    try:
        doc = film(d)
    except BoardError:
        return ""
    b = load(d)
    for s in doc.get("shots") or []:
        row = b["shots"].get(s) or {}
        h.update(json.dumps([s, src_sha(d, doc, s), row.get("src_sha"),
                             {k: v.get("ok") for k, v in sorted((row.get("items") or {}).items())}],
                            sort_keys=True).encode())
    opn = {s: [[n.get("id"), n.get("text")] for n in ns] for s, ns in open_notes(d).items()}
    if opn:
        h.update(json.dumps(opn, sort_keys=True).encode())
    return h.hexdigest()[:16]


def reached(d: Path) -> bool:
    try:
        return any((load(d)["shots"].get(s) or {}).get("still") for s in film(d).get("shots") or [])
    except BoardError:
        return False


# ---------- notes (pins.py, like the Camera point) ----------
def notes_base(d: Path) -> str:
    return NOTES.base(d)


def note_add(d: Path, shot: str, text: str, x=None, y=None, by: str = "owner", b: str = None) -> dict:
    try:
        NOTES.check_base(d, b)
        shot = (shot or "").strip().upper()
        if shot not in (film(d).get("shots") or []):
            raise BoardError(f"no shot {shot or '?'}", code="bad_shot")
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        book = NOTES.load(d)
        n = NOTES.new(book, shot, by=by, shot=shot, x=x, y=y, text=pins.text(text))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise BoardError(e.message, e.exit_code(), e.code) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        doc = NOTES.load(d)
        for key, n in NOTES.all_notes(doc):
            if n.get("id") == nid:
                NOTES.delete(d, key, nid, b)
                return
    except pins.PinError as e:
        raise BoardError(e.message, e.exit_code(), e.code) from None
    raise BoardError(f"no note {nid}", code="no_note")


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(d, nid, text, done, b)
    except pins.PinError as e:
        raise BoardError(e.message, e.exit_code(), e.code) from None


def open_notes(d: Path) -> dict:
    try:
        return NOTES.open_by(d)
    except pins.PinError:
        return {}


def notes_load(d: Path) -> dict:
    try:
        return NOTES.load(d)
    except pins.PinError:
        return NOTES.empty()


def notes_summary(d: Path) -> str:
    by = open_notes(d)
    n = sum(len(v) for v in by.values())
    if not n:
        return ""
    try:
        order = film(d).get("shots") or sorted(by)
    except BoardError:
        order = sorted(by)
    return f"{n} Board note{'' if n == 1 else 's'} on: {', '.join(s for s in order if s in by)}"


def start_lot(d: Path, job: str, shots=None) -> dict:
    return NOTES.start_lot(d, job, shots)


def end_lot(d: Path, job: str = None, error: str = None) -> None:
    try:
        NOTES.end_lot(d, job, error)
    except pins.PinError:
        pass
