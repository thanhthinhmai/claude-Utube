"""The Blender backgrounds of a Remotion film (specs/085 US2, contracts/plates.md): films/<film>/blender/sets/<set>.py →
pictures in public/plates/ and episode/plates.ts. Only the camera views whose inputs changed are drawn, on the GPU.

A set script has views(v), numbers only and run here without Blender, and build(k, variant), run in Blender once for all
its views (sets/entry.py, kit sets/diorama.py). A view's key hashes everything its pictures depend on: the script without
views(), the view's own numbers, its length, the kit, the size, Blender's version."""
import ast
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "remotion"))
sys.path.insert(0, str(HERE.parent / "fframes"))

import film as F  # noqa: E402
import plates  # noqa: E402
from blender import config, drawclient, local, safeset  # noqa: E402
from blender.config import BlenderError  # noqa: E402

KIT = HERE / "sets"
OVER, SAMPLES = 1.15, 128
SET_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
VIEW_NAME = re.compile(r"^[a-z][a-z0-9_-]*$")
EASES = ("inout", "linear")
KIT_FILES = ("diorama.py", "entry.py")                    # what a view is drawn with; stage.py belongs to stage scenes (specs/086)


def _stageshots():
    import stageshots as x
    return x


def bad(msg: str) -> F.RmError:
    return F.RmError("bad", msg)


class Views:
    """`v` of views(v): v.view(name, loc=, look=, lens=, …); v.variant is the variant being asked."""

    def __init__(self, set_id: str, variant):
        self.set_id, self.variant, self.rows = set_id, variant, {}

    def view(self, name, *, loc, look, lens, move=None, focus=None, fstop=2.0, samples=SAMPLES, over=OVER, shots=(), alpha=False):
        vid = f"{self.set_id}/{name}"
        if not VIEW_NAME.match(str(name)):
            raise ValueError(f"bad view name {name!r}: small letters, digits, - and _")
        if name in self.rows:
            raise ValueError(f"view {vid} is written twice")

        def point(p, what):
            p = [float(x) for x in p]
            if len(p) != 3 or not all(map(math.isfinite, p)):
                raise ValueError(f"{vid}: {what} needs three numbers (metres)")
            return p
        row = {"loc": point(loc, "loc"), "look": point(look, "look"), "lens": float(lens), "samples": int(samples),
               "over": math.ceil(round(float(over) * 120, 6)) / 120,        # whole pixels at 16:9 and 9:16
               "shots": [shots] if isinstance(shots, str) else list(shots), "alpha": bool(alpha)}
        if row["lens"] <= 0 or row["samples"] < 1 or not 1 <= row["over"] <= 2:
            raise ValueError(f"{vid}: lens and samples must be above 0, over between 1 and 2")
        if row["loc"] == row["look"]:
            raise ValueError(f"{vid}: loc and look are the same point")
        if focus is not None:
            row["focus"], row["fstop"] = float(focus), float(fstop)
        if move is not None:
            extra = set(move) - {"loc", "look", "ease"}
            if extra or not (move.get("loc") or move.get("look")) or move.get("ease", "inout") not in EASES:
                raise ValueError(f"{vid}: move has loc and/or look, and ease 'inout' or 'linear'")
            row["move"] = {"ease": move.get("ease", "inout"), **{q: point(move[q], f"move {q}") for q in ("loc", "look") if move.get(q)}}
            if not row["shots"]:
                raise ValueError(f"{vid} moves: say which shots show it, shots=['S3'], so it is as long as they are")
        self.rows[name] = row


def sets_dir(d: Path) -> Path:
    return d / "blender" / "sets"


def decl(vid: str) -> str:
    """The name of a view in plates.ts."""
    return re.sub(r"[/.-]", "_", vid)


def _script(p: Path) -> tuple:
    """(source without views(), names views() reads from outside, the module's functions run here)."""
    src = p.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise F.RmError("check", f"blender/sets/{p.name} line {e.lineno}: {e.msg}") from None
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    for need in ("views", "build"):
        if need not in fns:
            raise bad(f"blender/sets/{p.name} has no {need}(…)")
    if any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree)):
        raise bad(f"blender/sets/{p.name}: no import in a set script; use k.math and k.rng(seed)")
    fn, lines = fns["views"], src.splitlines(keepends=True)
    rest = "".join(lines[:fn.lineno - 1] + lines[fn.end_lineno:])
    top = {t.id for n in tree.body if isinstance(n, (ast.Assign, ast.AnnAssign))
           for t in ast.walk(n) if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)} | set(fns)
    outside = sorted({n.id for n in ast.walk(fn) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)} & top)
    return rest, outside, src


