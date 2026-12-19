"""specs/076 wave 2, R10: the camera plan of a Remotion film in words, scene by scene (episode/camera-plan.json).

Claude writes, before the camera is built, what each scene's camera does and why, as the reference demo describes its
takes; `rmcammeasure` measures the real camera and compares it with the structured intent of every shot.

A scene is a run of consecutive shots: one camPath (3D films, from out/camera.json), or one set (2D films), cut again
at part borders and at MAX_SHOTS shots. Scene ids K01, K02… are kept in the plan so they stay put when a shot changes."""
import json
import re
from pathlib import Path

MAX_SHOTS = 12
MOVES = ("still", "push", "pull", "pan", "tilt", "track", "rail", "orbit", "crane")
DIRS = ("left", "right", "up", "down", "in", "out", "")
HEIGHTS = ("low", "eye", "high")
CUTS = ("hard", "hidden", "bridge", "wipe")
KIND_MAX, PLAN_MIN, PLAN_MAX, WHY_MIN = 120, 40, 800, 10
SCENE_ID = re.compile(r"K[0-9]{2,3}")


class PlanError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def path(d: Path) -> Path:
    return Path(d) / "episode" / "camera-plan.json"


def load(d: Path) -> dict:
    try:
        doc = json.loads(path(d).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"scenes": {}}
    except ValueError as e:
        raise PlanError(f"episode/camera-plan.json is not valid JSON: {e}") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("scenes"), dict):
        raise PlanError("episode/camera-plan.json needs {\"scenes\": {…}}")
    return doc


