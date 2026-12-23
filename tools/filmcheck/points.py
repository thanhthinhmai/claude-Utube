"""Review points of a film (specs/026, data-model "Point", "Film reviews"): which points are on, the fingerprint of
each point's files, approvals in checks.json → reviews, and the gates of voice make and render. Standard library only."""
import hashlib
import json
import time
from pathlib import Path

from filmcheck import report, tiers

POINTS = ("script", "cast", "camera", "design", "board", "voice", "animatic", "actions", "shots", "video", "mix", "publish")
DEFAULT_ON = ["script", "shots"]
AE_ON = ("cast", "camera", "animatic")  # on by default for After Effects films unless turned off (specs/034, 035, 039)
STEP = {"script": "Script", "cast": "Cast", "camera": "Camera", "design": "Design", "video": "Video", "board": "Board", "voice": "Voice", "animatic": "Animatic", "actions": "Actions", "shots": "Shots", "mix": "Mix",
        "publish": "Publish"}
AE_ONLY = ("cast", "camera", "board", "animatic")  # skipped for web page films
WHATIF_ON = ("board",)                  # specs/045: on by default only for AE films made the What If way (film.json method)
WEB_ONLY = ("shots",)                   # skipped for AE films: they review the animatic (specs/035 R10)
WORKFLOW_ONLY = ("design", "video")      # specs/076: only Remotion films in the full workflow (film.json "workflow")
LOCKED = {"approved", "waiting"}            # a point in these states cannot be turned on or off (data-model)


class PointError(Exception):
    """Bad input (exit code 2)."""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def check_point(p: str) -> str:
    if p not in POINTS:
        raise PointError(f"unknown review point \"{p}\" (one of {', '.join(POINTS)})")
    return p


def parse_list(text) -> list:
    """'script,shots' or ['script','shots'] or 'none' → ordered list of points."""
    items = text if isinstance(text, (list, tuple)) else str(text or "").replace(" ", "").split(",")
    items = [x for x in items if x and x != "none"]
    for x in items:
        check_point(x)
    return [p for p in POINTS if p in items]


# ---------- fingerprints by part (research R2) ----------
_HASHED: dict = {}            # (rel, size, mtime_ns)… → digest: a page shows every point's state, each re-hashing the
                              # same files (a master video, 315 shots of code); an unchanged file set is not read again


def _hash(d: Path, files: list) -> str:
    fs = sorted((f for f in files if f.is_file()), key=lambda f: f.relative_to(d).as_posix())
    try:
        sig = tuple((str(p), st.st_size, st.st_mtime_ns) for p in fs for st in (p.stat(),))
    except OSError:
        sig = None
    if sig is not None and sig in _HASHED:
        return _HASHED[sig]
    h = hashlib.sha256()
    for p in fs:
        h.update(p.relative_to(d).as_posix().encode() + b"\0")
        h.update(p.read_bytes())
        h.update(b"\0")
    out = h.hexdigest()[:16]
    if sig is not None and all(x[2] < time.time_ns() - 2_000_000_000 for x in sig):   # settled files only
        if len(_HASHED) > 2000:
            _HASHED.clear()
        _HASHED[sig] = out
    return out


def fingerprint(film_dir: Path, point: str) -> str:
    d = Path(film_dir)
    check_point(point)
    if point == "voice":
        return tiers.fingerprint(d, "voice")
    if point == "shots":
        return tiers.fingerprint(d)
    if point == "cast":
        from filmcheck import cast
        return cast.fingerprint(d) if cast.exists(d) else ""
    if point == "animatic" and rm_camera(d):          # specs/076 R9: the Remotion animatic (rmanimatic.py)
        from filmcheck import rmanimatic
        return rmanimatic.fingerprint(d)
    if point == "animatic":
        return animatic_fingerprint(d)
    if point == "camera" and rm_camera(d):
        from filmcheck import rmcamera
        return rmcamera.fingerprint(d)
    if point == "actions":                            # specs/076 R11: every declared action
        from filmcheck import rmactions
        return rmactions.fingerprint(d) if rm_camera(d) else ""
    if point == "camera":
        return camera_fingerprint(d)
    if point == "mix" and is_remotion(d):           # specs/044: the master and its loudness report
        fin = rm_final(d)
        return _hash(d, ([fin] if fin else []) + [d / "out" / "report.json"])
    if point == "board":                            # specs/045
        from filmcheck import board
        return board.fingerprint(d)
    if point == "design":                           # specs/076: every group's sheets and open notes
        from filmcheck import design
        return design.fingerprint(d) if is_workflow(d) else ""
    if point == "video":                            # specs/076: every part video
        from filmcheck import partvideo
        return partvideo.fingerprint(d) if is_workflow(d) else ""
    files = {"script": ["SCRIPT.md", "SOURCES.md"], "mix": ["mix.json", "out/mix.wav"],
             "publish": ["publish/pack.json"]}[point]
    if point == "mix" and is_ae(d):                 # specs/037: the sound plan and its notes are part of the mix point
        files = files + ["sound/plan.json", "sound/notes.json", "timing.json", "narration.json"]   # FR-029
    return _hash(d, [d / f for f in files])


