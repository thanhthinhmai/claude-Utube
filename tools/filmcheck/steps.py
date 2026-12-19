"""The ten steps of a film and what a change makes run again (specs/026, data-model "Step"). Standard library only."""
import json
import time
from pathlib import Path

from filmcheck import points, report, tiers

STEPS = ["Treatment", "Script", "Cast", "Camera", "Design", "Board", "Voice", "Animatic", "Look", "Picture", "Shots", "Video", "Mix", "Render", "Self-check",
         "Publish"]
GRAPH = {"Design": ["Board", "Video"], "Video": ["Mix"], "Script": ["Cast", "Voice", "Design"], "Cast": ["Camera", "Board", "Picture", "Animatic"], "Camera": ["Board", "Animatic"], "Board": ["Animatic", "Video"], "Voice": ["Animatic", "Picture", "Mix"],
         "Animatic": ["Mix", "Render"], "Look": ["Picture"], "Picture": ["Shots"], "Shots": ["Render"], "Mix": ["Self-check"],
         "Render": ["Self-check"], "Self-check": ["Publish"], "Publish": []}
POINT_STEP = {"script": "Script", "cast": "Cast", "camera": "Camera", "design": "Design", "video": "Video", "board": "Board", "voice": "Voice", "animatic": "Animatic", "actions": "Board", "shots": "Shots", "mix": "Mix",
              "publish": "Publish"}
STEP_POINT = {v: k for k, v in POINT_STEP.items()}
AE_ONLY = ("Cast", "Camera", "Board", "Animatic")   # web page films have none of them (specs/034, 035, 039, 045)
WEB_ONLY = ("Look", "Picture", "Shots")             # AE films draw in After Effects and review the animatic
WORKFLOW = ("Design", "Video")                      # specs/076: only Remotion films in the full workflow
AE_LABEL = {"Mix": "Sound", "Render": "Final render"}
AE_GRAPH = {**GRAPH, "Mix": ["Render", "Self-check"]}   # AE films: the Sound comes before the final render (specs/037)


WORKFLOW_ORDER = ["Treatment", "Script", "Voice", "Design", "Board", "Video", "Look", "Picture", "Shots", "Mix", "Render",
                  "Self-check", "Publish"]   # specs/076: the full workflow's order (voice before the pictures)


def order(film_dir) -> list:
    """The steps in this film's order: a Remotion film on the full workflow has Voice before Design and Board."""
    return WORKFLOW_ORDER if film_dir is not None and points.is_workflow(Path(film_dir)) else STEPS


def hidden(film_dir) -> tuple:
    """The steps this film does not have: an AE film shows the Board only when its board point is on (What If films,
    or old ones turned on, specs/045 R13)."""
    d = Path(film_dir)
    if not points.is_ae(d):
        if points.is_workflow(d):
            return tuple(x for x in AE_ONLY if x != "Board") + ("Shots",)
        return AE_ONLY + WORKFLOW
    try:
        board = "board" in points.load(d)["on"]
    except Exception:                             # noqa: BLE001 — no points file yet
        board = False
    return (WEB_ONLY if board else WEB_ONLY + ("Board",)) + WORKFLOW


def after(step: str, film_dir=None) -> list:
    """Every step that depends on this one, in film order (only the film's own steps when film_dir is given)."""
    g = GRAPH
    if film_dir is not None:
        hide = hidden(film_dir)
        g = AE_GRAPH if points.is_ae(Path(film_dir)) else GRAPH
    seen, todo = set(), list(g.get(step, []))
    while todo:
        s = todo.pop()
        if s not in seen:
            seen.add(s)
            todo += g.get(s, [])
    if film_dir is not None:
        return [s for s in order(film_dir) if s in seen and s not in hide]
    return [s for s in STEPS if s in seen and s not in WORKFLOW]     # specs/076 steps belong to workflow films only


def impact(point: str, film_dir=None) -> list:
    """The steps that must run again when this point's work changes ("If you change this")."""
    return after(POINT_STEP[points.check_point(point)], film_dir)


def _mtime(p: Path) -> float:
    try:
        return p.stat().st_mtime
    except OSError:
        return 0.0


