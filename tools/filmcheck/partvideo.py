"""Video per part of a Remotion film in the full workflow (specs/076 US2, research R7).

After a part's Board is approved, `remotion part <film> <part>` draws only that part's frames on the GPU into
out/parts/<part>.mp4 with its voice; the previous copy stays as <part>.prev.mp4. The owner watches it with sound, pins
notes at a second, and approves it. When every part video is approved and none is older than the code, the master is
joined from the parts (`remotion master <film> --from-parts`).

  out/parts/parts.json   {parts: {<part>: {video, prev, from, to, frames, sigs: {S#: sig}, renderer, rendered_at, draw}}}
                         draw (specs/089, films of stage scenes): {frames, seconds, per_frame, left_frames, left_s}
  out/parts/notes.json   pins.Book keyed by part: {t, shot, x, y, text, images}
  out/parts/.approved/<part>.json   grey copies of one frame per shot (picapprove)
Approval: checks.json → reviews.approved["video@<part>"]."""
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

from filmcheck import board, boardparts, picapprove, pins, shotnotes

KEY = "video@{}"
DIR = "out/parts"
NOTES = pins.Book("out/parts/notes.json", "parts")
IMG_DIR = "out/parts/note-images"


class PartError(Exception):
    def __init__(self, message: str, code: str = "check", exit_code: int = None):
        super().__init__(message)
        self.message, self.code = message, code
        self._exit = exit_code if exit_code is not None else {"bad": 2, "software": 3, "base": 4}.get(code, 1)

    def exit_code(self) -> int:
        return self._exit


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def pdir(d: Path) -> Path:
    return Path(d) / DIR


def safe(pid: str) -> str:
    return picapprove.safe(pid)