def animatic_fingerprint(d: Path) -> str:
    """specs/035 R11: the shot lengths, narration.json, the open draft notes and the film's code (ae/*.jsx, cast.json)."""
    h = hashlib.sha256()
    try:
        t = json.loads((d / "timing.json").read_text(encoding="utf-8"))
        h.update(json.dumps(t.get("frames"), sort_keys=True).encode())
    except (OSError, ValueError):
        h.update(b"no timing")
    h.update(b"\0")
    try:
        notes = json.loads((d / "animatic" / "notes.json").read_text(encoding="utf-8"))
        opn = {s: [n for n in (v or {}).get("notes", []) if not n.get("done")] for s, v in (notes.get("shots") or {}).items()}
        opn = {s: ns for s, ns in opn.items() if ns}
        if opn:                                   # no open note = no notes file: answered notes give the approval back
            h.update(json.dumps(opn, sort_keys=True).encode())
    except (OSError, ValueError, AttributeError):
        pass
    h.update(b"\0")
    h.update(_hash(d, [d / "narration.json", d / "cast" / "cast.json", *sorted((d / "ae").glob("*.jsx"))]).encode())
    return h.hexdigest()[:16]


CAM_PLAN_KEYS = ("size", "people", "card", "action", "outdoor", "prop", "engine")
CAM_OPT_KEYS = ("n", "size", "move", "rate_pct_s", "ease", "ease_ae", "start", "transition")


def camera_fingerprint(d: Path) -> str:
    """specs/039 R9: the shots, the plan fields the similarity reads, each shot's chosen option and its length-free
    numbers, and the open Camera notes. zoom_pct and drift_px follow the shot length (retime), so they are left out."""
    from filmcheck import camnotes, camsuggest
    h = hashlib.sha256()
    try:
        doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    plans = doc.get("shot_plan") or {}
    shots = list(doc.get("shots") or [])
    h.update(json.dumps([[s, {k: (plans.get(s) or {}).get(k) for k in CAM_PLAN_KEYS}] for s in shots],
                        sort_keys=True).encode())
    o = camsuggest.load(d) or {}
    chosen = {}
    for s, row in (o.get("shots") or {}).items():
        n = (row.get("choice") or {}).get("n")
        opt = next((x for x in row.get("options") or [] if x.get("n") == n), None)
        chosen[s] = {k: (opt or {}).get(k) for k in CAM_OPT_KEYS}
    h.update(b"\0" + json.dumps(chosen, sort_keys=True).encode())
    opn = {s: [[n.get("id"), n.get("text")] for n in ns] for s, ns in camnotes.open_notes(d).items()}
    if opn:
        h.update(b"\0" + json.dumps(opn, sort_keys=True).encode())
    return h.hexdigest()[:16]


def camera_missing(d: Path) -> list:
    """Shots without camera options or without the still of their chosen option (★ when none is chosen)."""
    from filmcheck import camsuggest
    try:
        shots = json.loads((d / "film.json").read_text(encoding="utf-8")).get("shots") or []
    except (OSError, ValueError):
        return []
    o = camsuggest.load(d) or {}
    out = []
    for s in shots:
        row = (o.get("shots") or {}).get(s)
        opts = (row or {}).get("options") or []
        n = ((row or {}).get("choice") or {}).get("n")          # untouched: ★ (approve takes it)
        opt = next((x for x in opts if x.get("n") == n), None) if n else \
            next((x for x in opts if x.get("recommended")), opts[0] if opts else None)
        if not opt or not opt.get("still") or not (d / opt["still"]).is_file():
            out.append(s)
    return out