def _iso_time(s) -> float:
    try:
        return time.mktime(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
    except (TypeError, ValueError):
        return 0.0


def voice_problem(d: Path):
    """None when every voice line says the script and has its file; else why the voice must run again."""
    lines = d / "lines.json"
    if not lines.is_file() or not (d / "SCRIPT.md").is_file():
        return None
    try:
        rows = [r for r in json.loads(lines.read_text(encoding="utf-8")) if isinstance(r, dict)]
    except (OSError, ValueError):
        return "lines.json cannot be read"
    from filmcheck import qc, script
    try:
        sc = script.read_script(d / "SCRIPT.md")
    except script.ScriptError:
        return None
    said = [w for p in sc["paragraphs"] for w in qc.norm_words(p["text"])]
    voice = [w for r in rows for w in qc.norm_words(r.get("text", ""))]
    if said != voice:
        return "the voice lines do not say the current script"
    missing = [r["id"] for r in rows if r.get("id") and not (d / "voices" / f"{r['id']}.wav").is_file()]
    return f"{len(missing)} line(s) have no voice file" if missing else None


def _tier_state(d: Path, name: str, fp: str):
    t = tiers.load_tier(d, name)
    if not t:
        return None
    return "stale" if t.get("fingerprint") != fp else "done"


def cast_state(d: Path) -> tuple:
    """Cast step (AE films, specs/034): skipped · todo (no cast.json, or a character without sheet) · done."""
    why = points.cast_skip_reason(d)
    if why:
        return ("skipped", why)
    from filmcheck import cast
    if not cast.exists(d):
        return ("todo", "")
    try:
        doc = cast.load(d)
    except cast.CastError as e:
        return ("stale", e.message)
    missing = [c["id"] for c in doc["characters"] if not cast.has_sheet(d, c["id"])]
    return ("todo", f"no sheet: {', '.join(missing)}") if missing else ("done", "")


def camera_state(d: Path) -> tuple:
    """Camera step (AE films, specs/039): skipped (no camera library) · todo (no options, or shots without a still) · done."""
    why = points.camera_skip_reason(d)
    if why:
        return ("skipped", why)
    if not (d / "camera" / "options.json").is_file():
        return ("todo", "")
    miss = points.camera_missing(d)
    return ("todo", f"no still: {', '.join(miss)}") if miss else ("done", "")


def board_state(d: Path) -> tuple:
    """Board step (AE films, specs/045): skipped (point off: films made before the What If method) · todo (stills
    missing or not every shot checked, or a blocking item fails) · stale (a still is older than its shot) · done."""
    if not (points.is_ae(d) or points.is_remotion(d)):       # specs/073: a Remotion film has a Board too
        return ("skipped", "not an After Effects or Remotion film")
    if "board" not in points.load(d)["on"]:
        return ("skipped", "Board off for this film")
    from filmcheck import board
    try:
        s = board.summary(d)
    except board.BoardError as e:
        return ("stale", e.message)
    rows = s["shots"].values()
    old = [k for k, r in s["shots"].items() if r["state"] == "stale"]
    if old and all(r["state"] != "missing" for r in rows):
        return ("stale", f"older than the shot: {', '.join(old[:5])}")
    if s["state"] in ("clean", "sent"):
        return ("done", "")
    bad = [k for k, r in s["shots"].items() if r["state"] != "clean"]
    return ("todo", f"{len(bad)} shot(s) to draw, check or fix" if bad else "")


def workflow_state(d: Path, sid: str) -> tuple:
    """Design and Video steps (specs/076, a Remotion film on the full workflow): todo · stale · done."""
    from filmcheck import workflow
    try:
        if not workflow.is_workflow(d):
            return ("skipped", "not on the full workflow")
        from filmcheck import design, partvideo
        st = (design if sid == "design" else partvideo).overall(d)
    except Exception as e:                           # noqa: BLE001 — a broken file: say why on the rail
        return ("stale", str(getattr(e, "message", e))[:120])
    return {"approved": ("done", ""), "stale": ("stale", "changed since it was approved")}.get(st, ("todo", ""))


def animatic_state(d: Path) -> tuple:
    """Animatic step (AE films, specs/035): todo (no current draft) · done · stale (the draft is older than the shot
    lengths, the narration or the film's code)."""
    from filmcheck import animatic
    return animatic.step_state(d)


def base_states(film_dir: Path) -> dict:
    """{step: (state, note)} from the film's files only: done · todo · stale · skipped."""
    d = Path(film_dir)
    data = report.load(d)
    fp = tiers.fingerprint(d)
    out = {}
    out["Treatment"] = ("done", "") if (d / "TREATMENT.md").is_file() else ("todo", "")
    if (data.get("script") or {}).get("verdict") == "skipped":
        out["Script"] = ("skipped", "no narration")
        out["Voice"] = ("skipped", "no narration")
    else:
        out["Script"] = ("done", "") if (d / "SCRIPT.md").is_file() else ("todo", "")
        if (d / "voices").is_dir() and any((d / "voices").glob("*.wav")):
            why = voice_problem(d)
            out["Voice"] = ("stale", why) if why else ("done", "")
        else:
            out["Voice"] = ("todo", "")
    out["Cast"] = cast_state(d)
    out["Camera"] = camera_state(d)
    out["Board"] = board_state(d)
    out["Design"] = workflow_state(d, "design")
    out["Video"] = workflow_state(d, "video")
    out["Animatic"] = animatic_state(d) if points.is_ae(d) else ("skipped", "not an After Effects film")
    out["Look"] = ("done", "") if (d / "index.html").is_file() else ("todo", "")
    out["Picture"] = (_tier_state(d, "plan", fp) or "todo", "")
    out["Shots"] = (_tier_state(d, "shots", fp) or "todo", "")
    mix = d / "out" / "mix.wav"
    if mix.is_file():
        inputs = [d / "mix.json", d / "narration.json"] + sorted((d / "voices").glob("*.wav"))
        if points.is_ae(d):                          # specs/037: the sound plan and the Animatic's shot lengths
            inputs += [d / "sound" / "plan.json", d / "timing.json"]
        out["Mix"] = ("stale", "older than its inputs") if any(_mtime(p) > _mtime(mix) for p in inputs) else ("done", "")
    else:
        out["Mix"] = ("todo", "")
    video = d / "out" / "video.mp4"
    r = _tier_state(d, "render", fp)
    if r or video.is_file():
        if r == "stale":
            out["Render"] = ("stale", "the picture changed")
        elif mix.is_file() and video.is_file() and _mtime(mix) > _mtime(video):
            out["Render"] = ("stale", "the sound must be put back on the video")
        else:
            out["Render"] = ("done", "")
    else:
        out["Render"] = ("todo", "")
    f = _tier_state(d, "final", fp)
    if f:
        final_at = _iso_time((tiers.load_tier(d, "final") or {}).get("at"))
        out["Self-check"] = ("stale", "") if f == "stale" or (video.is_file() and _mtime(video) > final_at + 1) else ("done", "")
    else:
        out["Self-check"] = ("todo", "")
    pub = data.get("publish")
    if pub:
        at = _iso_time(pub.get("at"))
        newer = _mtime(d / "publish" / "pack.json") > at + 1 or _mtime(video) > at + 1
        out["Publish"] = ("stale", "") if newer else ("done", "")
    else:
        out["Publish"] = ("todo", "")
    return out


def status(film_dir: Path, job_step: str = None, pending: set = frozenset(), busy: dict = None) -> list:
    """[{name, state, note, point}] for the step rail: base states, then the job's own step (running), the review
    points that wait (waiting), the busy lock (running) and stale steps after a change (data-model)."""
    d = Path(film_dir)
    base = base_states(d)
    pst = points.status(d, pending)
    out = []
    ae = points.is_ae(d)
    hide = hidden(d)
    for name in order(d):
        if name in hide:
            continue                     # each kind of film shows only its own steps (specs/034, 035)
        state, note = base[name]
        pt = STEP_POINT.get(name)
        info = pst.get(pt) if pt else None
        if info:
            if info["state"] == "waiting":
                state, note = "waiting", "Review now"
            elif info["state"] == "approved" and state == "done":
                note = "Approved"
            elif info["state"] == "off" and state == "done":
                note = "Not reviewed"
        if busy and busy.get("step") == name:
            state, note = "running", "Busy"
        elif job_step and job_step == name and state != "waiting":
            state = "running"
        out.append({"name": name, "label": AE_LABEL.get(name, name) if ae else name, "state": state, "base": base[name][0], "note": note, "point": pt,
                    "review_on": bool(info and info["on"]),
                    "approved_at": info["approved_at"] if info and info["state"] == "approved" else None})
    return out
