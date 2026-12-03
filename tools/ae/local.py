"""Run After Effects on this machine from the command line (specs/032 T007, research R3/R4).

Used outside a job (development machine: WSL with AE on Windows, or macOS). Inside the app a job goes through the
desktop app's bridge instead (tools/ae/remote.py). Steps: bundle → work/<id>/ → AfterFX -r entry.jsx (macOS:
osascript DoScriptFile) → wait for log.txt START … DONE → close AfterFX → aerender MASTER → master.mp4 + marks."""
import json
import os
import re
import secrets
import shutil
import subprocess
import time
from pathlib import Path

from ae import bundle

def config_path() -> Path:
    """ae.json, read each time: a test that sets STUDIO_AE_CONFIG after this module was imported gets its own file."""
    return Path(os.environ.get("STUDIO_AE_CONFIG") or Path.home() / ".config" / "claude-utube" / "ae.json")
FAKE = Path(__file__).resolve().parents[2] / "desktop" / "test" / "fake-ae.mjs"
START_TIMEOUT = 240           # a cold After Effects start took ~90 s (2026-11-24)
SHOT_TIMEOUT = 300
BATCH_SHOTS = 30          # specs/041: one After Effects project per 30 shots (163 shots in one needed ~15 GB of RAM)
MIN_FREE = 2 * 1024 ** 3
OM_TEMPLATE = "H.264 - Match Render Settings - 40 Mbps"
EXIT = {"ae_missing": 3, "ae_unavailable": 3, "ae_scripting_off": 3, "bridge_lost": 3}


class AeError(Exception):
    def __init__(self, code: str, message: str, log_tail: str = ""):
        super().__init__(message)
        self.code, self.message, self.log_tail = code, message, log_tail

    def exit_code(self) -> int:
        return EXIT.get(self.code, 1)


def load_config() -> dict:
    try:
        cfg = json.loads(config_path().read_text(encoding="utf-8"))
        return cfg if isinstance(cfg, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(changes: dict) -> dict:
    cfg = load_config()
    cfg.update({k: v for k, v in changes.items() if v is not None})
    cfg_path = config_path()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cfg_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    tmp.replace(cfg_path)
    return cfg


def _newest(paths) -> str:
    def year(p):
        m = re.search(r"(20\d\d)", str(p))
        return int(m.group(1)) if m else 0
    paths = [p for p in paths if Path(p).exists()]
    return str(max(paths, key=year)) if paths else ""


def find_ae() -> dict:
    """Default install places: Windows seen from WSL (/mnt/c/Program Files/Adobe/…) or macOS /Applications."""
    win = list(Path("/mnt/c/Program Files/Adobe").glob("Adobe After Effects */Support Files/AfterFX.exe")) \
        if Path("/mnt/c/Program Files/Adobe").is_dir() else []
    if win:
        fx = _newest(win)
        return {"afterfx": fx, "aerender": str(Path(fx).with_name("aerender.exe"))}
    mac = list(Path("/Applications").glob("Adobe After Effects */Adobe After Effects *.app")) if Path("/Applications").is_dir() else []
    if mac:
        app = _newest(mac)
        return {"afterfx": app, "aerender": str(Path(app).parent / "aerender")}
    return {}


def settings() -> dict:
    """Paths in use: fake AE (STUDIO_AE_FAKE=1), else ae.json, else the default install places."""
    cfg = load_config()
    if os.environ.get("STUDIO_AE_FAKE") == "1":
        node = shutil.which("node") or "node"
        return {"kind": "fake", "afterfx": [node, str(FAKE), "afterfx"], "aerender": [node, str(FAKE), "aerender"],
                "work": os.environ.get("STUDIO_AE_WORK") or cfg.get("work") or "",   # a fake run never uses the real one
                "shotTimeoutSec": int(cfg.get("shotTimeoutSec") or os.environ.get("STUDIO_AE_SHOT_TIMEOUT") or SHOT_TIMEOUT),
                "startTimeoutSec": int(os.environ.get("STUDIO_AE_START_TIMEOUT") or START_TIMEOUT),
                "batchShots": _batch(cfg)}
    found = find_ae()
    fx = cfg.get("afterfx") or found.get("afterfx", "")
    kind = "windows" if fx.lower().endswith(".exe") else ("mac" if fx.endswith(".app") else "unknown")
    return {"kind": kind, "afterfx": fx, "aerender": cfg.get("aerender") or found.get("aerender", ""),
            "work": cfg.get("work", ""), "shotTimeoutSec": int(cfg.get("shotTimeoutSec") or SHOT_TIMEOUT),
            "startTimeoutSec": int(os.environ.get("STUDIO_AE_START_TIMEOUT") or START_TIMEOUT),
            "batchShots": _batch(cfg)}


def _batch(cfg: dict) -> int:
    """Shots per After Effects project: ae.json → batchShots, else STUDIO_AE_BATCH, else 30 (0 or bad = 30)."""
    for v in (cfg.get("batchShots"), os.environ.get("STUDIO_AE_BATCH")):
        try:
            if v is not None and int(v) > 0:
                return int(v)
        except (TypeError, ValueError):
            pass
    return BATCH_SHOTS


def winpath(p) -> str:
    r = subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True)
    if r.returncode:
        raise AeError("bad_work", f"{p} is not a folder Windows can see; set a work folder under /mnt/<drive>/ "
                                  "with: sh bin/studio config ae --work /mnt/e/claude-utube-ae/work")
    return r.stdout.strip()


