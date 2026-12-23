"""specs/076 wave 2, R10: the Camera step of a Remotion film on the full workflow, approved scene by scene.

A scene (episode/camera-plan.json) is approved as `camera@K03` on its fingerprint: the plan entry (words and intents)
plus the signatures of its shots, so editing one scene leaves the others approved (FR-018). It cannot be approved while
its plan is incomplete, its measure is missing or old, the measure contradicts the plan, a 3D camcheck row blocks one
of its shots, or a note is open. Approving writes a page of the studio's camera book (camerabook.py, FR-018c)."""
import hashlib
import math
import json
from pathlib import Path

from filmcheck import pins, rmcamplan, rmcammeasure, shotnotes

KEY = "camera@{}"
NOTES = pins.Book("camera/rmnotes.json", "scenes")
ROUNDS = "camera/rounds.json"


class CamError(Exception):
    def __init__(self, message: str, code: str = "check", exit: int = 1):
        super().__init__(message)
        self.message, self.code, self._exit = message, code, exit

    def exit_code(self) -> int:
        return self._exit


def applies(d: Path) -> bool:
    from filmcheck import workflow
    return workflow.is_workflow(Path(d)) and workflow.version(Path(d)) >= 2


def _sigs(d: Path) -> dict:
    from filmcheck import board
    return board.rm_sigs(board.film(Path(d)))


def _camera_of(m: dict) -> dict:
    """What a measure says the camera does, in steps a viewer sees (a hand that moves shifts the tracked points a
    little: zoom 13 % → 14 %, drift 47 → 49 px is the same camera): move, direction, height, look, whether it could be
    read, zoom in steps of 5 %, drift in steps of 25 px, travel and lift in steps of 0.5 m."""
    if not m or m.get("error"):
        return {"error": bool(m and m.get("error"))}
    step = lambda x, q: None if x is None else round(float(x) / q) * q        # noqa: E731
    return {"move": m.get("move"), "dir": m.get("dir"), "height": m.get("height"), "look": m.get("look"),
            "reliable": m.get("reliable"), "zoom": step(m.get("zoom_pct"), 5),
            "drift": step(math.hypot(*m["drift_px"]), 25) if m.get("drift_px") else None,
            "travel": step(m.get("travel_m"), 0.5), "dy": step(m.get("dy_m"), 0.5)}


def fingerprint(d: Path, k: str = None, plan: dict = None, sigs: dict = None, meas: dict = None, legacy: bool = False) -> str:
    """One scene's fingerprint, or (k None) the step's: every scene's. It is the scene's words, the camera the studio
    measured on each shot and the shots' lengths (specs/081): acting written into a shot after the camera was
    approved (Actions, Board, Video) keeps the approval while the measured camera is the same. A measure older than
    the shots makes the scene stale until it is measured again (scene_state). legacy: the fingerprint before 081
    (the words and every shot's code), so approvals made then still hold while nothing changed."""
    plan = plan if plan is not None else rmcamplan.load(d)
    keys = [k] if k else sorted(plan["scenes"])
    h = hashlib.sha256()
    if legacy:
        sigs = sigs if sigs is not None else _sigs(d)
        for x in keys:
            sc = plan["scenes"].get(x) or {}
            h.update(json.dumps(sc, sort_keys=True, ensure_ascii=False).encode())
            h.update("".join(f"|{s}:{sigs.get(s)}" for s in sc.get("shots") or []).encode())
        return h.hexdigest()[:16]
    meas = meas if meas is not None else rmcammeasure.load(d)
    try:
        lens = rmcammeasure._timeline(Path(d))["shots"]
    except Exception:                             # noqa: BLE001 — no timeline yet: lengths unknown
        lens = {}
    for x in keys:
        sc = plan["scenes"].get(x) or {}
        rows = ((meas.get("scenes") or {}).get(x) or {}).get("shots") or {}
        h.update(json.dumps(sc, sort_keys=True, ensure_ascii=False).encode())
        for s in sc.get("shots") or []:
            ln = (lens.get(s) or {}).get("len")
            h.update(f"|{s}:{ln}:".encode() + json.dumps(_camera_of(rows.get(s)), sort_keys=True).encode())
    return h.hexdigest()[:16]


