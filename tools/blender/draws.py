"""Blender pictures for the jobs of the app (specs/087): a job asks by scene name, the app's core draws.

A job runs in a sandbox that cannot start Windows programs (research R1). It puts a request in through the proxy
(/internal/draw, blender/drawclient.py); the worker (Drawer) starts one child per request (drawrun.py), which takes its turn
on the GPU, draws into the owner's work folder and says how far it is. The job reads the pictures from there.

$STUDIO_DATA/blender/draws/<id>.json: the request (specs/087 data-model); <id>.seen: touched when the job asks about it."""
import contextlib
import fcntl
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "fframes"))
from blender import config  # noqa: E402
from blender.config import BlenderError  # noqa: E402

FINAL = ("done", "failed", "stopped")
KEEP_S = 2 * 86400
MAX_S = 12 * 3600                      # one request; asked again, it goes on from the pictures already drawn
MAX_SAMPLES = 2048
VIEW_FIELDS = {"loc", "look", "lens", "samples", "over", "shots", "alpha", "focus", "fstop", "move"}
MAX_CAMS = 6                           # of one look at a set (specs/089, remotion/setprobe.py)
MAX_FRAMES = 30000                     # of one request
PER_JOB, AT_ONCE, KEEP_JOB = 2, 3, 40  # requests of a job under way; children of the worker; finished requests kept for a job
SILENT_S = 30                          # a job that stopped asking is gone, also when nobody told the worker
FILM = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
SCENE = re.compile(r"S[0-9]{1,3}[a-z]?")
WORD = re.compile(r"[A-Za-z0-9_]{1,40}")
VIEW = re.compile(r"[A-Za-z0-9_-]{1,40}(?:\.[A-Za-z0-9_-]{1,40})?/[A-Za-z0-9_-]{1,40}")
KEY = re.compile(r"[0-9a-f]{8,64}")
FIX = {"no_blender": "install Blender from blender.org, then choose blender.exe in Settings",
       "bad_work": "choose a work folder on a Windows drive in Settings",
       "no_gpu": "close programs that use the graphics card, or update its driver, then run this again",
       "gpu_software": "close programs that use the graphics card, or update its driver, then run this again",
       "not_here": "make this film on the owner's Windows computer with an NVIDIA graphics card",
       "memory": "close programs you do not need, then run this again: it goes on from the pictures already drawn",
       "no_space": "free some space on that drive, then run this again",
       "unsafe_set": "change those lines of the set to the kit `k`, sums and plain lists",
       "script": "fix that line of the set, then run this again",
       "check": "read the reason, change that scene or free the machine, then run this again: it goes on from the pictures already drawn",
       "timeout": "run this again: it goes on from the pictures already drawn; if it stops at the same scene, make that scene simpler",
       "stopped": "run this again: it goes on from the pictures already drawn"}


class DrawError(Exception):
    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code, self.message, self.status = code, message, status


def data_dir() -> Path:
    from studio import db
    return Path(db.data_dir())


def folder() -> Path:
    d = data_dir() / "blender" / "draws"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------------------------------------------------------------- the requests