def camera_skip_reason(d: Path):
    """Why the Camera point does not apply: not an AE film, or no camera library for the film's style (FR-020)."""
    if not is_ae(d):
        return "not an After Effects film"
    if (d / "camera" / "options.json").is_file():
        return None
    from filmcheck import stylerefs
    try:
        doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    slug = doc.get("style") or stylerefs.slug_of(d)
    if slug and (stylerefs.style_dir(d, slug) / "camera.json").is_file():
        return None
    return "the style has no camera library (learn camera, then learn save)"


# ---------- state ----------
def is_ae(film_dir: Path) -> bool:
    from ae import film as filmdoc
    return filmdoc.engine(film_dir) == "ae"


def is_remotion(film_dir: Path) -> bool:
    from ae import film as filmdoc
    return filmdoc.engine(film_dir) == "remotion"


def remotion_board(film_dir: Path) -> bool:
    """specs/073: `remotion new` writes film.json "board": true; older Remotion films keep the Board off."""
    try:
        return json.loads((Path(film_dir) / "film.json").read_text(encoding="utf-8")).get("board") is True
    except (OSError, ValueError, AttributeError):
        return False


def rm_camera(film_dir: Path) -> bool:
    """specs/076 R10: the Camera step of a Remotion film on the full workflow v2 (scenes; rmcamera.py)."""
    from filmcheck import workflow
    return workflow.is_workflow(Path(film_dir)) and workflow.version(Path(film_dir)) >= 2


def is_workflow(film_dir: Path) -> bool:
    """specs/076: a Remotion film in the full workflow on the app (film.json "workflow": "full")."""
    from filmcheck import workflow
    return workflow.is_workflow(Path(film_dir))


def whatif(film_dir: Path) -> bool:
    """specs/045 R13: an AE film made after the What If method came (film.json "method": "whatif"); older films keep
    the points they had, so they build and gate exactly as before (FR-017)."""
    try:
        return json.loads((Path(film_dir) / "film.json").read_text(encoding="utf-8")).get("method") == "whatif"
    except (OSError, ValueError, AttributeError):
        return False


def _with_ae(film_dir: Path, on: list, off: list) -> list:
    """AE films have the cast point on unless it was turned off for the film (FR-002)."""
    if is_workflow(film_dir):                   # specs/076: every step of the full workflow is a review point
        from filmcheck import workflow
        on = on + [p for p in workflow.ON if p not in on and p not in off]
        if workflow.version(Path(film_dir)) >= 2:   # specs/076 R15: the built wave 2 steps
            on = on + [p for p in sorted(workflow.BUILT2) if p in POINTS and p not in on and p not in off]
    if is_remotion(film_dir) and remotion_board(film_dir) and "board" not in on and "board" not in off:
        on = on + ["board"]                     # specs/073 FR-012: new Remotion films (film.json "board": true)
    if is_ae(film_dir):
        on = on + [p for p in AE_ON if p not in on and p not in off]
        if whatif(film_dir):
            on = on + [p for p in WHATIF_ON if p not in on and p not in off]
    return [p for p in POINTS if p in on]


_REVIEWS: dict = {}          # {checks.json: (its bytes, its "reviews")}: a job page view asks ~1000 times


def _reviews(film_dir: Path) -> dict:
    """checks.json's "reviews", parsed again only when the file's bytes change (reading is cheap, parsing is not)."""
    p = Path(film_dir) / "checks.json"
    try:
        raw = p.read_bytes()
    except OSError:
        raw = None
    hit = _REVIEWS.get(str(p))
    if raw is not None and hit and hit[0] == raw:
        return hit[1]
    r = report.load(Path(film_dir)).get("reviews") or {}
    if raw is not None:
        _REVIEWS[str(p)] = (raw, r)
    return r