def check(s: dict) -> None:
    if s["kind"] == "fake":
        return
    if not s["afterfx"] or not Path(s["afterfx"]).exists():
        raise AeError("ae_missing", "After Effects was not found on this machine"
                      + (f" ({s['afterfx']})" if s["afterfx"] else "")
                      + "; set its path with: sh bin/studio config ae --afterfx <AfterFX.exe or .app> --aerender <aerender>")
    if s["kind"] == "unknown":
        raise AeError("ae_missing", f"{s['afterfx']} is neither AfterFX.exe nor an After Effects .app")


def free_bytes(folder) -> int:
    return shutil.disk_usage(folder).free


REPAIR = ("If After Effects shows \"Crash Repair Options\", click Continue (not Safe Mode or Reset Preferences: "
          "those stop the studio's scripts).")


def _kill(s: dict, procs=(), aerender: bool = False) -> None:
    """Stop what this run started, but never After Effects itself: it stays open (specs/031), and a forced close makes
    it ask "Crash Repair Options" at the next start, which stops every script until someone clicks Continue."""
    if s["kind"] != "windows":
        for p in procs:
            if p and p.poll() is None:
                p.kill()
    elif aerender:                                    # a manual aerender run is its own program: only that one
        subprocess.run(["/mnt/c/Windows/System32/taskkill.exe", "/IM", "aerender.exe", "/F"], capture_output=True)


def _path(s: dict, p) -> str:
    return winpath(p) if s["kind"] == "windows" else str(p)


def _argv(s: dict, tool: str) -> list:
    v = s[tool]
    return list(v) if isinstance(v, list) else [v]


def _tail(text: str, n: int = 20) -> str:
    return "\n".join(text.strip().splitlines()[-n:])