@contextlib.contextmanager
def _lock():
    with open(folder() / ".lock", "a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def _path(rid: str) -> Path:
    if not re.fullmatch(r"draw-[0-9]{8}-[0-9]{6}-[0-9a-f]{16}", rid or ""):
        raise DrawError("not_found", "no such drawing request", 404)
    return folder() / f"{rid}.json"


def get(rid: str) -> dict:
    try:
        return json.loads(_path(rid).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise DrawError("not_found", "no such drawing request", 404) from None


def _write(r: dict) -> None:
    p = _path(r["id"])
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def update(rid: str, **k) -> dict:
    """Change a request; a finished one stays as it is."""
    with _lock():
        r = get(rid)
        if r["state"] not in FINAL:
            r.update(k)
            if r["state"] in FINAL:
                r["ended"] = time.time()
                r["items"] = [{q: x[q] for q in ("id", "key")} for x in r["items"]]      # all that drop() needs
            _write(r)
        return r


def fail(rid: str, code: str, message: str, item: str = None) -> dict:
    return update(rid, state="stopped" if code == "stopped" else "failed", waiting=None,
                  error={"code": code, "message": str(message)[:1500], "item": item, "fix": FIX.get(code)})


def every() -> list:
    out = []
    for p in sorted(folder().glob("draw-*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
    return out


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 1e6


def _plain(x, deep: int = 0) -> bool:
    """Numbers, short words and lists of them: what a view of a set is made of."""
    if x is None or isinstance(x, bool) or _num(x) or isinstance(x, str) and len(x) <= 80:
        return True
    if deep > 4:
        return False
    if isinstance(x, list):
        return len(x) <= 400 and all(_plain(v, deep + 1) for v in x)
    return isinstance(x, dict) and len(x) <= 60 and all(isinstance(k, str) and _plain(v, deep + 1) for k, v in x.items())


def _item(kind: str, x) -> dict:
    """One scene or view as asked for, only the fields we know; DrawError on anything else."""
    def bad(what):
        raise DrawError("invalid", f"items: {what}")
    if not isinstance(x, dict):
        bad("each one is an object")
    place, variant, key = x.get("place"), x.get("variant") or None, x.get("key")
    if not isinstance(place, str) or not WORD.fullmatch(place) or not (variant is None or isinstance(variant, str) and WORD.fullmatch(variant)):
        bad("a place is a plain word")
    if not isinstance(key, str) or not KEY.fullmatch(key):
        bad("a key is a hash")
    if not isinstance(x.get("id"), str) or not (SCENE if kind == "stage" else VIEW).fullmatch(x["id"]):
        bad("ids like S13" if kind == "stage" else "ids like street/wide")
    out = {"id": x["id"], "place": place, "variant": variant, "key": key}
    if kind == "plates":
        d = x.get("data")
        point = lambda p: isinstance(p, list) and len(p) == 3 and all(map(_num, p))  # noqa: E731
        if not isinstance(d, dict) or set(d) - VIEW_FIELDS or not point(d.get("loc")) or not point(d.get("look")) \
                or not _num(d.get("lens")) or not 0 < d["lens"] <= 2000 or not _num(d.get("over")) or not 1 <= d["over"] <= 2 \
                or type(d.get("samples")) is not int or not 1 <= d["samples"] <= MAX_SAMPLES:
            bad("a view is loc, look, lens, over 1 to 2 and samples up to " + str(MAX_SAMPLES))
    if kind == "probe":
        cams, point = (x.get("data") or {}).get("cams") if isinstance(x.get("data"), dict) else None, lambda p: isinstance(p, list) and len(p) == 3 and all(map(_num, p))  # noqa: E731
        ok = lambda c: isinstance(c, dict) and set(c) == {"pos", "look", "lens", "t", "props"} and point(c["pos"]) and point(c["look"]) and _num(c["lens"]) \
            and 0 < c["lens"] <= 2000 and _num(c["t"]) and isinstance(c["props"], list) and len(c["props"]) <= 200 \
            and all(isinstance(p, list) and len(p) == 6 and isinstance(p[0], str) and len(p[0]) <= 80 and all(map(_num, p[1:])) for p in c["props"])  # noqa: E731
        if set(x["data"] if isinstance(x.get("data"), dict) else {}) != {"cams"} or not isinstance(cams, list) or not 1 <= len(cams) <= MAX_CAMS or not all(map(ok, cams)) \
                or x.get("frames") != len(cams):
            bad(f"a look at a set has 1 to {MAX_CAMS} cameras of pos, look, lens, t and props")
    if kind == "stage":
        fr = x.get("frames")
        if not isinstance(fr, list) or not 1 <= len(fr) <= 3600 or not all(isinstance(t, int) and not isinstance(t, bool) and 0 <= t < 20000 for t in fr):
            bad("frames is a list of frame numbers")
        out["frames"] = sorted(set(fr))
    else:
        if not isinstance(x.get("frames"), int) or not 1 <= x["frames"] <= 3600 or not isinstance(x.get("data"), dict) or not _plain(x["data"]):
            bad("a view has its number of frames and its numbers")
        out.update(frames=x["frames"], data=x["data"])
    return out


def create(job: dict, body: dict) -> dict:
    """A request of a running job. The body names scenes; it never carries a path, a command or code (FR-017)."""
    kind, film, size, quality = body.get("kind"), body.get("film"), body.get("size"), body.get("quality") or "full"
    if kind not in ("stage", "plates", "probe") or quality not in ("draft", "full"):
        raise DrawError("invalid", "kind is stage, plates or probe, quality is draft or full")
    if not isinstance(film, str) or not FILM.fullmatch(film):
        raise DrawError("invalid", "bad film name")
    if not (isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and 16 <= v <= 4096 for v in size)):
        raise DrawError("invalid", "size is [width, height]")
    fine = body.get("samples")
    if fine is not None and (type(fine) is not int or fine not in (16, 32)):
        raise DrawError("invalid", "samples is 16 or 32")
    items = body.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 300:
        raise DrawError("invalid", "1 to 300 items")
    items = [_item(kind, x) for x in items]
    if sum(len(x["frames"]) if kind == "stage" else x["frames"] for x in items) > MAX_FRAMES:
        raise DrawError("invalid", f"at most {MAX_FRAMES} pictures at a time")
    if len({x["id"] for x in items}) != len(items):
        raise DrawError("invalid", "an item twice")
    of = body.get("of") or [0, len(items), 0, sum(len(x["frames"]) if kind == "stage" else x["frames"] for x in items)]
    if not (isinstance(of, list) and len(of) == 4 and all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v < 10**6 for v in of)):
        raise DrawError("invalid", "of is [scenes done, scenes, pictures done, pictures]")
    film_dir(job["id"], film)
    with _lock():
        mine = [r for r in every() if r["job"] == job["id"]]
        live = [r for r in mine if r["state"] not in FINAL]
        if any(r["film"] == film and r["kind"] == kind for r in live):
            raise DrawError("busy", "this film is being drawn already; wait for it", 409)
        if len(live) >= PER_JOB:
            raise DrawError("busy", "this job has pictures being drawn already; wait for them", 409)
        for r in sorted((r for r in mine if r["state"] in FINAL), key=lambda r: r.get("ended", 0))[:-KEEP_JOB]:
            _erase(r["id"])
        rid = time.strftime("draw-%Y%m%d-%H%M%S-") + secrets.token_hex(8)
        r = {"id": rid, "job": job["id"], "owner": job.get("owner"), "film": film, "kind": kind, "quality": quality, "size": size,
             "samples": fine, "items": items, "of": of, "state": "queued", "progress": None, "waiting": None, "error": None, "created": time.time()}
        _write(r)
        seen(rid)
    return r


def _erase(rid: str) -> None:
    for end in (".json", ".seen", ".log"):
        _path(rid).with_suffix(end).unlink(missing_ok=True)


def seen(rid: str) -> None:
    _path(rid).with_suffix(".seen").touch()


def public(r: dict) -> dict:
    out = {k: r.get(k) for k in ("id", "film", "kind", "quality", "state", "progress", "waiting", "error")}
    if r["state"] == "done":
        out["run"] = r.get("run")                          # the job reads the pictures there (it cannot write there)
    return out


def drop(r: dict) -> dict:
    """The job does not need this request any more: a running one is stopped by the worker, a drawn one leaves the disk."""
    if r["state"] not in FINAL:
        return update(r["id"], stop=True)
    if r["state"] == "done" and r.get("run"):
        with contextlib.suppress(BlenderError):
            run = run_dir(config.settings(), r)
            for x in r["items"]:
                for sub in ("out", "scenes"):
                    shutil.rmtree(run / sub / (x["id"] if r["kind"] == "stage" else x["key"]), ignore_errors=True)
    return r


def film_dir(job: str, film: str) -> Path:
    """The film's folder of a job; DrawError when it is not a plain folder of that job."""
    base = data_dir().resolve() / "jobs" / job
    d = base / "films" / film
    if not d.is_dir() or d.resolve() != d:
        raise DrawError("not_found", f"no film {film} in this job", 404)
    return d


def run_dir(s: dict, r: dict) -> Path:
    """Where this film of this job is drawn: kept between requests, so a stopped one goes on."""
    return Path(config.local_path(s["work"])) / "app" / r["job"] / r["film"] / r["kind"]


# ---------------------------------------------------------------- can this machine draw
_READY = {"at": 0.0, "value": None}


def ready(fresh: bool = False) -> dict:
    """{"ready", "code", "message", "fix", "version", "gpu"}; asked at most once a minute. Never raises."""
    if not fresh and _READY["value"] and time.time() - _READY["at"] < 60:
        return _READY["value"]
    out = {"ready": False, "code": None, "message": None, "fix": None, "version": None, "gpu": None}
    try:
        import ff
        from blender import views
        if os.environ.get("STUDIO_MODE") == "online" and os.environ.get("RUNNER", "docker") != "local":
            raise BlenderError("not_here", "this studio is a team server: 3D scenes are drawn only on the owner's own Windows computer")
        s = config.settings()
        if s["kind"] != "fake" and not ff.available():
            raise BlenderError("not_here", "3D scenes need Windows with an NVIDIA graphics card")
        config.check(s)
        out["version"] = views.blender_version(s)
        d = {"renderer": "fframes", "gpu": "Fake GPU"} if s["kind"] == "fake" else ff.default()
        if d["renderer"] != "fframes":
            raise BlenderError("no_gpu", f"the graphics card cannot be used: {d['reason']}")
        out.update(ready=True, gpu=d["gpu"])
    except BlenderError as e:
        out.update(code=e.code, message=e.message, fix=FIX.get(e.code))
    except Exception as e:                                 # noqa: BLE001 — a page asks this
        out.update(code="not_here", message=f"Blender could not be checked ({type(e).__name__})")
    _READY.update(at=time.time(), value=out)
    return out


SAY = {"no_blender": "Blender was not found on this computer", "bad_work": "Blender has no work folder on a Windows drive",
       "no_gpu": "the graphics card cannot be used right now",
       "not_here": "3D scenes need the owner's own Windows computer with an NVIDIA graphics card"}


def told() -> dict:
    """ready() for a job: the reason without the owner's folders."""
    v = ready()
    return v if v["ready"] else {**v, "message": SAY.get(v["code"], "Blender could not be checked")}


def peek() -> dict:
    """What a page may show at once (specs/087 FR-012): the last answer of ready(), asked again beside it. No paths."""
    v = _READY["value"]
    if not v or time.time() - _READY["at"] >= 60:
        threading.Thread(target=ready, kwargs={"fresh": True}, daemon=True).start()
    if not v:
        return {"ready": False, "version": None, "gpu": None, "message": "checking Blender… (reload in a few seconds)"}
    return {"ready": v["ready"], "version": v["version"], "gpu": v["gpu"],
            "message": None if v["ready"] else SAY.get(v["code"], "Blender could not be checked")}


def choose(exe: str = None, work: str = None) -> None:
    """The owner's Blender and work folder, tried before they are kept. An empty text goes back to what is found."""
    s, keep = {}, {}
    if exe is not None:
        exe = exe.strip().strip('"')
        if exe:
            loc = Path(config.local_path(exe))
            if loc.name.lower() != "blender.exe" or not loc.is_file():
                raise BlenderError("no_blender", f"{exe} is not blender.exe of an installed Blender")
            r = subprocess.run([str(loc), "--version"], capture_output=True, text=True, errors="replace", timeout=60)
            if not re.search(r"^Blender \d+\.\d+", r.stdout, re.M):
                raise BlenderError("no_blender", f"{exe} did not tell its version")
        keep["blender"] = exe
    if work is not None:
        work = work.strip().strip('"')
        if work:
            loc = Path(config.local_path(work))
            if not loc.is_absolute() or ".." in loc.parts:
                raise BlenderError("bad_work", "write the whole path of the folder, like E:\\blender-work")
            try:
                loc.mkdir(parents=True, exist_ok=True)
                probe = loc / ".try"
                probe.write_text("x")
                probe.unlink()
            except OSError as e:
                raise BlenderError("bad_work", f"{work} cannot be written: {e.strerror}") from None
            config.win_path(loc)                           # Windows must see it
        keep["work"] = work
    config.save(keep)
    _READY.update(at=0, value=None)


# ---------------------------------------------------------------- the worker's side
class Drawer:
    """Starts and stops the children that draw. alive(job id) says whether that job still runs."""

    def __init__(self, alive, cmd=None):
        self.alive, self.cmd, self.kids = alive, cmd or [sys.executable, str(HERE / "drawrun.py")], {}

    def recover(self) -> None:
        """After a restart: what was being drawn is stopped (its child died with the worker), its Blenders are ended."""
        left = [r for r in every() if r["state"] not in FINAL]
        for r in left:
            fail(r["id"], "stopped", "the studio was restarted while this was drawn")
        if left:
            sweep(sorted({r["job"] for r in left}))

    def tick(self) -> None:
        for r in every():
            rid = r["id"]
            if r["state"] in FINAL:
                if time.time() - r.get("ended", 0) > KEEP_S:
                    _erase(rid)
                continue
            why = None
            if r.get("stop"):
                why = "it was stopped"
            elif not self.alive(r["job"]):
                why = "the job that asked for it ended"
            elif time.time() - r["created"] > MAX_S:
                why = f"it took more than {MAX_S // 3600} hours; run again to go on from the pictures already drawn"
            else:
                try:
                    if time.time() - _path(rid).with_suffix(".seen").stat().st_mtime > SILENT_S:
                        why = "the job that asked for it went silent"
                except OSError:
                    why = "the job that asked for it went silent"
            if why:
                self.kill(rid)
                fail(rid, "stopped", why)
            elif rid not in self.kids and len(self.kids) < AT_ONCE:
                env = {**os.environ, "STUDIO_GPU_WHO": "app"}
                log = open(_path(rid).with_suffix(".log"), "ab")
                self.kids[rid] = subprocess.Popen([*self.cmd, rid, str(os.getpid())], env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                log.close()
        for rid, p in list(self.kids.items()):
            if p.poll() is not None:
                del self.kids[rid]
                fail(rid, "stopped", "the drawing program ended unexpectedly")      # nothing when it finished: a final state stays

    def kill(self, rid: str) -> None:
        p = self.kids.pop(rid, None)
        if not p or p.poll() is not None:
            return
        for sig, wait in ((signal.SIGTERM, 4), (signal.SIGKILL, 2)):
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, sig)
            try:
                p.wait(wait)
                break
            except subprocess.TimeoutExpired:
                continue
        with contextlib.suppress(ProcessLookupError):         # a Blender that outlived the child
            os.killpg(p.pid, signal.SIGKILL)

    def close(self) -> None:
        for rid in list(self.kids):
            self.kill(rid)
            fail(rid, "stopped", "the studio was closed")


def sweep(jobs: list) -> None:
    """End the Blenders on Windows that draw for these jobs, and no other: their command line names the job's folder."""
    ps = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
    if not ps.exists() or os.environ.get("STUDIO_BLENDER_FAKE") == "1":
        return
    names = "|".join(r"[\\/]app[\\/]" + re.escape(j) + r"[\\/]" for j in jobs if re.fullmatch(r"[A-Za-z0-9_-]{8,60}", j))
    if not names:
        return
    cmd = (f"Get-CimInstance Win32_Process -Filter \"name='blender.exe'\" | Where-Object {{ $_.CommandLine -match '{names}' }} | "
           "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        subprocess.run([str(ps), "-NoProfile", "-Command", cmd], capture_output=True, timeout=60, cwd="/mnt/c")


def tidy(over) -> None:
    """forget() every job whose pictures are still in the work folder and that over(job id) calls finished."""
    top = _app_dir()
    for d in top.glob("*") if top else ():
        try:
            mine = (d / "studio.txt").read_text(encoding="utf-8") == str(data_dir())
        except OSError:
            mine = False                                       # another studio of this computer draws in the same place
        if mine and not d.is_symlink() and over(d.name):
            shutil.rmtree(d, ignore_errors=True)


def forget(job: str) -> None:
    """The pictures of a job that is gone (its folder is purged): the owner's disk gets the space back."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", job or ""):
        return
    top = _app_dir()
    if top:
        shutil.rmtree(top / job, ignore_errors=True)


def _app_dir():
    """The folder of all jobs' pictures in the owner's work folder; None when this computer has none."""
    s = config.settings()
    work = s.get("work") or (config.default_work() if s["kind"] == "windows" and s["argv"] else "")
    return Path(config.local_path(work)) / "app" if work else None


def mark(s: dict, r: dict) -> None:
    """Whose pictures these are: two studios of one computer may share the work folder."""
    p = run_dir(s, r).parents[1] / "studio.txt"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(str(data_dir()), encoding="utf-8")
