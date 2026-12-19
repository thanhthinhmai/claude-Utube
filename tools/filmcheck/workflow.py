"""The full Remotion workflow on the app (specs/076): a Remotion film with film.json → "workflow": "full" walks
Script → Voice → Design → Animatic → Camera → Actions → Board (per part) → Video (per part) → Sound → Publish, each
step a review point of points.py that opens when the step before it is approved.

Wave 1 built Design, Board/Video per part. Wave 2 builds Animatic, Camera and Actions (BUILT2) for films with
"workflow_v": 2 (R15); on older workflow films they still report "soon" and do not block."""
import json
from pathlib import Path

STEPS = [("script", "Script"), ("voice", "Voice"), ("design", "Design"), ("animatic", "Animatic"), ("camera", "Camera"),
         ("actions", "Actions"), ("board", "Board"), ("video", "Video"), ("mix", "Sound"), ("publish", "Publish")]
WAVE2 = {"animatic", "camera", "actions"}       # specs/076 wave 2: "soon" on workflow_v 1 films
BUILT2 = {"actions", "animatic", "camera"}                             # the wave 2 steps that work (on films with workflow_v 2, R15)
PASSED = {"approved", "skipped", "soon", "off"}
ON = ["script", "voice", "design", "board", "video", "mix", "publish"]   # the points a workflow film turns on


def _doc(d: Path) -> dict:
    try:
        return json.loads((Path(d) / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def is_workflow(d: Path) -> bool:
    doc = _doc(d)
    return isinstance(doc, dict) and doc.get("engine") == "remotion" and doc.get("workflow") == "full"


def version(d: Path) -> int:
    """specs/076 R15: 2 turns Animatic, Camera and Actions on (film.json "workflow_v": 2); 1 keeps them "soon"."""
    doc = _doc(d)
    try:
        return int(doc.get("workflow_v") or 1) if is_workflow(d) else 0
    except (TypeError, ValueError):
        return 1


def wave2(d: Path) -> set:
    """The wave 2 steps still shown as "soon" for this film: the steps not built yet, and every one on a v1 film."""
    return set(WAVE2) if version(d) < 2 else set(WAVE2) - BUILT2


def items(d: Path, sid: str) -> list:
    """Per-item states of a step approved in pieces: [{id, state, approved_at}]."""
    d = Path(d)
    try:
        if sid == "design":
            from filmcheck import design
            return design.items(d)
        if sid == "board":
            from filmcheck import boardparts
            return [{"id": p["id"], "state": p["state"], "approved_at": p["approved_at"]} for p in boardparts.summary(d)]
        if sid == "video":
            from filmcheck import partvideo
            return partvideo.items(d)
        if sid == "camera" and version(d) >= 2:
            from filmcheck import rmcamera
            return [{"id": i["id"], "state": i["state"], "approved_at": i["approved_at"]} for i in rmcamera.items(d)]
    except Exception as e:                 # noqa: BLE001 - a broken declaration shows on the step, never hides it
        return [{"id": "?", "state": "ready", "error": getattr(e, "message", str(e))}]
    return []


PER_PART = {"camera", "board", "video"}      # approved part by part: the film goes on once the parts so far are done


def _passed(sid: str, st: str, its: list) -> bool:
    """A step lets the next one open when it is approved, or, for a step approved part by part (Camera scenes, Board
    and Video parts), when what was done so far is approved: some item approved and none sent, stale or drawn and not
    yet approved. The next part's items then come round again (the part's own gates still hold: gate_shots, Board)."""
    if st in PASSED:
        return True
    if sid not in PER_PART or not its:
        return False
    states = {i.get("state") for i in its}
    return "approved" in states and not states & {"waiting", "stale", "ready"}


def steps(d: Path, pending=frozenset()) -> list:
    """[{id, label, state, open, passed, items}] in film order; open = every step before it passed."""
    from filmcheck import points
    d = Path(d)
    out, opened, soon = [], True, wave2(d)
    for sid, label in STEPS:
        st = "soon" if sid in soon else points.state(d, sid, sid in pending)
        its = items(d, sid)
        ok = _passed(sid, st, its)
        out.append({"id": sid, "label": label, "state": st, "open": opened, "passed": ok, "items": its})
        if not ok:
            opened = False
    return out


def next_step(d: Path, pending=frozenset()):
    for s in steps(d, pending):
        if not s["passed"]:
            return s["id"]
    return None


def step_open(d: Path, sid: str, pending=frozenset()) -> bool:
    for s in steps(d, pending):
        if s["id"] == sid:
            return s["open"]
    return False


def gate(d: Path, sid: str) -> list:
    """[] when step sid may start: every step before it passed; else one reason per step that waits."""
    from filmcheck import points
    why, soon = [], wave2(Path(d))
    for s, label in STEPS:
        if s == sid:
            break
        if s in soon:
            continue
        st = points.state(Path(d), s)
        if not _passed(s, st, items(Path(d), s)):
            why.append(f"the {label} step is {st.replace('_', ' ')} (approve it on the job page)")
    return why