def run_script(s: dict, entry: Path):
    """Start AfterFX on the entry script; returns the process (may exit at once after handing the script to AE)."""
    if s["kind"] == "mac":
        script = f'tell application "{s["afterfx"]}" to DoScriptFile "{entry}"'
        return subprocess.Popen(["osascript", "-e", script], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cwd = entry.parent
    return subprocess.Popen(_argv(s, "afterfx") + ["-r", _path(s, entry)], cwd=cwd,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def wait_log(s: dict, log: Path, shots: list, proc, progress=None, sleep=0.25) -> str:
    """Wait for START (start timeout), then a new line at least every shot timeout, until DONE."""
    t0 = time.time()
    last, seen, text = t0, 0, ""
    while True:
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        lines = text.splitlines()
        if lines and lines[-1].strip() == "DONE" or any(x.strip() == "DONE" for x in lines):
            return text
        if len(lines) > seen:
            seen, last = len(lines), time.time()
            done = [x for x in lines if re.match(r"shot \S+ ok", x)]
            if progress and lines[-1].startswith("render "):
                progress({"state": "running", "shot": "MASTER", "index": len(shots), "total": len(shots)})
            elif progress and done:
                progress({"state": "running", "shot": "S" + done[-1].split()[1], "index": len(done), "total": len(shots)})
        now = time.time()
        if not lines and now - t0 > s["startTimeoutSec"]:
            _kill(s, [proc])
            raise AeError("ae_scripting_off", "After Effects did not start the script in "
                          f"{s['startTimeoutSec']} s (it was left open). A dialog may be waiting: " + REPAIR + " Check "
                          "Edit > Preferences > Scripting & Expressions > \"Allow Scripts to Write Files and Access Network\".")
        allow = s["shotTimeoutSec"] * (max(1, len(shots)) if lines and lines[-1].startswith("render ") else 1)   # render phase
        if lines and now - last > allow:
            _kill(s, [proc])
            raise AeError("ae_stalled", f"After Effects made no progress for {int(allow)} s (it was left open). "
                          + REPAIR, _tail(text))
        time.sleep(sleep)


def render(s: dict, aep: Path, out: Path, timeout: float) -> str:     # aerender: kept for a manual render only
    cmd = _argv(s, "aerender") + ["-project", _path(s, aep), "-comp", "MASTER", "-OMtemplate", OM_TEMPLATE,
                                  "-output", _path(s, out)]
    try:
        r = subprocess.run(cmd, cwd=aep.parent, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        _kill(s, aerender=True)
        raise AeError("shot_timeout", f"aerender ran longer than {int(timeout)} s", _tail(str(e.stdout or "")))
    return (r.stdout or "") + (r.stderr or "")


def build(film_dir, shots=None, progress=None, s: dict = None, sheet: dict = None, draft: bool = False) -> dict:
    """Build and render these shots on this machine; returns {master, marks, checks, log, dir}. More shots than
    batchShots (specs/041): one After Effects project per batch, the batch videos joined by copy, marks offset."""
    s = s or settings()
    check(s)
    size = int(s.get("batchShots") or BATCH_SHOTS)
    want = list(shots) if shots else ([] if sheet else _film_shots(film_dir))
    if sheet or len(want) <= size:
        return _build_one(film_dir, shots, progress, s, sheet, draft)
    batches = [want[i:i + size] for i in range(0, len(want), size)]
    parts, marks, keys, checks, logs, off = [], [], {}, [], [], 0.0
    for k, b in enumerate(batches):
        def prog(p, k=k, b=b):
            if progress and p.get("shot"):
                done = k * size + int(p.get("index") or 0)
                progress({**p, "index": min(done, len(want)), "total": len(want), "batch": f"{k + 1}/{len(batches)}"})
        r = _build_one(film_dir, b, prog, s, None, draft)
        for m in r["marks"]:
            marks.append([round(float(m[0]) + off, 4), round(float(m[1]) + off, 4), *m[2:]])
        off += float(r["duration"])
        keys.update(r.get("keys") or {})
        checks += list(r.get("checks") or [])
        logs.append(f"BATCH {k + 1}/{len(batches)} {b[0]}-{b[-1]} {r['dir']}\n" + r["log"])
        parts.append(r["master"])
    folder = Path(parts[0]).parent.parent / (Path(parts[0]).parent.name + "-joined")
    return {"master": _join(parts, folder), "marks": marks, "duration": round(off, 4), "checks": checks,
            "log": "\n".join(logs), "dir": str(folder), "keys": keys, "batches": len(batches)}


def _film_shots(film_dir) -> list:
    try:
        return list(json.loads((Path(film_dir) / "film.json").read_text(encoding="utf-8")).get("shots") or [])
    except (OSError, ValueError):
        return []


def _join(parts: list, folder: Path) -> str:
    """Join the batch videos without a new encode (one render template, so the streams match)."""
    folder.mkdir(parents=True, exist_ok=True)
    lst = folder / "list.txt"
    lst.write_text("".join("file '%s'\n" % str(p).replace("'", "'\\''") for p in parts), encoding="utf-8")
    out = folder / "master.mp4"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(out)], capture_output=True, text=True)
    if r.returncode or not out.is_file() or out.stat().st_size == 0:
        raise AeError("render_error", "the batch videos could not be joined: " + r.stderr.strip()[-300:])
    return str(out)


def _build_one(film_dir, shots, progress, s: dict, sheet, draft) -> dict:
    work = Path(s["work"] or (Path.home() / ".cache" / "claude-utube-ae" if s["kind"] in ("fake", "mac") else ""))
    if not s["work"] and s["kind"] == "windows":
        raise AeError("bad_work", "set a work folder Windows can see: sh bin/studio config ae --work /mnt/e/claude-utube-ae/work")
    work.mkdir(parents=True, exist_ok=True)
    if free_bytes(work) < MIN_FREE:
        raise AeError("disk_low", f"the work folder {work} has less than 2 GB free")
    rid = time.strftime("ae-%Y%m%d-%H%M%S-") + secrets.token_hex(2)
    folder = work / rid
    b = bundle.make(film_dir, shots, folder.with_suffix(".tar"), sheet=sheet, draft=draft)
    for w in b.get("warnings") or []:                      # specs/045: hits left out
        print(f"camera: {w}", flush=True)
    bundle.extract(b["path"], folder)
    Path(b["path"]).unlink()
    return run_folder(s, folder, b["shots"], b["proj"], progress)


def build_layers(film_dir, plan: dict, out_root, progress=None, s: dict = None) -> dict:
    """The cast layers pass (specs/038 T044): After Effects draws each job of plan (tools/ae/castpass.py) as a
    transparent AVI, then ffmpeg turns each into <out_root>/<shot>/<char>-<view>/f####.png (RGBA). Returns
    {"dir", "log", "layers": {job name: folder}}."""
    s = s or settings()
    check(s)
    work = Path(s["work"] or (Path.home() / ".cache" / "claude-utube-ae" if s["kind"] in ("fake", "mac") else ""))
    if not s["work"] and s["kind"] == "windows":
        raise AeError("bad_work", "set a work folder Windows can see: sh bin/studio config ae --work /mnt/e/claude-utube-ae/work")
    work.mkdir(parents=True, exist_ok=True)
    folder = work / (time.strftime("ae-layers-%Y%m%d-%H%M%S-") + secrets.token_hex(2))
    b = bundle.make(film_dir, None, folder.with_suffix(".tar"), layers=plan)
    bundle.extract(b["path"], folder)
    Path(b["path"]).unlink()
    proc = run_script(s, folder / "entry.jsx")
    text = wait_log(s, folder / "log.txt", b["shots"], proc, progress)
    if proc.poll() is None and s["kind"] == "fake":
        proc.wait(timeout=10)
    errs = [x for x in text.splitlines() if x.startswith("ERR")]
    if errs:
        raise AeError("render_error" if errs[0].startswith("ERR render") else "build_error", errs[0], _tail(text))
    out = {}
    for j in plan["jobs"]:
        avi = folder / f"{j['name']}.avi"
        lay = j.get("layer") or j["char"]
        if not avi.is_file() or not re.search(rf"^layer {re.escape(j['shot'])} {re.escape(lay)} {j['view']} ok$",
                                              text, re.M):
            raise AeError("render_error", f"After Effects drew no layer {j['shot']} {lay} {j['view']}", _tail(text))
        dst = Path(out_root) / j["shot"] / f"{lay}-{j['view']}"
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(avi), "-pix_fmt", "rgba", "-frames:v", str(j["frames"]),
                            str(dst / "f%04d.png")], capture_output=True, text=True)
        n = len(list(dst.glob("f*.png")))
        if r.returncode or n < j["frames"]:
            raise AeError("render_error", f"layer {j['name']}: {n}/{j['frames']} frames from the AVI "
                                          f"{r.stderr.strip()[-200:]}", _tail(text))
        avi.unlink()                                          # 4.7 MB a frame at 1080²: the PNGs are kept, not the AVI
        out[j["name"]] = str(dst)
    return {"dir": str(folder), "log": text, "layers": out}