def clock(doc: dict, shot: str) -> tuple:
    """(first, last) tick of a shot's clock over all its segments, rounded as kit/plate.tsx rounds; backwards too."""
    ticks = []
    for s in doc["timeline"]["segments"]:
        if s["shot"] == shot:
            n = s["b"] - s["a"]
            for i in (0, n - 1):                           # the clock is a straight line: its ends are its limits
                t = s["t0"] + i if s["t1"] - s["t0"] == n else s["t0"] + (s["t1"] - s["t0"]) * i / n
                ticks.append(math.floor(t + 0.5))
    if not ticks:
        raise bad(f"no shot {shot} in episode/timeline.json")
    return min(ticks), max(ticks)


def read(doc: dict, say=print) -> list:
    """Every view of the film's sets: [{"id", "set", "variant", "name", "decl", "data", "first", "frames", "key"}]."""
    d, out = doc["dir"], []
    kit = F._hash_files(KIT / n for n in KIT_FILES)
    size = frame_size(doc)
    for p in sorted(sets_dir(d).glob("*.py")):
        if not SET_NAME.match(p.stem):
            raise bad(f"blender/sets/{p.name}: name a set with small letters, digits, - and _")
        if p.stem == "stage":
            raise bad("blender/sets/stage.py: call the set something else, stage/ holds the stage scenes (specs/086)")
        if _stageshots().is_stage_set(p.read_text(encoding="utf-8")):
            continue                                       # a place only stage scenes use
        rest, outside, src = _script(p)
        if outside:
            say(f"⚠ {p.name}: views() reads {', '.join(outside)} from outside: a change there redraws every view of the set; "
                "write camera numbers inside views()")
        env = {"__name__": "set", "__file__": str(p)}
        safeset.guard(src, p.stem, d.name)
        try:
            exec(compile(src, str(p), "exec"), env)
            variants = env.get("VARIANTS") or (None,)
            for var in variants:
                sid = p.stem + (f".{var}" if var else "")
                if var and not VIEW_NAME.match(str(var)):
                    raise ValueError(f"bad variant name {var!r}")
                v = Views(sid, var)
                env["views"](v)
                for name, row in v.rows.items():
                    ends = [clock(doc, s) for s in row["shots"]] if row.get("move") else []
                    first = min((a for a, _ in ends), default=0)
                    n = max((b for _, b in ends), default=0) - first + 1
                    data = {k: x for k, x in row.items() if k != "shots"}
                    key = hashlib.sha256(json.dumps([rest, data, first, n, var, kit, size], sort_keys=True).encode()).hexdigest()[:16]
                    out.append({"id": f"{sid}/{name}", "set": p.stem, "variant": var, "name": name, "decl": decl(f"{sid}/{name}"),
                                "data": data, "first": first, "frames": n, "key": key})
        except F.RmError:
            raise
        except Exception as e:  # noqa: BLE001 — any error of views() is the script's
            raise F.RmError("check", f"blender/sets/{p.name}: {type(e).__name__}: {e}") from None
    by = {}
    for r in out:
        if r["decl"] in by:
            raise bad(f"{by[r['decl']]} and {r['id']} both become {r['decl']} in plates.ts: rename one")
        by[r["decl"]] = r["id"]
    return out


def frame_size(doc: dict) -> list:
    """The film's frame: 1920x1080, or the width and height its index.tsx gives (a 9:16 short)."""
    p = doc["dir"] / "episode" / "index.tsx"
    src = F._COMMENTS.sub("", p.read_text(encoding="utf-8")) if p.is_file() else ""
    got = [re.search(rf"\b{k}:\s*(\d{{3,4}})\b", src) for k in ("width", "height")]
    return [int(m.group(1)) for m in got] if all(got) else [1920, 1080]


def index_path(doc: dict) -> Path:
    return doc["dir"] / "public" / "plates" / "index.json"


def index(doc: dict) -> dict:
    try:
        x = json.loads(index_path(doc).read_text(encoding="utf-8"))
        return x if isinstance(x.get("views"), dict) else {"views": {}, "prev": []}
    except (OSError, ValueError, AttributeError):
        return {"views": {}, "prev": []}


