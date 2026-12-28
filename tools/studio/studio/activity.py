"""What the studio is doing now on a running job, in plain words (specs/081).

Reads the end of Claude's session file in the job folder and maps the tools it used to fixed phrases. Nothing raw
from the session (commands, paths, text) leaves this module: a customer may watch the page."""
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

TAIL = 256 * 1024                 # the end of the session file is enough for the last few tools
QUIET_S = 300                     # no activity for 5 minutes: the page says so

# a studio command (bin/studio … or $S …) → what it does; first match wins
STUDIO = [
    (r"review request", "Sending a step for your review"),
    (r"voice make|wi \S+ voice|remotion voice", "Recording the voice"),
    (r"qc voice|voice check", "Checking the voice"),
    (r"wi \S+ plan|qc plan|remotion keys|remotion follow", "Planning the shots"),
    (r"design suggest", "Planning the designs"),
    (r"design ", "Drawing the designs"),
    (r"animatic", "Building the animatic"),
    (r"camera |camboard|camcheck", "Planning the camera"),
    (r"actions ", "Working on the characters' actions"),
    (r"board ", "Drawing the board"),
    (r"remotion part", "Rendering a part of the video"),
    (r"remotion (render|fix|master)|wi \S+ master|video ", "Rendering the video"),
    (r"selfcheck", "Checking its own work"),
    (r"remotion (build|still|frames)|remotion wi \S+ (build|still)", "Building the film to check it"),
    (r"workflow|point status|job step", "Checking where the film is"),
    (r"remotion (stage|plates)", "Drawing the 3D scenes"),
    (r"sound|wi \S+ music", "Working on the sound"),
    (r"publish", "Preparing the publish pack"),
    (r"web fetch", "Reading a source"),
    (r"script ", "Writing the script"),
    (r"qc ", "Running the checks"),
]
EDIT = [
    (r"design\.tsx$", "Drawing the designs"),
    (r"actions\.json$", "Working on the characters' actions"),
    (r"parts\.tsx$", "Splitting the film into parts"),
    (r"(shots|index)\.tsx$|\.tsx$", "Drawing the shots"),
    (r"episode\.json$|timeline\.json$", "Editing the shot plan"),
    (r"SCRIPT\.md$|lines\.json$", "Writing the script"),
]
READ = [
    (r"\.(png|jpe?g|webp|gif)$", "Looking at a picture"),
    (r"/tools/remotion/kit/", "Studying the drawing kit"),
    (r"JOB\.md$|SKILL\.md$|/refs/|WORKFLOW\.md$|STYLE\.md$|TEMPLATE\.md$", "Reading the studio guide"),
    (r"/episode/", "Reading the episode"),
]
TOOLS = {"Grep": "Looking through files", "Glob": "Looking through files", "WebSearch": "Looking up facts",
         "Skill": "Reading the studio guide", "TodoWrite": "Planning its next steps"}
THINKING = "Thinking about the next move"

_CACHE: dict = {}


def phrase(name: str, inp: dict) -> str:
    """One tool use → a fixed phrase."""
    inp = inp if isinstance(inp, dict) else {}
    if name == "Bash":
        cmd = str(inp.get("command") or "")
        if "bin/studio" in cmd or re.search(r"\$S\b", cmd):
            for rx, say in STUDIO:
                if re.search(rx, cmd):
                    return say
            return "Running a studio tool"
        return "Working on the episode" if "episode/" in cmd else "Running a command"
    path = str(inp.get("file_path") or inp.get("path") or "")
    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        for rx, say in EDIT:
            if re.search(rx, path):
                return say
        return "Editing the film's files"
    if name == "Read":
        for rx, say in READ:
            if re.search(rx, path):
                return say
        return "Reading"
    return TOOLS.get(name, "Working")


