"""Run Remotion for a film: GPU check, browser, bundle key, render.mjs (specs/044 research R3, R4)."""
import collections
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import film as F
import plates
import stage

HERE = Path(__file__).resolve().parent
ROOT = F.ROOT
PROBE = ROOT / "tools" / "render" / "probe.mjs"
WRAPPER = ROOT / "tools" / "render" / "chrome-gpu.sh"
PART = 300                                                   # frames per part of a full render (10 s at 30 fps)


def deps_ok() -> None:
    if not shutil.which("node"):
        raise F.RmError("deps", "node is missing (Node 22). The studio does not install it")
    if not (HERE / "node_modules" / "@remotion" / "renderer").is_dir():
        raise F.RmError("deps", "Remotion is not installed. Run: sh bin/studio deps remotion")


def software_allowed() -> bool:
    if os.environ.get("STUDIO_ONLINE") == "1" or (os.environ.get("STUDIO_MODE") == "online" and os.environ.get("RUNNER") != "local"):
        return True
    try:
        return json.loads((ROOT / ".studio" / "config.json").read_text()).get("render") == "software"
    except (OSError, ValueError):
        return False


def probe() -> dict:
    if os.environ.get("STUDIO_RM_PROBE"):                     # tests: a fixed answer
        return json.loads(os.environ["STUDIO_RM_PROBE"])
    r = subprocess.run(["node", str(PROBE)], capture_output=True, text=True, env={**os.environ, "STUDIO_ROOT": str(ROOT)})
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return {"mode": "software", "reason": (r.stderr or "probe gave no answer").strip()[:160]}


def browser(doc: dict = None, log=None) -> dict:
    """{"browser": exe or "", "gl": … , "renderer": …}. GPU, or software only where allowed (FR-010).
    specs/082: for a film with "renderer": "fframes", the fast path's answer ({"path": "fframes", …}) after every part
    was checked; on a machine without the fast path (not Windows + WSL), Remotion's with a notice."""
    if doc is not None and F.renderer(doc) == "fframes":
        import ffpath
        if ffpath.available():
            return ffpath.browser(doc)
        (log or (lambda m: print(m, file=sys.stderr)))(ffpath.notice())
    if os.environ.get("STUDIO_RM_BROWSER") is not None:
        return {"browser": os.environ["STUDIO_RM_BROWSER"], "gl": os.environ.get("STUDIO_RM_GL") or None, "renderer": "env"}
    p = probe()
    if p.get("mode") == "gpu":
        if (os.environ.get("STUDIO_PLATFORM") or sys.platform) == "darwin":
            return {"browser": "", "gl": "angle", "renderer": p.get("renderer")}
        return {"browser": str(WRAPPER), "gl": None, "renderer": p.get("renderer")}
    if software_allowed():
        return {"browser": "", "gl": "swangle", "renderer": "software"}
    raise F.RmError("software", f"no GPU for the render: {p.get('reason') or 'software renderer'}."
                                f" {p.get('fix') or ''} (to render on the CPU anyway: sh bin/studio config render software)")


def comp_id(doc: dict) -> str:
    try:
        return json.loads((doc["dir"] / "episode" / "episode.json").read_text(encoding="utf-8"))["id"]
    except (OSError, ValueError, KeyError):
        raise F.RmError("bad", "episode/episode.json needs an id (the composition name, e.g. SnowedIn)")


def bundle_key(doc: dict, h: dict) -> str:
    """The bundle cache key. specs/065: for films with the 3D camera the root (which registers <Id>Cam and
    <Id>CamData) counts too, so a root change rebundles them; old films keep their key."""
    key = h["kit_hash"] + h["film_hash"]
    if F.uses_cam(doc) or F.has_design(doc) is True:  # specs/076: <Id>Design is registered by the root
        key += F._hash_files(sorted((HERE / "root").glob("*.ts*")))[:8]
    return key + F.stage_sheets(doc)[:8]


def run(doc: dict, jobs: list, br: dict = None, on_line=None, comp: str = None) -> list:
    """Render jobs (see render.mjs) through the film's stage; comp picks another composition (<Id>Board). Returns the
    done lines."""
    deps_ok()
    plates.check(doc, jobs, comp)                           # specs/085: before either path draws anything
    br = br or browser(doc)
    if br.get("path") == "fframes":
        return _run_ff(doc, jobs, br, on_line, comp)
    rm = stage.build(doc["dir"], doc["slug"])
    h = F.hashes(doc)
    req = {"rm": str(rm), "id": comp or comp_id(doc), "key": bundle_key(doc, h), "browser": br["browser"],
           "gl": br["gl"], "jobs": jobs}
    p = subprocess.Popen(["node", str(HERE / "render.mjs"), json.dumps(req)], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         text=True, cwd=rm)
    # Drain stderr on its own thread: the browser's console can print far more than a pipe holds (64 KB), and a full
    # stderr pipe blocks node while we wait on stdout (a hang after the last job). Keep only the tail for errors.
    tail_err = collections.deque(maxlen=200)
    drain = threading.Thread(target=lambda: [tail_err.append(x) for x in p.stderr], daemon=True)
    drain.start()
    done = []
    for line in p.stdout:
        try:
            o = json.loads(line)
        except ValueError:
            continue
        if "done" in o:
            done.append(o)
            if on_line:
                on_line(o)
    rc = p.wait()
    drain.join(timeout=10)
    if rc != 0:
        tail = [x.rstrip() for x in tail_err if x.strip() and not x.startswith("Node.js v")][-8:] or ["?"]
        raise F.RmError("check", "render failed:\n  " + "\n  ".join(x[:300] for x in tail))
    return done


def _run_ff(doc: dict, jobs: list, br: dict, on_line, comp) -> list:
    """specs/082, 084: the fast path draws every picture of the film (videos, stills, Board, Design, the camera board)
    and mixes its sound; only sound played by the film's own code stays on Remotion."""
    import ffpath
    key = bundle_key(doc, F.hashes(doc))
    of = lambda k: [j for j in jobs if j.get("kind") == k]  # noqa: E731
    ffpath.hold(doc)                                        # browser(doc) took it; a second run with the same answer takes it again
    try:
        done = ffpath.videos(doc, of("video"), key, comp, on_line)
        done += ffpath.stills(doc, of("still"), key, comp, on_line)
        rest = []
        for j in jobs:
            if j.get("kind") in ("video", "still"):
                continue
            o = (ffpath.camdata(doc, j["out"], key) if j.get("kind") == "camdata"
                 else ffpath.sound(doc, j["out"]) if j.get("kind") == "audio" and comp is None else None)
            if o is None:
                rest.append(j)
            else:
                done.append(o)
                if on_line:
                    on_line(o)
    finally:
        ffpath.release()
    if rest:
        done += run(doc, rest, browser(), on_line, comp)
    return done


def typecheck(doc: dict) -> None:
    deps_ok()
    rm = stage.build(doc["dir"], doc["slug"])
    r = subprocess.run(["node", str(HERE / "node_modules" / "typescript" / "bin" / "tsc"), "--noEmit", "--project", str(rm / "tsconfig.json")],
                       capture_output=True, text=True, cwd=rm)
    if r.returncode:
        lines = [l for l in (r.stdout + r.stderr).splitlines() if "error" in l]
        raise F.RmError("check", "type errors:\n  " + "\n  ".join(lines[:12]))