def save(d: Path, doc: dict) -> None:
    from filmcheck import shotnotes
    path(d).parent.mkdir(parents=True, exist_ok=True)
    shotnotes.write_atomic(path(d), (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode())


def shot_order(d: Path) -> list:
    """The film's shot ids in order (timeline.json)."""
    from filmcheck import board
    tl = board.film(Path(d))["rm"]["timeline"]
    return [g["shot"] for g in tl.get("segments") or []] or [s["id"] for s in tl["shots"]]


def is_3d(d: Path) -> bool:
    p = Path(d) / "episode" / "index.tsx"
    return p.is_file() and "withCam(" in p.read_text(encoding="utf-8")


def _paths_3d(d: Path) -> dict:
    """{shot: a key of its camPath} from out/camera.json (065), for 3D films; {} when not measured yet."""
    try:
        cj = json.loads((Path(d) / "out" / "camera.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for sid, row in (cj.get("shots") or {}).items():
        p = row.get("path")
        out[sid] = json.dumps(p.get("keys") if isinstance(p, dict) else p, sort_keys=True) if p else f"solo:{sid}"
    return out


def propose(d: Path) -> list:
    """[[shots of scene 1], …]: by camPath (3D) or set (2D), cut at part borders and at MAX_SHOTS."""
    from filmcheck import board, boardparts
    d = Path(d)
    order = shot_order(d)
    if is_3d(d) and _paths_3d(d):
        key = _paths_3d(d)
    else:
        key = boardparts._set_of(d, board.film(d))
    part_of = {}
    try:
        for pid, p in boardparts.parts(d).items():
            for s in p["shots"]:
                part_of[s] = pid
    except Exception:          # noqa: BLE001 - a film without parts splits by set only
        pass
    out, run, cur = [], [], set()
    for s in order:
        k = {x for x in str(key.get(s, "")).split(",") if x} if not str(key.get(s, "")).startswith("[") else {key[s]}
        if run and (k and cur and not (k & cur) or part_of.get(s) != part_of.get(run[-1]) or len(run) >= MAX_SHOTS):
            out.append(run)
            run, cur = [], set()
        run.append(s)
        # a shot with no set (an insert, a close-up) stays in the scene it cuts into; two sets keep the shared one
        cur = (cur & k or cur) if cur and k else (cur or k)
    if run:
        out.append(run)
    return out


def write_missing(d: Path) -> list:
    """Add the proposed scenes for shots not in the plan yet (words empty). Returns the new scene ids."""
    doc = load(d)
    have = {s for sc in doc["scenes"].values() for s in sc.get("shots") or []}
    nums = [int(k[1:]) for k in doc["scenes"] if SCENE_ID.fullmatch(k)]
    n, new = max(nums or [0]), []
    for run in propose(d):
        run = [s for s in run if s not in have]
        if not run:
            continue
        n += 1
        k = f"K{n:02d}"
        doc["scenes"][k] = {"shots": run, "kind": "", "plan": "", "why": "", "book": [], "book_none": "",
                            "shots_plan": {}}
        new.append(k)
    if new:
        doc["scenes"] = dict(sorted(doc["scenes"].items(), key=lambda kv: _first(d, kv[1])))
        save(d, doc)
    return new


def _first(d: Path, sc: dict) -> int:
    order = {s: i for i, s in enumerate(shot_order(d))}
    return min((order.get(s, 10 ** 6) for s in sc.get("shots") or []), default=10 ** 6)


def intents(sc: dict) -> dict:
    """{shot: {move, dir, height, look, cut}}: `shots` when it is a dict of intents, else `shots_plan`."""
    return sc.get("shots_plan") or {}


def check(d: Path, doc: dict = None) -> list:
    """Problems of the plan: ["K03: …"]; [] when every shot is in exactly one scene with full words (FR-018a)."""
    doc = doc if doc is not None else load(d)
    order = shot_order(d)
    known, seen, out = set(order), {}, []
    for k, sc in doc["scenes"].items():
        if not SCENE_ID.fullmatch(k):
            out.append(f"{k}: a scene id is K01, K02, …")
        shots = sc.get("shots") or []
        if not shots:
            out.append(f"{k}: no shots")
        for s in shots:
            if s not in known:
                out.append(f"{k}: {s} is not a shot of the film")
            elif s in seen:
                out.append(f"{k}: {s} is also in {seen[s]}")
            else:
                seen[s] = k
        idx = [order.index(s) for s in shots if s in known]
        if idx and idx != list(range(min(idx), min(idx) + len(idx))):
            out.append(f"{k}: the shots must be consecutive")
        out += [f"{k}: {p}" for p in words_problems(sc)]
        for s, it in intents(sc).items():
            if s not in shots:
                out.append(f"{k}: the intent of {s} is outside the scene")
                continue
            out += [f"{k} {s}: {p}" for p in intent_problems(it)]
        miss = [s for s in shots if s not in intents(sc)]
        if miss:
            out.append(f"{k}: no camera intent for {', '.join(miss[:6])}{'…' if len(miss) > 6 else ''}")
    lost = [s for s in order if s not in seen]
    if lost:
        out.append(f"shots in no scene: {', '.join(lost[:8])}{'…' if len(lost) > 8 else ''} "
                   f"(sh bin/studio remotion camera scenes {Path(d).name} --write)")
    return out


def words_problems(sc: dict) -> list:
    out = []
    kind, plan, why = (sc.get("kind") or "").strip(), (sc.get("plan") or "").strip(), (sc.get("why") or "").strip()
    if not kind:
        out.append("no kind (one line: the place, who is there, what happens)")
    elif len(kind) > KIND_MAX:
        out.append(f"kind longer than {KIND_MAX} characters")
    if len(plan) < PLAN_MIN:
        out.append(f"the plan in words is missing or shorter than {PLAN_MIN} characters")
    elif len(plan) > PLAN_MAX:
        out.append(f"the plan is longer than {PLAN_MAX} characters")
    if len(why) < WHY_MIN:
        out.append("no why")
    if not (sc.get("book") or (sc.get("book_none") or "").strip()):
        out.append("name the camera-book pages used, or say in book_none why none fits (FR-018d)")
    return out


def intent_problems(it: dict) -> list:
    out = []
    if not isinstance(it, dict):
        return ["the intent is {move, dir, height, look, cut}"]
    if it.get("move") not in MOVES:
        out.append(f"move is one of {', '.join(MOVES)}")
    if (it.get("dir") or "") not in DIRS:
        out.append(f"dir is one of {', '.join(d for d in DIRS if d)} or empty")
    if it.get("height") not in HEIGHTS:
        out.append(f"height is one of {', '.join(HEIGHTS)}")
    if (it.get("cut") or "hard") not in CUTS:
        out.append(f"cut is one of {', '.join(CUTS)}")
    return out


def scene_of(d: Path, shot: str, doc: dict = None):
    doc = doc if doc is not None else load(d)
    for k, sc in doc["scenes"].items():
        if shot in (sc.get("shots") or []):
            return k
    return None