def _rounds(d: Path) -> dict:
    try:
        return json.loads((Path(d) / ROUNDS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _approved(d: Path) -> dict:
    from filmcheck import points
    return points.load(Path(d))["approved"]


def open_notes(d: Path) -> dict:
    try:
        return NOTES.open_by(d)
    except pins.PinError:
        return {}


def _camcheck_rows(d: Path) -> list:
    try:
        return json.loads((Path(d) / ".check" / "camera.json").read_text(encoding="utf-8")).get("rules") or []
    except (OSError, ValueError):
        return []


def problems(d: Path, k: str, plan: dict = None, meas: dict = None) -> list:
    d = Path(d)
    plan = plan if plan is not None else rmcamplan.load(d)
    sc = plan["scenes"].get(k)
    if not sc:
        return [f"no scene {k}"]
    why = [p for p in rmcamplan.check(d, {"scenes": {k: sc}}) if p.startswith(k)]
    meas = meas if meas is not None else rmcammeasure.load(d)
    row = (meas.get("scenes") or {}).get(k)
    if not row or not rmcammeasure.fresh(d, k, meas):
        why.append(f"{k}: not measured on the current shots (sh bin/studio remotion camera measure {d.name} {k})")
    else:
        why += [f"{k} {m['shot']}: the plan says {m['field']} {m['plan']!r}, the camera does {m['measured']!r}"
                for m in row.get("mismatch") or []]
    shots = set(sc.get("shots") or [])
    why += [f"{k} {r['shot']}: camcheck {r['rule']} ({r.get('detail', '')})" for r in _camcheck_rows(d) if r.get("shot") in shots]
    if open_notes(d).get(k):
        why.append(f"{k}: open notes: send them to Claude first")
    return why


def scene_state(d: Path, k: str, plan: dict = None, sigs: dict = None, pending: bool = False) -> str:
    """not_reached (no words yet) · ready · waiting · approved · stale."""
    plan = plan if plan is not None else rmcamplan.load(d)
    fp = fingerprint(d, k, plan, sigs)
    a = _approved(d).get(KEY.format(k))
    if a:
        if a.get("fingerprint") == fp and rmcammeasure.fresh(d, k):
            return "approved"                       # the same measured camera, measured on the shots as they are
        if a.get("fingerprint") == fingerprint(d, k, plan, sigs, legacy=True):
            return "approved"                       # approved before specs/081, nothing changed since
        # approved before, changed since: "waiting" once it was sent again as it is now (a resent round), else stale
        return "waiting" if pending or _sent_as_now(d, k, plan, sigs, fp) else "stale"
    sc = plan["scenes"].get(k) or {}
    if not (sc.get("plan") or "").strip():
        return "not_reached"
    return "waiting" if pending or _sent_as_now(d, k, plan, sigs, fp) else "ready"


def _sent_as_now(d: Path, k: str, plan: dict, sigs, fp: str) -> bool:
    """The scene was sent for review as it is now: with today's fingerprint, or with the one before specs/081 (a
    round sent before the change)."""
    sent = (_rounds(d).get(k) or {}).get("sent_fp")
    return bool(sent) and (sent == fp or sent == fingerprint(d, k, plan, sigs, legacy=True))


def items(d: Path, pending: bool = False) -> list:
    d = Path(d)
    try:
        plan = rmcamplan.load(d)
    except rmcamplan.PlanError as e:
        return [{"id": "?", "state": "ready", "error": e.message}]
    if not plan["scenes"]:
        return []
    sigs = _sigs(d)
    ap = _approved(d)
    return [{"id": k, "state": scene_state(d, k, plan, sigs, pending), "approved_at": (ap.get(KEY.format(k)) or {}).get("at"),
             "shots": sc.get("shots") or []} for k, sc in plan["scenes"].items()]


def overall(d: Path, pending: bool = False) -> str:
    st = [i["state"] for i in items(d, pending)]
    if not st:
        return "not_reached"
    if all(s == "approved" for s in st):
        return "approved"
    if pending:
        return "waiting"
    if "stale" in st:
        return "stale"
    return "not_reached" if all(s == "not_reached" for s in st) else "ready"


def approve(d: Path, k: str, base: str = None, source: str = "chat", by: str = "local") -> tuple:
    """(code, reasons): 0 approved (and the camera-book page written) · 1 cannot · 4 changed since shown."""
    from filmcheck import camerabook, points
    d = Path(d)
    plan = rmcamplan.load(d)
    if k not in plan["scenes"]:
        return 2, [f"no scene {k}"]
    fp = fingerprint(d, k, plan)
    if base is not None and base != fp:
        return 4, [f"{k} changed since it was shown: reload"]
    why = problems(d, k, plan)
    if why:
        return 1, why

    def f(rv):
        rv["approved"][KEY.format(k)] = {"fingerprint": fp, "at": points.now(), "by": by or "local", "source": source}
        rv["rejected"].pop(KEY.format(k), None)
    points._save(d, f)
    camerabook.write_page(d, k, plan["scenes"][k], (rmcammeasure.load(d).get("scenes") or {}).get(k) or {}, by)
    return 0, []


def approve_clean(d: Path, source: str = "chat", by: str = "local") -> tuple:
    done, why = [], []
    for it in items(d):
        if it["state"] == "approved":
            continue
        code, w = approve(d, it["id"], None, source, by)
        if code:
            why += w[:3]
        else:
            done.append(it["id"])
    return done, why


def send(d: Path, scenes=None) -> dict:
    """A new round for the scenes with changes (or the named ones); refused while one has a problem."""
    from filmcheck import points
    d = Path(d)
    plan = rmcamplan.load(d)
    sigs = _sigs(d)
    meas = rmcammeasure.load(d)
    p = Path(d) / ROUNDS
    p.parent.mkdir(parents=True, exist_ok=True)
    with shotnotes.locked(p):
        r = _rounds(d)
        sent = {}
        for it in items(d):
            k = it["id"]
            if scenes and k not in scenes or it["state"] == "approved" or not scenes and it["state"] == "not_reached":
                continue
            why = [w for w in problems(d, k, plan, meas) if "open notes" not in w]
            if why:
                raise CamError(f"{k} cannot be sent: " + "; ".join(why[:4]))
            row = r.setdefault(k, {})
            row["round"] = int(row.get("round") or 0) + 1
            row["sent_at"] = points.now()
            row["sent_fp"] = fingerprint(d, k, plan, sigs)
            sent[k] = row["round"]
        shotnotes.write_atomic(p, (json.dumps(r, indent=1) + "\n").encode())
    return sent


def gate_shots(d: Path, shots) -> list:
    """specs/076 R10: a part's video waits for the camera of the scenes its shots are in (not for all 78 scenes)."""
    if not applies(d):
        return []
    want = set(shots)
    plan = rmcamplan.load(d)
    st = {i["id"]: i["state"] for i in items(d)}
    return [f"Camera {k} ({sc['shots'][0]}–{sc['shots'][-1]}) is {st.get(k, '?').replace('_', ' ')} (approve it on the job page)"
            for k, sc in plan["scenes"].items() if want & set(sc.get("shots") or []) and st.get(k) != "approved"]


def gate(d: Path) -> list:
    why = []
    for it in items(d):
        if it["state"] != "approved":
            why.append(f"Camera {it['id']} is {it['state'].replace('_', ' ')} (approve it on the job page)")
    return why or ([] if items(d) else [f"no camera plan yet (sh bin/studio remotion camera scenes {Path(d).name} --write)"])


def waiting(d: Path) -> list:
    return [i["id"] for i in items(d) if i["state"] == "waiting"]


# ---------- notes ----------
def notes_base(d: Path) -> str:
    return NOTES.base(d)


def note_add(d: Path, scene: str, text: str, x=None, y=None, shot: str = None, by: str = "owner", b: str = None,
             images=None) -> dict:
    from filmcheck import design
    try:
        NOTES.check_base(d, b)
        scene = (scene or "").strip().upper()
        if scene not in rmcamplan.load(d)["scenes"]:
            raise CamError(f"no scene {scene or '?'}", "bad_scene", 2)
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        imgs = list(images or [])
        for im in imgs:
            if not design.image_path(d, im).is_file():
                raise CamError(f"no picture {im}", "bad_image", 2)
        if imgs and not (text or "").strip():
            text = "(see the picture)"
        book = NOTES.load(d)
        n = NOTES.new(book, scene, by=by, scene=scene, shot=shot or "", x=x, y=y, text=pins.text(text),
                      **({"images": imgs} if imgs else {}))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise CamError(e.message, e.code, e.exit_code()) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        doc = NOTES.load(d)
        for key, n in NOTES.all_notes(doc):
            if n.get("id") == nid:
                NOTES.delete(d, key, nid, b)
                return
    except pins.PinError as e:
        raise CamError(e.message, e.code, e.exit_code()) from None
    raise CamError(f"no note {nid}", "no_note", 2)


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(d, nid, text, done, b)
    except pins.PinError as e:
        raise CamError(e.message, e.code, e.exit_code()) from None


def notes_summary(d: Path) -> str:
    by = open_notes(d)
    n = sum(len(v) for v in by.values())
    return f"{n} Camera note{'' if n == 1 else 's'} on: {', '.join(sorted(by))}" if n else ""


def summary(d: Path, pending: bool = False) -> dict:
    """The app's Camera block: scenes with Claude's words, the measured words, mismatches, camcheck and notes."""
    d = Path(d)
    try:
        plan = rmcamplan.load(d)
    except rmcamplan.PlanError as e:
        return {"scenes": [], "state": "ready", "error": e.message}
    meas = rmcammeasure.load(d)
    sigs = _sigs(d)
    opn = open_notes(d)
    rounds = _rounds(d)
    ap = _approved(d)
    rows = []
    for k, sc in plan["scenes"].items():
        m = (meas.get("scenes") or {}).get(k) or {}
        rows.append({"id": k, "shots": sc.get("shots") or [], "kind": sc.get("kind") or "", "plan": sc.get("plan") or "",
                     "why": sc.get("why") or "", "book": sc.get("book") or [], "book_none": sc.get("book_none") or "",
                     "intents": rmcamplan.intents(sc), "measured": m.get("shots") or {}, "mismatch": m.get("mismatch") or [],
                     "fresh": rmcammeasure.fresh(d, k, meas) if m else False, "board": m.get("board"),
                     "state": scene_state(d, k, plan, sigs, pending), "fingerprint": fingerprint(d, k, plan, sigs),
                     "problems": problems(d, k, plan, meas), "open_notes": len(opn.get(k, [])),
                     "round": (rounds.get(k) or {}).get("round", 0),
                     "approved_at": (ap.get(KEY.format(k)) or {}).get("at")})
    try:
        notes = NOTES.load(d)
    except pins.PinError:
        notes = NOTES.empty()
    return {"scenes": rows, "state": overall(d, pending), "flat": not rmcamplan.is_3d(d), "notes": notes,
            "notes_base": notes_base(d)}