def _write_json(p: Path, x) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(x, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(tmp, p)


def state(doc: dict, row: dict, have: dict, idx: dict, version: str) -> str:
    """"ok", or why the view must be drawn. version "" = Blender not found: not compared."""
    v, was = have.get(row["decl"]), idx["views"].get(row["id"])
    if not v or not was:
        return "new"
    if was.get("key") != row["key"]:
        a, b = v["from"], v["from"] + len(v["src"]) - 1
        lo, hi = row["first"], row["first"] + row["frames"] - 1
        short = max(0, a - lo) + max(0, hi - b) if row["data"].get("move") and len(v["src"]) > 1 else 0
        return f"old, {short} pictures short of its shots" if short else "old"
    if version and was.get("blender") != version:
        return f"old (Blender {was.get('blender')} → {version})"
    why = plates.bad_view(doc, v)
    return f"broken: {why}" if why else "ok"


def blender_version(s: dict) -> str:
    """Version of the Blender in use, kept in the work folder while the program is the same file."""
    if s["kind"] == "fake":
        return "5.2.5 (fake)"
    exe = Path(s["argv"][0])
    st = exe.stat()
    memo, tag = Path(config.local_path(s["work"])) / "version.json", [str(exe), st.st_size, int(st.st_mtime)]
    try:
        x = json.loads(memo.read_text())
        if x["exe"] == tag:
            return x["version"]
    except (OSError, ValueError, KeyError, TypeError):
        pass
    r = subprocess.run([*s["argv"], "--version"], capture_output=True, text=True, errors="replace")
    m = re.search(r"Blender (\d+\.\d+(?:\.\d+)?)", r.stdout)
    if not m:
        raise BlenderError("no_blender", f"{exe} did not tell its version")
    memo.parent.mkdir(parents=True, exist_ok=True)
    memo.write_text(json.dumps({"exe": tag, "version": m.group(1)}))
    return m.group(1)


def pick(rows: list, wanted: list) -> list:
    """The views named by "street", "bedroom.lead" or "street/wide"; all of them without names."""
    if not wanted:
        return rows
    out = []
    for w in wanted:
        hit = [r for r in rows if w in (r["id"], r["set"], r["id"].split("/")[0])]
        if not hit:
            raise bad(f"no set or view {w!r}; there are: {', '.join(r['id'] for r in rows) or 'none (blender/sets/ is empty)'}")
        out += [r for r in hit if r not in out]
    return out


# ---------------------------------------------------------------- drawing
def _alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError, TypeError):
        return False