def load(film_dir: Path) -> dict:
    r = _reviews(film_dir)
    on = r.get("on")
    off = list(r.get("off") or [])
    return {"on": _with_ae(Path(film_dir), list(DEFAULT_ON) if on is None else list(on), off), "off": off,
            "from": r.get("from") or ("studio default" if on is None else None),
            "approved": {k: dict(v) if isinstance(v, dict) else v for k, v in (r.get("approved") or {}).items()},
            "skipped": {k: dict(v) if isinstance(v, dict) else v for k, v in (r.get("skipped") or {}).items()},
            "rejected": {k: dict(v) if isinstance(v, dict) else v for k, v in (r.get("rejected") or {}).items()}}


def _save(film_dir: Path, fn) -> dict:
    def put(x):
        cur = x.get("reviews") or {}
        rv = {"on": cur.get("on"), "off": list(cur.get("off") or []), "from": cur.get("from"), "approved": dict(cur.get("approved") or {}),
              "skipped": dict(cur.get("skipped") or {}), "rejected": dict(cur.get("rejected") or {})}
        if rv["on"] is None:
            rv["on"], rv["from"] = list(DEFAULT_ON), "studio default"
        fn(rv)
        x["reviews"] = rv
    return report.update(Path(film_dir), put)["reviews"]


def is_remotion(film_dir) -> bool:
    from ae import film as filmdoc
    return filmdoc.engine(film_dir) == "remotion"


def rm_final(d: Path):
    """out/<slug>-final.mp4 of a Remotion film (the master), or None."""
    try:
        slug = json.loads((d / "film.json").read_text(encoding="utf-8")).get("slug") or d.name
    except (OSError, ValueError, AttributeError):
        slug = d.name
    p = d / "out" / f"{slug}-final.mp4"
    return p if p.is_file() else None