def run_folder(s: dict, folder: Path, shots: list, proj: str, progress=None) -> dict:
    """Run an unpacked bundle in folder (shared by the CLI and tests)."""
    log = folder / "log.txt"
    # AfterFX -r hands the script to the open After Effects, which builds and renders MASTER itself (render queue) and
    # stays open: no kill, no aerender (a forced close leaves AE on a start-up dialog; a cold start takes minutes).
    proc = run_script(s, folder / "entry.jsx")
    text = wait_log(s, log, shots, proc, progress)
    errs = [x for x in text.splitlines() if x.startswith("ERR")]
    checks = [x for x in text.splitlines() if x.startswith("CHECK ")]
    if proc.poll() is None and s["kind"] == "fake":
        proc.wait(timeout=10)
    if errs:
        raise AeError("render_error" if errs[0].startswith("ERR render") else "build_error", errs[0], _tail(text))
    out = folder / "master.mp4"
    marks_file = folder / f"shots_{proj[:-4]}.json"
    if not marks_file.exists():
        raise AeError("build_error", "After Effects finished but wrote no shot marks", _tail(text))
    if not out.exists() or out.stat().st_size == 0:
        raise AeError("render_error", "After Effects rendered no video", _tail(text))
    marks = json.loads(marks_file.read_text(encoding="utf-8"))
    keys = {}
    kf = folder / f"keys_{proj[:-4]}.json"                    # specs/035 R5: keyframed motions per shot
    if kf.is_file():
        try:
            keys = json.loads(kf.read_text(encoding="utf-8"))
        except ValueError:
            keys = {}
    return {"master": str(out), "marks": marks["shots"], "duration": marks["duration"], "checks": checks,
            "log": text, "dir": str(folder), "keys": keys}