def launch(s: dict, run: Path, entry: str, shots: list, progress=None, procs=None) -> None:
    """Run <run>/sets/<entry> on <run>/request.json in Blender without a window, until its log says DONE."""
    here = (lambda p: str(p)) if s["kind"] == "fake" else (lambda p: config.host_path(s, p))
    argv = [*s["argv"], "-b", "--factory-startup", "--python-exit-code", "1", "-P", here(run / "sets" / entry),
            "--", here(run / "request.json")]
    (run / "log.txt").unlink(missing_ok=True)
    try:
        proc = subprocess.Popen(argv, cwd=run, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as e:
        raise BlenderError("no_blender", f"Blender could not be started: {e}") from None
    if procs is not None:
        procs.append(proc)
    low, watch = [], _watch(s)
    if watch:
        threading.Thread(target=_mind, args=(watch, proc, low), daemon=True).start()
    try:
        local.wait_log(s, run / "log.txt", shots, proc, progress)
    except BlenderError as e:
        if not low:
            raise
        e = BlenderError("memory", f"Windows had only {low[0]:.1f} GB of memory left while Blender drew, so Blender was closed")
        e.crashed = True                                    # one more try, with one Blender
        raise e from None
    finally:
        local._kill(proc)
        local._kill(watch)


def _watch(s: dict):
    """A program of Windows that tells every 3 s how much memory it can still give out, in KB."""
    if s.get("kind") != "windows":
        return None
    try:
        return subprocess.Popen([str(PS), "-NoProfile", "-NonInteractive", "-Command",
                                 "trap { exit } while ($true) { [Console]::Out.WriteLine((Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory); "
                                 "Start-Sleep 3 }"], cwd="/mnt/c", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError:
        return None


def _mind(watch, proc, low: list) -> None:
    """End Blender before Windows runs out of memory: out of it, Windows ends programs at random, WSL with this studio too."""
    n = 0
    for line in watch.stdout:
        try:
            gb = int(line) / 1024 ** 2
        except ValueError:
            continue
        n = n + 1 if gb < STOP_GB else 0
        if n == 2:
            low.append(gb)
            local._kill(proc)
            return


PS = Path("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
STOP_GB = 2.5                                                     # less than this twice in a row closes Blender
BACK_S = 120                                                      # Windows takes about 80 s to see what Linux gave back
BLENDER_GB, SPARE_GB = 4, 3                                       # one Blender takes about 3 GB of a small set; the rest stays Windows' own


def free_gb(s: dict):
    """Memory Windows can still give out (its commit limit, WSL's share taken off), in GB; None when it cannot be known."""
    if s.get("kind") != "windows":
        return None
    try:
        r = subprocess.run([str(PS), "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory"],
                           cwd="/mnt/c", stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20)
        return int(r.stdout.strip()) / 1024 ** 2
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _give_back() -> bool:
    """Ask Linux to drop the files it only keeps to read them again sooner: Windows counts them as used by WSL (12 GB on
    2026-12-28). No root needed for our own part. False when there is little to give or it cannot be asked."""
    try:
        kb = {x.split(":")[0]: int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines()}
        cache = kb["Cached"] - kb.get("Shmem", 0) - 1024 ** 2
    except (OSError, ValueError, KeyError, IndexError):
        return False
    if cache < 1024 ** 2:
        return False
    uid = os.getuid()
    try:
        with open(f"/sys/fs/cgroup/user.slice/user-{uid}.slice/user@{uid}.service/memory.reclaim", "w") as f:
            f.write(f"{cache}K")
    except BlockingIOError:                                  # less than asked for: what there was is given back
        pass
    except OSError:
        return False
    return True


def room(s: dict, want: int = 1, say=print) -> int:
    """How many Blenders (1…want) fit in memory now. Windows out of memory ends programs at random, WSL among them, so
    with no room for one this stops here (specs/087)."""
    gb = free_gb(s)
    if gb is not None and gb < BLENDER_GB * want + SPARE_GB and _give_back():
        say("  Windows is short of memory: giving back what Linux only keeps to read files faster (up to 2 minutes)")
        end = time.time() + BACK_S
        while gb is not None and gb < BLENDER_GB * want + SPARE_GB and time.time() < end:
            time.sleep(BACK_S / 12)
            gb = free_gb(s)
    if gb is None:
        return want
    if gb < BLENDER_GB + SPARE_GB:
        raise BlenderError("memory", f"Windows has {gb:.1f} GB of memory left and Blender needs {BLENDER_GB + SPARE_GB}; close programs "
                                     "you do not need (WSL gives memory back after `wsl --shutdown`), then run again")
    return max(1, min(want, int((gb - SPARE_GB) // BLENDER_GB)))


def once_more(work, say=print):
    """work(False); when Blender crashed (it did not name a fault), work(True) once: it goes on from the pictures already drawn."""
    try:
        return work(False)
    except BlenderError as e:
        if not getattr(e, "crashed", False):
            raise
        say(f"  {e.message if e.code == 'memory' else e.message.split(' before')[0] + ' on its own'}: going on once with one Blender")
    return work(True)


class Yield(Exception):
    """Another run waits for the GPU: this one stops after the picture it is on and lines up again (specs/087 FR-007)."""


def turns(film: str, work, say=print, on_wait=None) -> None:
    """Run work(tick) with the GPU to ourselves; work calls tick() after each picture and may be stopped there by Yield, then it
    runs again (it goes on from the pictures already drawn) after whoever waited."""
    import ff
    while True:
        try:
            mine = ff.lock(film, wait=ff.wait_s(), say=say, on_wait=on_wait)
        except ff.FFError as e:
            raise F.RmError("check", e.message) from None
        t0, asked = time.time(), [time.time()]

        def tick():
            now = time.time()
            if mine and now - t0 > ff.YIELD_S and now - asked[0] > 2:
                asked[0] = now
                if ff.waiting():
                    raise Yield
        try:
            return work(tick)
        except Yield:
            say("  another film waits for the GPU: it goes first, then this one goes on")
        finally:
            if mine:
                ff.unlock(mine)


def _blender(s: dict, doc: dict, rows: list, progress=None, run: Path = None, size: list = None, say=print, on_wait=None) -> Path:
    """Draw the views in one run of Blender; the run folder with out/<key>/NNNN.png and view.json."""
    run = run or local.work_root(s, doc["dir"]) / doc["dir"].name / "plates"
    run.mkdir(parents=True, exist_ok=True)
    lock = run / "lock"
    if lock.is_file() and _alive(lock.read_text().strip()) and lock.read_text().strip() != str(os.getpid()):
        raise F.RmError("check", f"another remotion plates of this film is running (process {lock.read_text().strip()})")
    lock.write_text(str(os.getpid()))
    try:
        for sub in ("sets", "scripts"):
            shutil.rmtree(run / sub, ignore_errors=True)
        shutil.copytree(KIT, run / "sets", ignore=shutil.ignore_patterns("__pycache__"))
        (run / "scripts").mkdir()
        (run / "log.txt").unlink(missing_ok=True)
        groups = {}
        for r in rows:
            groups.setdefault((r["set"], r["variant"]), []).append(r)
        req = {"size": size or frame_size(doc), "sets": []}
        for (name, var), rs in groups.items():
            shutil.copyfile(sets_dir(doc["dir"]) / f"{name}.py", run / "scripts" / f"{name}.py")
            req["sets"].append({"set": name, "variant": var, "script": f"scripts/{name}.py",
                                "views": [{**r["data"], "id": r["id"], "key": r["key"], "frames": r["frames"]} for r in rs]})
        (run / "request.json").write_text(json.dumps(req, indent=1))

        def work(tick):
            def on(p):
                if progress:
                    progress(p)
                tick()
            room(s)
            once_more(lambda again: launch(s, run, "entry.py", [{"id": r["id"], "frames": r["frames"]} for r in rows], on), say)
        turns(doc["dir"].name, work, say, on_wait)
        return run
    finally:
        lock.unlink(missing_ok=True)


def _take(doc: dict, run: Path, r: dict) -> dict:
    """The drawn PNGs of a view, graded, as JPG (PNG with alpha) in public/plates/ under the hash of their bytes."""
    src = run / "out" / r["key"]
    info = json.loads((src / "view.json").read_text(encoding="utf-8"))
    n = r["frames"]
    if len(info["cams"]) != n or any(not (src / f"{i:04d}.png").is_file() for i in range(n)):
        raise F.RmError("check", f"{r['id']}: Blender did not write all {n} pictures")
    ext, alpha = ("png", True) if r["data"].get("alpha") else ("jpg", False)
    folder = doc["dir"] / "public" / "plates" / r["id"].split("/")[0]
    tmp = folder / f".{r['name']}.tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    eq = f"eq=gamma={info['gamma']}:saturation={info['saturation']}"
    vf = ["-filter_complex", f"[0:v]split[a][b];[a]{eq},format=rgb24[c];[b]alphaextract[d];[c][d]alphamerge,format=rgba[o]", "-map", "[o]"] \
        if alpha else ["-vf", f"{eq},scale=out_range=pc:out_color_matrix=bt601,format=yuvj444p", "-q:v", "2"]
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-start_number", "0", "-i", str(src / "%04d.png"), *vf, "-start_number", "0",
                        "-frames:v", str(n), str(tmp / f"%04d.{ext}")], capture_output=True, text=True)
    files = [tmp / f"{i:04d}.{ext}" for i in range(n)]
    if p.returncode or not all(f.is_file() for f in files):
        shutil.rmtree(tmp, ignore_errors=True)
        raise F.RmError("check", f"{r['id']}: ffmpeg could not write the pictures: {p.stderr.strip()[-300:]}")
    sha, (w, h) = plates.view_sha(files), plates.size_of(files[0])
    to = folder / f"{r['name']}-{sha[:8]}"
    if n == 1:
        to = to.with_name(f"{to.name}.{ext}")
        os.replace(files[0], to)
        tmp.rmdir()
        made = [to]
    else:
        shutil.rmtree(to, ignore_errors=True)              # same hash, or cut off half way: these bytes replace it
        os.replace(tmp, to)
        made = [to / f.name for f in files]
    pub = doc["dir"] / "public"
    return {"id": r["id"], "src": [f"{doc['slug']}/{f.relative_to(pub).as_posix()}" for f in made], "w": w, "h": h,
            "over": r["data"]["over"], "from": r["first"], "cams": info["cams"], "sha": sha}


def _tops(doc: dict, views: dict) -> set:
    """The files and folders of public/plates/<set>/ the views use, as "<set>/<name>"."""
    out = set()
    for v in views.values():
        for s in v["src"]:
            parts = s.split("/plates/", 1)[-1].split("/")
            out.add("/".join(parts[:2]))
    return out


def _clean(doc: dict, keep: set) -> None:
    """Remove the pictures neither plates.ts nor its previous version names; only names this command writes."""
    base = doc["dir"] / "public" / "plates"
    for folder in base.iterdir() if base.is_dir() else ():
        if not folder.is_dir() or folder.is_symlink():
            continue
        for p in folder.iterdir():
            if re.fullmatch(r"[a-z][a-z0-9_-]*-[0-9a-f]{8}(\.jpg|\.png)?", p.name) and f"{folder.name}/{p.name}" not in keep:
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()


def _finish(doc: dict, have: dict, new: dict, idx: dict) -> None:
    """plates.ts, then index.json, then the pictures nothing names any more."""
    before = _tops(doc, have)
    if plates.write(doc, new):
        idx["prev"] = sorted(before)
    _write_json(index_path(doc), idx)
    _clean(doc, _tops(doc, new) | set(idx["prev"]))


def make(doc: dict, wanted: list = (), force: bool = False, say=print) -> list:
    """Draw the views that changed and write plates.ts. Returns the ids drawn."""
    if F.uses_cam(doc):
        raise bad("this film uses the kit's 3D camera (withCam): Blender backgrounds are not supported with it yet (specs/085)")
    rows = read(doc, say)
    mine = pick(rows, list(wanted))
    have = plates.read(doc)
    if not rows and not have:
        raise bad(f"no set yet: write films/{doc['dir'].name}/blender/sets/<name>.py with views(v) and build(k, variant)")
    far = drawclient.active()                              # inside a job of the app its core draws (specs/087)
    s = None if far else config.settings()
    if not far:
        config.check(s)
    version = drawclient.version() if far else blender_version(s)
    idx = index(doc)
    todo = [r for r in mine if force or state(doc, r, have, idx, version) != "ok"]
    ids = {r["decl"]: r["id"] for r in rows}
    gone = sorted(n for n in set(have) - set(ids) if not _stageshots().shot_of(have[n])) if not wanted else []
    if not todo and not gone:
        say(f"✓ {len(mine)} views, nothing changed")
        return []
    if not plates.uses(doc) and F.build_record(doc):
        say("note: this film's first background: the kit counts one more file, so its approved pictures and video are drawn again")
    if todo:
        total = sum(r["frames"] for r in todo)
        say(f"Blender {version}: {len(todo)} of {len(mine)} views, {total} pictures: " + ", ".join(
            r["id"] + (f" ×{r['frames']}" if r["frames"] > 1 else "") for r in todo))
        t0, last = time.time(), [""]

        def progress(p):
            if p["shot"] != last[0]:
                last[0] = p["shot"]
                say(f"  {p['shot']} ({p['frame']}/{p['frames']}, {time.time() - t0:.0f} s)")
        if far:
            rid, run = drawclient.draw(doc, "plates", [{"id": r["id"], "place": r["set"], "variant": r["variant"], "key": r["key"],
                                                        "frames": r["frames"], "data": r["data"]} for r in todo], frame_size(doc), "full", say)
        else:
            run = _blender(s, doc, todo, progress, say=say)
        made = {r["decl"]: _take(doc, run, r) for r in todo}
        if far:
            drawclient.taken(rid)
        else:
            shutil.rmtree(run / "out", ignore_errors=True)
        say(f"  drawn in {time.time() - t0:.0f} s")
        for r in todo:
            idx["views"][r["id"]] = {"key": r["key"], "blender": version, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    else:
        made = {}
    new = {k: v for k, v in {**have, **made}.items() if k not in gone}
    keep = {v["id"] for v in new.values()}
    idx["views"] = {k: v for k, v in idx["views"].items() if k in keep}
    _finish(doc, have, new, idx)
    if gone:
        say(f"removed from plates.ts (no longer in the sets): {', '.join(gone)}")
    say(f"✓ episode/plates.ts: {len(new)} views")
    return [r["id"] for r in todo]


def status(doc: dict, wanted: list = (), say=print) -> list:
    """[(id, state)] without opening Blender's window or drawing."""
    rows = pick(read(doc, say), list(wanted))
    have, idx = plates.read(doc), index(doc)
    try:
        s = config.settings()
        config.check(s)
        version = blender_version(s)
    except (BlenderError, OSError):
        version = ""
    out = [(r["id"], state(doc, r, have, idx, version)) for r in rows]
    if not wanted:
        out += [(v["id"], "no longer in the sets") for k, v in sorted(have.items())
                if k not in {r["decl"] for r in rows} and not _stageshots().shot_of(v)]
    for (i, st) in out:
        n = next((r["frames"] for r in rows if r["id"] == i), 0)
        say(f"{i:28} {f'{n} pictures' if n > 1 else 'still':14} {st}")
    return out