def load(d: Path) -> dict:
    try:
        b = json.loads((pdir(d) / "parts.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        b = {}
    b.setdefault("parts", {})
    return b


def save(d: Path, b: dict) -> None:
    pdir(d).mkdir(parents=True, exist_ok=True)
    shotnotes.write_atomic(pdir(d) / "parts.json", (json.dumps(b, indent=1, ensure_ascii=False) + "\n").encode())


def _parts(d: Path) -> dict:
    try:
        return boardparts.parts(Path(d))
    except board.BoardError as e:
        raise PartError(e.message, "bad") from None


def _sigs(d: Path, doc: dict = None) -> dict:
    return board.rm_sigs(doc or board.film(Path(d)))


def stale_shots(d: Path, pid: str, row: dict = None, sigs: dict = None, pp: dict = None) -> list:
    """Shots of the part whose code changed since its video was drawn."""
    row = row if row is not None else load(d)["parts"].get(pid) or {}
    pp = pp or _parts(d)
    sigs = sigs or _sigs(d)
    old = row.get("sigs") or {}
    return [s for s in (pp.get(pid) or {}).get("shots", []) if old.get(s) != sigs.get(s)]


def open_notes(d: Path) -> dict:
    try:
        return NOTES.open_by(d)
    except pins.PinError:
        return {}


def fingerprint(d: Path, pid: str = None) -> str:
    """A part video's fingerprint: what it was drawn from, when, and its open notes; without pid, every part's."""
    d = Path(d)
    b = load(d)
    if pid is None:
        return hashlib.sha256("".join(fingerprint(d, p) for p in sorted(b["parts"])).encode()).hexdigest()[:16]
    row = b["parts"].get(pid) or {}
    opn = [[n.get("id"), n.get("text")] for n in open_notes(d).get(pid, [])]
    return hashlib.sha256(json.dumps([row.get("sigs"), row.get("rendered_at"), opn], sort_keys=True).encode()).hexdigest()[:16]


def _aux(d: Path, pid: str) -> str:
    opn = [[n.get("id"), n.get("text")] for n in open_notes(d).get(pid, [])]
    return hashlib.sha256(json.dumps(opn).encode()).hexdigest()[:16]


def _snap_path(d: Path, pid: str) -> Path:
    return pdir(d) / ".approved" / f"{safe(pid)}.json"


def _key_frames(d: Path, row: dict, shots: list, tmp: Path) -> dict:
    """{shot: a frame from the middle of the shot, cut from the part video}."""
    doc = board.film(Path(d))
    F, _ = board._rm()
    fps = doc["fps"]
    out = {}
    video = Path(d) / (row.get("video") or "-")
    if not video.is_file():
        return {s: None for s in shots}
    for s, a, b in F.ranges(doc["rm"], shots):
        mid = (a + b) // 2 - int(row.get("from") or 0)
        p = tmp / f"{s}.png"
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{mid / fps:.4f}", "-i", str(video), "-frames:v", "1", str(p)],
                           capture_output=True)
        out[s] = p if r.returncode == 0 and p.is_file() else None
    return out


def state(d: Path, pid: str, b: dict = None, sigs: dict = None, pp: dict = None, pending: bool = False) -> str:
    """not_reached (no video) · ready · waiting · approved · stale (approved, then changed; or older than the code)."""
    d = Path(d)
    b = b or load(d)
    row = b["parts"].get(pid)
    if not row or not (d / (row.get("video") or "-")).is_file():
        from filmcheck import points
        a = points.load(d)["approved"].get(KEY.format(pid))
        return "stale" if a else "not_reached"
    old = stale_shots(d, pid, row, sigs, pp)
    from filmcheck import points
    a = points.load(d)["approved"].get(KEY.format(pid))
    fp = fingerprint(d, pid)
    if a:
        if old:
            return "stale"
        if a.get("fingerprint") == fp:
            return "approved"
        pp = pp or _parts(d)
        with tempfile.TemporaryDirectory() as tmp:
            pics = _key_frames(d, row, pp[pid]["shots"], Path(tmp))
            if picapprove.carry(d, KEY.format(pid), _snap_path(d, pid), pics, _aux(d, pid), fp):
                return "approved"
        # approved before, changed since: "waiting" once it was sent again as it is now (a resent round), else stale
        return "waiting" if pending or row.get("sent_fp") == fp else "stale"
    if pending or (row.get("sent_fp") and row.get("sent_fp") == fp):
        return "waiting"
    return "ready"


def items(d: Path, pending: bool = False) -> list:
    d = Path(d)
    pp = _parts(d)
    b, sigs = load(d), _sigs(d)
    from filmcheck import points
    ap = points.load(d)["approved"]
    out = []
    for pid, p in pp.items():
        row = b["parts"].get(pid) or {}
        out.append({"id": pid, "title": p.get("title", ""), "state": state(d, pid, b, sigs, pp, pending),
                    "approved_at": (ap.get(KEY.format(pid)) or {}).get("at"),
                    "stale_shots": stale_shots(d, pid, row, sigs, pp) if row else []})
    return out


def overall(d: Path, pending: bool = False) -> str:
    try:
        st = [i["state"] for i in items(d, pending)]
    except PartError:
        return "ready"
    if st and all(s == "approved" for s in st):
        return "approved"
    if pending:
        return "waiting"
    if "stale" in st:
        return "stale"
    return "not_reached" if all(s == "not_reached" for s in st) else "ready"


def board_gate(d: Path, pid: str) -> list:
    """[] when the part's video may be drawn: its Board is approved (FR-025)."""
    pp = _parts(d)
    if pid not in pp:
        raise PartError(f"no part {pid} (parts: {', '.join(pp) or 'none'})", "bad")
    st = boardparts.state(Path(d), pid, pp)
    return [] if st == "approved" else [f"Board of {pid} is not approved ({st.replace('_', ' ')}): approve it on the job page"]


def render(d: Path, pid: str, force: bool = False, say=print, draw=None) -> dict:
    """Draw the part's video (draw: fixer.render_part, injectable for tests). {"unchanged": bool, …row}."""
    d = Path(d)
    why = board_gate(d, pid)
    if why:
        raise PartError(why[0])
    pp = _parts(d)
    doc = board.film(d)
    sigs = _sigs(d, doc)
    b = load(d)
    row = b["parts"].get(pid) or {}
    shots = pp[pid]["shots"]
    if not force and row and (d / (row.get("video") or "-")).is_file() and not stale_shots(d, pid, row, sigs, pp):
        return {"unchanged": True, **row}
    if draw is None:
        F, _ = board._rm()
        import fixer
        draw = lambda: fixer.render_part(doc["rm"], pid, shots, log=say)  # noqa: E731
    try:
        got = draw()
    except Exception as e:                      # noqa: BLE001 (RmError)
        code = getattr(e, "code", "")
        raise PartError(getattr(e, "message", str(e)), "software" if code in ("software", "deps") else "check") from None
    with shotnotes.locked(pdir(d) / "parts.json"):
        b = load(d)
        b["parts"][pid] = {**got, "sigs": {s: sigs.get(s) for s in shots}, "rendered_at": now(), "shots": shots}
        save(d, b)
    try:
        board.cut_clips(d, shots, say=lambda *_: None)
    except Exception:                           # noqa: BLE001 - clips need a raw video; a part video has its own player
        pass
    return {"unchanged": False, **b["parts"][pid]}


def approve(d: Path, pid: str, base: str = None, source: str = "chat", by: str = "local") -> tuple:
    from filmcheck import points
    d = Path(d)
    pp = _parts(d)
    if pid not in pp:
        return 2, [f"no part {pid}"]
    b = load(d)
    row = b["parts"].get(pid)
    if not row or not (d / (row.get("video") or "-")).is_file():
        return 1, [f"part {pid} has no video yet (sh bin/studio remotion part {d.name} {pid})"]
    old = stale_shots(d, pid, row, None, pp)
    if old:
        return 1, [f"part {pid}'s video is older than the code of {', '.join(old[:8])}: draw it again"]
    if open_notes(d).get(pid):
        return 1, [f"open notes on part {pid}: send them to Claude first"]
    fp = fingerprint(d, pid)
    if base is not None and base != fp:
        return 4, [f"part {pid} changed since it was shown: reload"]

    def f(rv):
        rv["approved"][KEY.format(pid)] = {"fingerprint": fp, "at": points.now(), "by": by or "local", "source": source}
        rv["rejected"].pop(KEY.format(pid), None)
    points._save(d, f)
    with tempfile.TemporaryDirectory() as tmp:
        pics = _key_frames(d, row, pp[pid]["shots"], Path(tmp))
        picapprove.snapshot(_snap_path(d, pid), {s: p for s, p in pics.items() if p}, _aux(d, pid))
    return 0, []


def approve_clean(d: Path, source: str = "chat", by: str = "local") -> tuple:
    done, why = [], []
    for it in items(d):
        if it["state"] == "approved":
            continue
        code, w = approve(d, it["id"], None, source, by)
        if code:
            why += [f"{it['id']}: {x}" for x in w[:2]]
        else:
            done.append(it["id"])
    return done, why


def drawing(d: Path) -> dict:
    """What Blender's scenes took so far and what is left (stageshots.left); None for a film without them."""
    F, _ = board._rm()
    import stageshots
    try:
        doc = F.load(Path(d))
        return stageshots.left(doc) if stageshots.uses(doc) else None
    except (F.RmError, OSError, ValueError, KeyError):       # an estimate never stops a review
        return None


def drawing_line(x: dict) -> str:
    return (f"{x['frames']} pictures drawn at {x['per_frame']:.2f} s each; left: {x['left_frames']} pictures, "
            + (f"about {x['left_s'] / 3600:.1f} h" if x["left_s"] >= 3600 else f"about {max(1, round(x['left_s'] / 60))} min") if x["left_frames"]
            else f"{x['frames']} pictures drawn at {x['per_frame']:.2f} s each; every scene is drawn")


def send(d: Path, pid: str) -> dict:
    draw = drawing(d)
    with shotnotes.locked(pdir(d) / "parts.json"):
        b = load(d)
        row = b["parts"].get(pid)
        if not row:
            raise PartError(f"part {pid} has no video yet")
        row["round"] = int(row.get("round") or 0) + 1
        row["sent_at"], row["sent_fp"] = now(), fingerprint(d, pid)
        row.pop("draw", None)
        if draw:
            row["draw"] = draw
        save(d, b)
    return row


def gate(d: Path) -> list:
    """[] when the master may be joined: every part video approved, none older than the code."""
    why = []
    for it in items(d):
        if it["state"] != "approved":
            what = {"not_reached": "has no video", "stale": "changed since it was approved"}.get(it["state"], "is not approved")
            why.append(f"part {it['id']} {what}" + (f" (shots changed: {', '.join(it['stale_shots'][:6])})" if it["stale_shots"] else ""))
    return why


# ---------- notes at a second of the part ----------
def notes_base(d: Path) -> str:
    return NOTES.base(d)


def notes_load(d: Path) -> dict:
    try:
        return NOTES.load(d)
    except pins.PinError:
        return NOTES.empty()


def shot_at(d: Path, pid: str, t: float) -> str:
    """The shot on screen at second t of the part."""
    row = load(d)["parts"].get(pid) or {}
    doc = board.film(Path(d))
    F, _ = board._rm()
    pp = _parts(d)
    f = int(row.get("from") or 0) + int(round(float(t) * doc["fps"]))
    rows = F.ranges(doc["rm"], pp[pid]["shots"])
    for s, a, b in rows:
        if a <= f < b:
            return s
    return rows[-1][0] if f >= rows[-1][2] else rows[0][0]


def image_path(d: Path, name: str) -> Path:
    if not isinstance(name, str) or not re.fullmatch(shotnotes.IMAGE_NAME, name):
        raise PartError("bad picture name", "bad_image", 2)
    return Path(d) / IMG_DIR / name


def save_image(d: Path, data: bytes) -> str:
    import secrets
    if len(data) > shotnotes.MAX_IMAGE_BYTES:
        raise PartError(f"the picture is larger than {shotnotes.MAX_IMAGE_BYTES // (1024 * 1024)} MB", "too_large", 2)
    ext = shotnotes.image_kind(data)
    if not ext:
        raise PartError("only PNG, JPEG or WebP pictures", "bad_image", 2)
    while True:
        p = image_path(d, f"img-{secrets.token_hex(6)}.{ext}")
        if not p.exists():
            break
    shotnotes.write_atomic(p, data)
    return p.name


def note_add(d: Path, pid: str, t: float, text: str, x=None, y=None, by: str = "owner", b: str = None, images=None) -> dict:
    try:
        NOTES.check_base(d, b)
        pp = _parts(d)
        if pid not in pp:
            raise PartError(f"no part {pid}", "bad_part", 2)
        row = load(d)["parts"].get(pid) or {}
        frames = int(row.get("frames") or 0)
        try:
            t = max(0.0, float(t))
        except (TypeError, ValueError):
            raise PartError("t: the second of the part the note is about", "bad", 2) from None
        fps = board.film(Path(d))["fps"]
        if frames and t > frames / fps:
            raise PartError(f"t {t} is after the end of part {pid} ({frames / fps:.1f} s)", "bad", 2)
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        imgs = list(images or [])
        if len(imgs) > shotnotes.MAX_IMAGES:
            raise PartError(f"a note can have up to {shotnotes.MAX_IMAGES} pictures", "bad_image", 2)
        for im in imgs:
            if not image_path(d, im).is_file():
                raise PartError(f"no picture {im}", "bad_image", 2)
        if imgs and not (text or "").strip():
            text = "(see the picture)"
        book = NOTES.load(d)
        n = NOTES.new(book, pid, by=by, part=pid, t=round(t, 2), shot=shot_at(d, pid, t), x=x, y=y, text=pins.text(text),
                      **({"images": imgs} if imgs else {}))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise PartError(e.message, e.code, e.exit_code()) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        doc = NOTES.load(d)
        for key, n in NOTES.all_notes(doc):
            if n.get("id") == nid:
                NOTES.delete(d, key, nid, b)
                return
    except pins.PinError as e:
        raise PartError(e.message, e.code, e.exit_code()) from None
    raise PartError(f"no note {nid}", "no_note", 2)


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(d, nid, text, done, b)
    except pins.PinError as e:
        raise PartError(e.message, e.code, e.exit_code()) from None


def notes_summary(d: Path) -> str:
    by = open_notes(d)
    n = sum(len(v) for v in by.values())
    return f"{n} Video note{'' if n == 1 else 's'} on parts: {', '.join(sorted(by))}" if n else ""


def summary(d: Path, pending: bool = False) -> dict:
    """The app's Video block."""
    d = Path(d)
    pp = _parts(d)
    b, sigs = load(d), _sigs(d)
    doc = board.film(d)
    F, _ = board._rm()
    ap = {}
    from filmcheck import points
    ap = points.load(d)["approved"]
    opn = open_notes(d)
    out = []
    for pid, p in pp.items():
        row = b["parts"].get(pid) or {}
        rows = F.ranges(doc["rm"], p["shots"])
        out.append({"id": pid, "title": p.get("title", ""), "shots": p["shots"], "from": rows[0][1], "to": rows[-1][2] - 1,
                    "seconds": round((rows[-1][2] - rows[0][1]) / doc["fps"], 1),
                    "board_state": boardparts.state(d, pid, pp), "state": state(d, pid, b, sigs, pp, pending),
                    "video": row.get("video") if (d / (row.get("video") or "-")).is_file() else None,
                    "prev": row.get("prev") if (d / (row.get("prev") or "-")).is_file() else None,
                    "rendered_at": row.get("rendered_at"), "drawing": drawing_line(row["draw"]) if row.get("draw") else None, "fingerprint": fingerprint(d, pid),
                    "stale_shots": stale_shots(d, pid, row, sigs, pp) if row else [],
                    "open_notes": len(opn.get(pid, [])), "approved_at": (ap.get(KEY.format(pid)) or {}).get("at")})
    return {"parts": out, "state": overall(d, pending)}
