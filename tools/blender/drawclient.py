"""The job's side of specs/087: ask the app's core for Blender pictures and wait for them (blender/draws.py)."""
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from blender.config import BlenderError

POLL_S = 1.0


def active() -> bool:
    return bool(os.environ.get("STUDIO_JOB"))


def _call(method: str, path: str, body=None) -> dict:
    base = (os.environ.get("STUDIO_PROXY") or "").rstrip("/")
    if not base:
        raise BlenderError("not_here", "Blender pictures are drawn by the app; this job has no line to it")
    token = os.environ.get("STUDIO_JOB_TOKEN") or os.environ.get("CLAUDE_CODE_OAUTH_TOKEN") or ""
    req = urllib.request.Request(base + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"authorization": f"Bearer {token}", "content-type": "application/json"})
    last = None
    for wait in (1, 3, 6, 0):                              # the studio may be busy for a moment
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try:
                err = json.loads(e.read()).get("error") or {}
            except (ValueError, AttributeError):
                err = {}
            fix = f" → {err['fix']}" if err.get("fix") else ""
            raise BlenderError(err.get("code") or err.get("type") or "bridge_lost", (err.get("message") or f"the studio answered {e.code}") + fix) from None
        except (urllib.error.URLError, OSError) as e:
            last = e
            if method != "GET" or not wait:
                break
            time.sleep(wait)
    raise BlenderError("bridge_lost", f"the studio does not answer: {last}")


def status() -> dict:
    """{"ready", "version", "gpu", …} of the owner's machine; BlenderError with what is missing when it cannot draw."""
    st = _call("GET", "/internal/draw/status")
    if not st["ready"]:
        raise BlenderError(st.get("code") or "not_here", (st.get("message") or "3D scenes cannot be drawn here") + (f" → {st['fix']}" if st.get("fix") else ""))
    return st


def version() -> str:
    return status()["version"]


def draw(doc: dict, kind: str, items: list, size: list, quality: str, say=print, of: list = None, fine: int = None) -> tuple:
    """Ask, wait, and return (request id, the folder with out/…). Raises BlenderError with the reason and what to do.
    of: this request within the whole run, [scenes done, scenes, pictures done, pictures], for the job's page."""
    rid = _call("POST", "/internal/draw", {"kind": kind, "film": doc["dir"].name, "size": list(size), "quality": quality, "items": items, "of": of,
                                            **({"samples": fine} if fine else {})})["id"]
    told, since = None, 0.0
    try:
        while True:
            r = _call("GET", f"/internal/draw/{rid}")
            if r["state"] == "done":
                return rid, Path(r["run"])
            if r["state"] in ("failed", "stopped"):
                e = r.get("error") or {}
                raise BlenderError(e.get("code") or "stopped", (f"{e['item']}: " if e.get("item") else "") + (e.get("message") or "the drawing stopped")
                                   + (f" → {e['fix']}" if e.get("fix") else ""))
            w, p = r.get("waiting"), r.get("progress")
            now = ("w", w.get("film")) if w else ("p", p["item"]) if p else None
            if now and now != told and time.time() - since > (0 if w else 10):
                told, since = now, time.time()
                say(f"  waiting for the GPU: {w.get('film')} is being drawn" if w else
                    f"  Blender {p['item']}: {p['frame']}/{p['frames']}" + (f", about {p['left_s']} s left" if p.get("left_s") is not None else ""))
            time.sleep(POLL_S)
    except BaseException as e:
        if not isinstance(e, BlenderError):                # this command was stopped: Blender stops too
            try:
                _call("DELETE", f"/internal/draw/{rid}")
            except BlenderError:
                pass
        raise


def times(run: Path) -> dict:
    """What the drawing took, as the core wrote it (stageshots.draw_set); {} when it did not."""
    try:
        x = json.loads((run / "times.json").read_text(encoding="utf-8"))
        return {k: float(x[k]) for k in ("cards_s", "blender_s", "load_s", "wait_s") if k in x}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def taken(rid: str) -> None:
    """The pictures are in the film: the core may drop its copy."""
    try:
        _call("DELETE", f"/internal/draw/{rid}")
    except BlenderError:
        pass