def _ts(s) -> float:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def session_file(work: Path):
    files = list((work / ".home" / ".claude" / "projects").glob("*/*.jsonl"))
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def events(f: Path) -> list:
    """[(time, phrase)] in order: one per tool use, plus THINKING when Claude wrote or thought after the last tool."""
    st = f.stat()
    key = (str(f), st.st_size, st.st_mtime_ns)
    hit = _CACHE.get(str(f))
    if hit and hit[0] == key:
        return hit[1]
    with f.open("rb") as fh:
        fh.seek(max(0, st.st_size - TAIL))
        raw = fh.read().decode("utf-8", "replace").splitlines()
    out = []
    for line in raw[1:] if st.st_size > TAIL else raw:          # the first line may be cut
        try:
            r = json.loads(line)
        except ValueError:
            continue
        t = _ts(r.get("timestamp"))
        content = (r.get("message") or {}).get("content") if isinstance(r.get("message"), dict) else None
        if not t or r.get("type") not in ("assistant", "user") or not isinstance(content, list):
            continue
        if r["type"] == "assistant":
            uses = [x for x in content if isinstance(x, dict) and x.get("type") == "tool_use"]
            if uses:
                out += [(t, phrase(x.get("name", ""), x.get("input"))) for x in uses]
            elif any(isinstance(x, dict) and x.get("type") in ("text", "thinking") for x in content):
                out.append((t, THINKING))
        else:
            out.append((t, None))                 # a tool result: the tool ended, activity goes on
    _CACHE[str(f)] = (key, out)
    return out


def stage(j: dict):
    """The step the film is on: the workflow step the job runs while that step has not passed, else the workflow's first
    step not yet passed (specs/076): a step whose approval went stale behind it does not take its place. Else the job's
    own step."""
    try:
        from filmcheck import workflow
        from . import donesofar
        d = donesofar.film_dir(j)
        if d is not None and workflow.is_workflow(d):
            st = workflow.steps(d)
            own = {"Mix": "Sound"}.get(j.get("step"), j.get("step"))
            left = [x["label"] for x in st if not x["passed"]]
            return own if own in left else left[0] if left else "Finishing"
    except Exception:                             # noqa: BLE001 — a film folder being written: the job's step
        pass
    return j.get("step")


def drawing(job: str):
    """What Blender does for this job (specs/087 FR-009): one line in plain words, None when it draws nothing."""
    from blender import draws
    r = next((r for r in draws.every() if r["job"] == job and r["state"] not in draws.FINAL and not r.get("stop")), None)
    if not r:
        return None
    w, p = r.get("waiting"), r.get("progress")
    if w:
        return "Waiting for the graphics card: another film is being drawn"
    if not p:
        return "Drawing 3D scenes: about to start"
    left = p.get("left_s")
    return (f"Drawing 3D scenes: {p['done']} of {p['total']} done ({p['item']}), {p['frame']} of {p['frames']} pictures"
            + ("" if left is None else ", less than a minute left" if left < 60 else f", about {round(left / 60)} min left"))


def now(j: dict, work: Path, clock=time.time):
    """{stage, doing, since, last_at, quiet_s, recent} for a running job; None when there is nothing to say."""
    out = _now(j, work, clock)
    if out is not None:
        try:
            out["drawing"] = drawing(j["id"]) if j.get("id") else None
        except Exception:                # noqa: BLE001 — the page works without this line
            out["drawing"] = None
        if out["drawing"]:
            out["quiet_s"] = 0           # Claude is quiet because it waits for the pictures
    return out


def _now(j: dict, work: Path, clock):
    if j.get("status") != "running":
        return None
    f = session_file(work)
    ev = [e for e in (events(f) if f else []) if e[1]]
    last = max((e[0] for e in events(f)), default=0.0) if f else 0.0
    out = {"stage": stage(j), "doing": None, "since": None, "last_at": _iso(last) if last else None,
           "quiet_s": int(clock() - last) if last else None, "recent": []}
    if not ev:
        return out
    doing, since = ev[-1][1], ev[-1][0]
    i = len(ev) - 1
    while i > 0 and ev[i - 1][1] in (doing, THINKING):    # the same thing for a while (thoughts between its steps)
        i -= 1
        if ev[i][1] == doing:
            since = ev[i][0]
    recent, k = [], i - 1
    while k >= 0 and len(recent) < 3:
        if (not recent or recent[-1]["doing"] != ev[k][1]) and ev[k][1] not in (doing, THINKING):
            recent.append({"doing": ev[k][1], "at": _iso(ev[k][0])})
        k -= 1
    out.update(doing=doing, since=_iso(since), recent=recent)
    return out
