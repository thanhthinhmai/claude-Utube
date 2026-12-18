"""The full Remotion workflow on the app (specs/076): a Remotion film with film.json → "workflow": "full" walks
Script → Voice → Design → Animatic → Camera → Actions → Board (per part) → Video (per part) → Sound → Publish, each
step a review point of points.py that opens when the step before it is approved.

Wave 1 builds Design, Board/Video per part; Animatic, Camera and Actions report "soon" and do not block (WAVE2)."""
import json
from pathlib import Path

STEPS = [("script", "Script"), ("voice", "Voice"), ("design", "Design"), ("animatic", "Animatic"), ("camera", "Camera"),
         ("actions", "Actions"), ("board", "Board"), ("video", "Video"), ("mix", "Sound"), ("publish", "Publish")]
WAVE2 = {"animatic", "camera", "actions"}       # specs/076 wave 2: shown as "soon" until it ships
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
    except Exception as e:                 # noqa: BLE001 - a broken declaration shows on the step, never hides it
        return [{"id": "?", "state": "ready", "error": getattr(e, "message", str(e))}]
    return []


def steps(d: Path, pending=frozenset()) -> list:
    """[{id, label, state, open, items}] in film order; open = every step before it passed."""
    from filmcheck import points
    d = Path(d)
    out, opened = [], True
    for sid, label in STEPS:
        st = "soon" if sid in WAVE2 else points.state(d, sid, sid in pending)
        out.append({"id": sid, "label": label, "state": st, "open": opened, "items": items(d, sid)})
        if st not in PASSED:
            opened = False
    return out


def next_step(d: Path, pending=frozenset()):
    for s in steps(d, pending):
        if s["state"] not in PASSED:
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
    why = []
    for s, label in STEPS:
        if s == sid:
            break
        if s in WAVE2:
            continue
        st = points.state(Path(d), s)
        if st not in PASSED:
            why.append(f"the {label} step is {st.replace('_', ' ')} (approve it on the job page)")
    return why