def rm_mix_problems(d: Path) -> list:
    """specs/044 FR-017: the master exists, its loudness was measured, and it is newer than the voice, music, effects
    and episode.json."""
    fin = rm_final(d)
    if fin is None:
        return ["there is no master yet (sh bin/studio remotion render <film>)"]
    try:
        rep = json.loads((d / "out" / "report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rep = {}
    why = [] if isinstance(rep, dict) and rep.get("lufs") is not None else ["out/report.json has no loudness"]
    srcs = sorted((d / "public").glob("*.wav")) + [d / "episode" / "episode.json"]
    newer = [p for p in srcs if p.is_file() and p.stat().st_mtime > fin.stat().st_mtime]
    if newer:
        why.append(f"the master is older than {newer[0].relative_to(d).as_posix()}: render again")
    return why


def narrated(film_dir: Path) -> bool:
    d = Path(film_dir)
    if (report.load(d).get("script") or {}).get("verdict") == "skipped":
        return False
    return (d / "SCRIPT.md").is_file() or (d / "lines.json").is_file()


def reached(film_dir: Path, point: str) -> bool:
    """The point's work exists, so it can be reviewed."""
    d = Path(film_dir)
    if point in ("voice", "mix") and is_remotion(d):     # specs/044 FR-017
        return (d / "public" / "voice.wav").is_file() if point == "voice" else rm_final(d) is not None
    return {"script": (d / "SCRIPT.md").is_file(),
            "voice": (d / "voices").is_dir() and any((d / "voices").glob("*.wav")),
            "shots": tiers.load_tier(d, "shots") is not None,
            "mix": (d / "out" / "mix.wav").is_file(),
            "publish": (d / "publish" / "pack.json").is_file(),
            "cast": _cast_reached(d),
            "camera": point == "camera" and (_rmcam_reached(d) if rm_camera(d) else
                                             (d / "camera" / "options.json").is_file() and not camera_missing(d)),
            "board": point == "board" and _board_reached(d),
            "design": point == "design" and _design_reached(d),
            "video": point == "video" and _video_reached(d),
            "actions": point == "actions" and _actions_reached(d),
            "animatic": point == "animatic" and ((d / "animatic" / "animatic.mp4").is_file() if rm_camera(d)
                                                 else _animatic_reached(d))}[point]


def _actions_reached(d: Path) -> bool:
    from filmcheck import rmactions
    return rm_camera(d) and any(i["state"] != "not_reached" for i in rmactions.items(d))


def _rmcam_reached(d: Path) -> bool:
    from filmcheck import rmcamplan
    try:
        return any((sc.get("plan") or "").strip() for sc in rmcamplan.load(d)["scenes"].values())
    except rmcamplan.PlanError:
        return True


def _design_reached(d: Path) -> bool:
    from filmcheck import design
    return design.exists(d) and bool(design.load(d)["sheets"])


def _video_reached(d: Path) -> bool:
    from filmcheck import partvideo
    return bool(partvideo.load(d)["parts"])


def _board_reached(d: Path) -> bool:
    from filmcheck import board
    return board.reached(d)


def _animatic_reached(d: Path) -> bool:
    """The voice is approved, or not reviewed (off/skipped), and the voice exists (specs/035 data-model)."""
    if narrated(d) and not ((d / "voices").is_dir() and any((d / "voices").glob("*.wav"))):
        return False
    return state(d, "voice") in ("approved", "off", "skipped")


def _cast_reached(d: Path) -> bool:
    from filmcheck import cast
    try:
        return cast.exists(d) and bool(cast.load(d)["characters"])
    except cast.CastError:
        return True             # a broken cast.json must be fixed, not skipped


def skip_reason(film_dir: Path, point: str):
    """Why a point does not apply to this film, or None."""
    if point == "cast":
        return cast_skip_reason(film_dir)
    if point in ("camera", "animatic", "actions") and rm_camera(film_dir):     # specs/076 wave 2 on a workflow v2 film
        return None
    if point == "actions":
        return "not a film in the full Remotion workflow v2"
    if point == "camera":
        return camera_skip_reason(Path(film_dir))
    if point in WORKFLOW_ONLY and not is_workflow(film_dir):
        return "not a film in the full Remotion workflow"
    if point == "shots" and is_workflow(film_dir):
        return "the Board and Video per part replace the Shots review"
    if point == "board" and not is_ae(film_dir) and not is_remotion(film_dir):
        return "not an After Effects or Remotion film"
    if point == "animatic" and not is_ae(film_dir):
        return "not an After Effects film"
    if point in WEB_ONLY and is_ae(film_dir):
        return "AE films review the animatic"
    return None


def cast_skip_reason(film_dir: Path):
    """Why the cast point does not apply: not an AE film, or a film without characters."""
    d = Path(film_dir)
    if not is_ae(d):
        return "not an After Effects film"
    from filmcheck import cast
    try:
        if cast.exists(d) and not cast.load(d)["characters"]:
            return "no characters"
    except cast.CastError:
        return None
    return None


def state(film_dir: Path, point: str, pending: bool = False) -> str:
    """off · skipped · not_reached · ready (work exists, not approved) · waiting · approved · stale · rejected."""
    d = Path(film_dir)
    rv = load(d)
    if point in ("script", "voice") and not narrated(d):
        return "skipped"
    if skip_reason(d, point):
        return "skipped"
    if point not in rv["on"]:
        return "off"
    if point == "board" and is_remotion(d):           # specs/075: a film in parts is approved part by part
        from filmcheck import boardparts
        if boardparts.declared(d):
            return boardparts.overall(d, pending)
    if point == "design":                             # specs/076: approved group by group
        from filmcheck import design
        return design.overall(d, pending)
    if point == "camera" and rm_camera(d):            # specs/076 R10: approved scene by scene
        from filmcheck import rmcamera
        return rmcamera.overall(d, pending)
    if point == "actions" and rm_camera(d):           # specs/076 R11: approved action by action
        from filmcheck import rmactions
        return rmactions.overall(d, pending)
    if point == "video":                              # specs/076: approved part by part
        from filmcheck import partvideo
        return partvideo.overall(d, pending)
    if point == "cast" and not pending and reached(d, point):
        from filmcheck import cast
        try:
            if cast.all_approved(d):
                return "approved"                   # every character approved with its current pictures
        except cast.CastError:
            return "ready"
        # not every character is approved: never "approved" from the point's saved approval (its fingerprint leaves
        # out cast-notes.json), so a note written after "Approve cast" stops the voice again (FR-003, SC-002)
        if rv["approved"].get(point):
            return "stale"
        return "rejected" if rv["rejected"].get(point) else "ready"
    a = rv["approved"].get(point)
    if pending:
        return "waiting"
    if a:
        if a.get("fingerprint") == fingerprint(d, point):
            return "approved"
        if point == "voice" and is_remotion(d) and a.get("fingerprint") == tiers.fingerprint(d, "voice", legacy=True):
            return "approved"                   # approved before the voice left shots out of its fingerprint
        return "stale"
    if rv["rejected"].get(point):
        return "rejected"
    return "ready" if reached(d, point) else "not_reached"


def status(film_dir: Path, pending: set = frozenset()) -> dict:
    d = Path(film_dir)
    rv = load(d)
    out = {}
    for p in POINTS:
        a = rv["approved"].get(p) or {}
        out[p] = {"on": p in rv["on"], "state": state(d, p, p in pending), "fingerprint": fingerprint(d, p),
                  "approved_at": a.get("at"), "by": a.get("by"), "source": a.get("source")}
    return out


def set_on(film_dir: Path, points, origin: str = None, pending: set = frozenset(), chosen: bool = False) -> list:
    """Turn points on or off for this film; a point that is approved (still valid) or waiting cannot change.
    chosen: the list was picked by a person (new-job form, a channel's saved list), so a point of AE_ON missing
    from it stays off even when the film becomes an AE film later (FR-002). True = the chooser saw every point; a set
    = the AE_ON points the chooser saw (a channel list saved before specs/035 never chose about the animatic)."""
    d = Path(film_dir)
    want = parse_list(points)
    cur = load(d)["on"]
    for p in POINTS:
        if (p in want) != (p in cur) and state(d, p, p in pending) in LOCKED:
            raise PointError(f"the {p} review is {state(d, p, p in pending)}; it cannot be turned "
                             + ("off" if p in cur else "on") + " now")

    def f(rv):
        rv["on"] = want
        known = set(AE_ON + WHATIF_ON) if chosen is True or is_ae(d) else set(chosen or ())
        prev = list(rv.get("off") or [])
        rv["off"] = [p for p in AE_ON + WHATIF_ON if p not in want and (p in known or p in prev)]
        if origin:
            rv["from"] = origin
    return _save(d, f)["on"]


# ---------- checks that must pass to approve (research R3) ----------
def checks_pass(film_dir: Path, point: str) -> list:
    d = Path(film_dir)
    check_point(point)
    if point == "script":
        from filmcheck import script
        try:
            r = script.check(d, customer_round=True)
        except script.ScriptError as e:
            return [str(e)]
        if r["pass"]:
            return []
        failed = [k for k, ok in r["hard"].items() if not ok]
        return [f"the script check does not pass ({r['score']}/10" + (f"; failed: {', '.join(failed)}" if failed else "") + ")"]
    if point == "voice":
        t = tiers.load_tier(d, "voice")
        if not t or t.get("fingerprint") not in (tiers.fingerprint(d, "voice"), tiers.fingerprint(d, "voice", legacy=True)):
            return ["the voice check has not run on the current voice (run: sh bin/studio qc voice <film>)"]
        n = sum(1 for i in t["issues"] if i["severity"] == "block" and not i.get("excepted"))
        return [f"the voice check has {n} open problem(s)"] if not t["pass"] else []
    if point == "shots":
        why = tiers.gate(d)
        return why
    if point == "cast":
        from filmcheck import cast
        try:
            doc = cast.load(d)
        except cast.CastError as e:
            return [e.message]
        bad = cast.validate(doc)
        if bad:
            return [f"cast/cast.json: {bad[0][2]}" + (f" ({bad[0][0]})" if bad[0][0] else "")]
        notes = cast.open_notes(d)
        why = [f"{c['id']}: no cast sheet yet" for c in doc["characters"] if not cast.has_sheet(d, c["id"])]
        why += [f"{cid}: {n} open note(s)" for cid, n in notes.items() if n]
        return why
    if point == "animatic" and rm_camera(d):
        from filmcheck import rmanimatic
        return rmanimatic.problems(d)
    if point == "animatic":
        from filmcheck import animatic
        return animatic.problems(d)
    if point in WORKFLOW_ONLY:                      # specs/076: each group or part is checked when it is approved
        return []
    if point == "board":                            # specs/045 FR-004: no blocking item failing, every shot checked
        from filmcheck import board
        return board.problems(d)
    if point in ("camera", "actions") and rm_camera(d):
        return []
    if point == "camera":
        from filmcheck import camnotes
        miss = camera_missing(d)
        why = [f"no camera options or still for: {', '.join(miss)} (sh bin/studio camera suggest|stills {d.name})"] if miss else []
        why += [f"{s}: {len(ns)} open camera note(s)" for s, ns in camnotes.open_notes(d).items()]
        return why
    if point == "mix" and is_remotion(d):
        return rm_mix_problems(d)
    if point == "mix":
        mix = d / "out" / "mix.wav"
        if not mix.is_file():
            return ["there is no mix yet (out/mix.wav)"]
        extra = [d / "sound" / "plan.json", d / "timing.json"] if is_ae(d) else []
        newer = [p for p in [d / "mix.json", d / "narration.json"] + extra + sorted((d / "voices").glob("*.wav"))
                 if p.is_file() and p.stat().st_mtime > mix.stat().st_mtime]
        why = [f"the mix is older than {newer[0].relative_to(d).as_posix()}: mix again"] if newer else []
        if is_ae(d):                                 # specs/037 US3: open Sound notes wait for Claude's answer
            from filmcheck import soundnotes
            try:
                why += [f"{s}: {n} open sound note(s)" for s, n in soundnotes.open_counts(d).items() if n]
            except soundnotes.SoundNoteError as e:
                why.append(e.message)
        return why
    from filmcheck import publish
    try:
        r = publish.check(d, publish.read_pack(d))
    except publish.PublishError as e:
        return [str(e)]
    return [f"the publish pack has {len(r['problems'])} problem(s): {r['problems'][0]}"] if r["problems"] else []


def approve(film_dir: Path, point: str, base: str = None, source: str = "chat", by: str = "local",
            review_id: str = None, anyway: bool = False) -> tuple:
    """(code, reasons): 0 approved · 1 checks do not pass · 4 base is not the current fingerprint.
    anyway: approve the animatic with more silence than the limit (only the owner, FR-010)."""
    d = Path(film_dir)
    check_point(point)
    if source not in ("ui", "chat", "api", "reviewer", "autopilot"):
        raise PointError("source: ui, chat, api, reviewer or autopilot")
    fp = fingerprint(d, point)
    if base is not None and base != fp:
        return 4, [f"the {point} changed since it was shown (now {fp}, shown {base}): reload"]
    if point == "board" and is_remotion(d):           # specs/075: approving the Board approves every clean part
        from filmcheck import boardparts
        if boardparts.declared(d):
            try:
                done, why = boardparts.approve_clean(d, source, by)
            except Exception as e:               # noqa: BLE001 (BoardError: a bad board.parts)
                return 1, [getattr(e, "message", str(e))]
            return (1, why) if why else (0, [])
    if point == "camera" and rm_camera(d):            # specs/076 R10: every clean scene
        from filmcheck import rmcamera
        done, why = rmcamera.approve_clean(d, source, by)
        return (1, why) if why else (0, [])
    if point == "actions" and rm_camera(d):           # specs/076 R11: every clean action
        from filmcheck import rmactions
        done, why = rmactions.approve_clean(d, source, by)
        return (1, why) if why else (0, [])
    if point in WORKFLOW_ONLY:                        # specs/076: approving the step approves every clean group or part
        from filmcheck import design, partvideo
        done, why = (design if point == "design" else partvideo).approve_clean(d, source, by)
        return (1, why) if why else (0, [])
    why = checks_pass(d, point)
    if why:
        return 1, why
    if point == "cast":           # approving the point approves every character ("Approve cast", FR US1-3)
        from filmcheck import cast
        doc = cast.load(d)
        why = cast.approve(d, [c["id"] for c in doc["characters"]], "chat" if source == "chat" else "ui", by)
        if why:
            return 1, why
    extra = {}
    if point == "camera":         # approving takes every shot's choice (★ when untouched) into shot_plan
        from filmcheck import camsuggest
        try:
            camsuggest.choose_auto(d, by=by or "owner")
        except camsuggest.CameraError as e:
            return 1, [str(e)]
        fp = fingerprint(d, point)
    if point == "animatic" and not rm_camera(d):
        from filmcheck import animatic, rhythm
        sil = animatic.silence(d)
        if sil > rhythm.SILENCE_MAX:
            if not anyway:
                return 1, [f"silence {round(sil * 100)}% > {round(rhythm.SILENCE_MAX * 100)}%: approve anyway?"]
            extra = {"anyway": True, "silence": round(sil, 4)}

    def f(rv):
        rv["approved"][point] = {"fingerprint": fp, "at": now(), "by": by or "local", "source": source,
                                 "review_id": review_id, **extra}
        rv["rejected"].pop(point, None)
    _save(d, f)
    return 0, []


def reject(film_dir: Path, point: str, note: str, by: str = "local") -> None:
    def f(rv):
        rv["rejected"][point] = {"note": note, "at": now(), "by": by}
        rv["approved"].pop(point, None)
    _save(Path(film_dir), f)


def skip(film_dir: Path, point: str, reason: str) -> None:
    if not (reason or "").strip():
        raise PointError("a reason is needed")

    def f(rv):
        rv["skipped"][point] = {"reason": reason.strip(), "at": now(), "fingerprint": fingerprint(Path(film_dir), point)}
    _save(Path(film_dir), f)


# ---------- gates (research R5) ----------
def gate(film_dir: Path, point: str) -> list:
    """[] when the step after this point may run; else the reasons, each with the command to run."""
    d = Path(film_dir)
    if point == "board" and point in load(d)["on"] and is_remotion(d):   # specs/075: every part must be approved
        from filmcheck import boardparts
        if boardparts.declared(d):
            return boardparts.gate(d, None)
    if point == "design" and point in load(d)["on"] and is_workflow(d):   # specs/076: every group approved
        from filmcheck import design
        return design.gate(d)
    if point == "actions" and point in load(d)["on"] and rm_camera(d):    # specs/076 R11: every action approved
        from filmcheck import rmactions
        return rmactions.gate(d)
    if point == "camera" and point in load(d)["on"] and rm_camera(d):     # specs/076 R10: every scene approved
        from filmcheck import rmcamera
        return rmcamera.gate(d)
    if point == "video" and point in load(d)["on"] and is_workflow(d):    # specs/076: every part video approved
        from filmcheck import partvideo
        return partvideo.gate(d)
    st = state(d, point)
    if point == "board" and st == "not_reached":                 # specs/045 FR-006: the Board is on but not drawn yet
        return [f"no Board yet (sh bin/studio board build {d.name}, then board check)"]
    if point == "camera" and st == "not_reached":                # specs/039: the style has a camera library
        miss = camera_missing(d)
        return [f"no camera options or stills yet for {', '.join(miss) if miss else 'this film'} "
                f"(sh bin/studio camera suggest {d.name} then sh bin/studio camera stills {d.name})"]
    if st in ("off", "skipped", "approved", "not_reached"):      # not_reached: nothing to review (no SCRIPT.md, …)
        return []
    sk = load(d)["skipped"].get(point)
    if sk and sk.get("fingerprint") == fingerprint(d, point):
        return []
    if point == "cast":
        from filmcheck import cast
        try:
            names = cast.unapproved(d)
        except cast.CastError as e:
            return [e.message]
        if names:
            return [f"characters not approved: {', '.join(names)} (approve on the job page, or in the chat: "
                    f"sh bin/studio cast approve {d.name} --all --source chat)"]
        return []
    what = {"script": "the script review", "shots": "the shots review"}.get(point, f"the {point} review")
    if st == "stale":
        return [f"{what} was approved, but the {point} changed since (review again: sh bin/studio point approve {d.name} "
                f"{point} --source chat, or on the job page)"]
    return [f"{what} is not approved (approve on the job page, or in the chat: sh bin/studio point approve {d.name} "
            f"{point} --source chat)"]


def to_json(film_dir: Path) -> str:
    return json.dumps(status(film_dir), ensure_ascii=False)
