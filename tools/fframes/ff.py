"""The fframes render path's machine side (specs/082): config, status, build, fonts, and running a job of studio-ff.

studio-ff (tools/fframes/src/main.rs) runs on the Windows side: in WSL only software Vulkan exists, the NVIDIA Vulkan
driver is on Windows (research R1). Everything lives in one Windows folder, <win_dir> (default
%LOCALAPPDATA%\\claude-utube\\ff): bin\\ (studio-ff.exe and the FFmpeg DLLs), src\\ (the build copy), fonts\\, jobs\\,
lock. The studio installs nothing: a missing toolchain or FFmpeg build is named with how to install it.

  sh bin/studio fframes status [--json]
  sh bin/studio fframes config [--ffmpeg <win path>] [--libclang <win path>] [--win-dir <win path>] [--bin <exe>]
  sh bin/studio fframes build
  sh bin/studio fframes fonts

Exit codes: 0 ok, 2 bad input, 3 no GPU, 4 a part missing.
Test hooks: STUDIO_FF_FAKE=<python script> runs instead of studio-ff.exe (args: probe | run <job.json in WSL>);
STUDIO_FF_FAKE_DEVICE=cpu|none is passed to studio-ff (its probe answers that device).
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
# in a job of the app STUDIO_ROOT is the job folder, which has no .studio/: the machine's settings stay with the code
ROOT = HERE.parents[1] if os.environ.get("STUDIO_JOB") else Path(os.environ.get("STUDIO_ROOT") or HERE.parents[1])
VERSION = "1.5.0"                                        # fframes, pinned in Cargo.toml
DLLS = ("avcodec-63.dll", "avformat-63.dll", "avutil-61.dll", "swresample-7.dll", "swscale-10.dll",
        "avfilter-12.dll", "avdevice-63.dll")            # FFmpeg 9.0 shared (research R9)
FFMPEG_HINT = ("download the FFmpeg build named in tools/fframes/bundle.lock (LGPL, 9.0.2 shared, BtbN), unzip it, then "
               "sh bin/studio fframes config --ffmpeg '<its folder>' (9.1 does not build: CUarray unknown)")
# fframes' font database answers the generic families with these names (fontdb defaults; fframes keeps the database
# to itself, so they cannot be changed without changing fframes). Chrome draws an unknown family and the generic ones
# with fontconfig's answer (DejaVu on WSL): copies of those faces renamed to these families make fframes draw the same.
GENERIC = {"Arial": "sans-serif", "Times New Roman": "serif", "Courier New": "monospace"}
# The kit's three Google faces (tools/remotion/kit/fonts.ts), OFL; the CSS API gives TrueType to an old agent
FONTS = {"Bricolage Grotesque": (600, 700, 800), "Fragment Mono": (400,), "Kalam": (400, 700)}


class FFError(Exception):
    """code → exit: bad 2, software 3, deps 4, check 1."""
    EXIT = {"bad": 2, "software": 3, "deps": 4, "check": 1, "busy": 1}

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message

    @property
    def exit(self) -> int:
        return self.EXIT.get(self.code, 1)


# ------------------------------------------------------------------ machine
def cmd_exe():
    """cmd.exe from PATH, or at its fixed place: the app's Linux (ClaudeUtube) sets appendWindowsPath=false, so PATH
    has no Windows folders there even though Windows programs still run (WSL interop)."""
    return shutil.which("cmd.exe") or next((str(p) for p in (Path("/mnt/c/Windows/System32/cmd.exe"),) if p.exists()), None)


def available() -> bool:
    """Windows + WSL: the fast path can reach the Windows side (research R1). A fake drawing program counts."""
    if os.environ.get("STUDIO_FF_FAKE"):
        return True
    return Path("/proc/sys/fs/binfmt_misc/WSLInterop").exists() and cmd_exe() is not None


def _cmd(parts, timeout: int = 60, env: dict = None) -> subprocess.CompletedProcess:
    """Run a Windows command through cmd.exe from a Windows folder (cmd.exe refuses a WSL working folder). `parts` is
    a list: WSL quotes each part itself (quotes written into a part arrive escaped). `env` reaches Windows by WSLENV."""
    if isinstance(parts, str):
        parts = [parts]
    e = dict(os.environ)
    if env:
        e.update(env)
        e["WSLENV"] = ":".join([x for x in (os.environ.get("WSLENV") or "").split(":") if x] + list(env))
    return subprocess.run([cmd_exe() or "cmd.exe", "/c", *parts], capture_output=True, text=True, timeout=timeout, cwd="/mnt/c", env=e)


def to_wsl(win: str) -> Path:
    if os.environ.get("STUDIO_FF_FAKE"):                          # tests: paths stay as they are
        return Path(win)
    r = subprocess.run(["wslpath", "-u", win], capture_output=True, text=True)
    if r.returncode:
        raise FFError("bad", f"not a Windows path: {win}")
    return Path(r.stdout.strip())


def to_win(p) -> str:
    if os.environ.get("STUDIO_FF_FAKE"):
        return str(p)
    r = subprocess.run(["wslpath", "-w", str(p)], capture_output=True, text=True)
    if r.returncode:
        raise FFError("bad", f"no Windows path for {p}")
    return r.stdout.strip()


# ------------------------------------------------------------------ config
def conf_path() -> Path:
    if os.environ.get("STUDIO_FF_CONF"):                          # tests
        return Path(os.environ["STUDIO_FF_CONF"])
    return ROOT / ".studio" / "fframes.json"


def load_conf() -> dict:
    try:
        c = json.loads(conf_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        c = {}
    return c


def save_conf(c: dict) -> None:
    conf_path().parent.mkdir(parents=True, exist_ok=True)
    conf_path().write_text(json.dumps(c, indent=1) + "\n", encoding="utf-8")


def win_dir(c: dict = None) -> Path:
    """<win_dir> as a WSL path; the default is %LOCALAPPDATA%\\claude-utube\\ff."""
    c = c if c is not None else load_conf()
    if os.environ.get("STUDIO_FF_WIN_DIR"):                       # tests: a plain folder
        return Path(os.environ["STUDIO_FF_WIN_DIR"])
    if c.get("win_dir"):
        return to_wsl(c["win_dir"])
    r = _cmd("echo %LOCALAPPDATA%")
    local = (r.stdout or "").strip()
    if r.returncode or not local or "%" in local:
        raise FFError("deps", "cannot read %LOCALAPPDATA% from Windows")
    return to_wsl(local + "\\claude-utube\\ff")


def _manifest(d: Path) -> dict:
    try:
        return json.loads((d / "ff-manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def programs(c: dict = None) -> list:
    """The studio-ff programs this machine has, in the order they are preferred (specs/083 research R3):
    the owner's own (`fframes config --bin`), the one the Windows app brought (<win_dir>\\bundle.json), the hand
    build of `fframes build` (<win_dir>\\bin). Each: {kind, exe, src_hash, version}; only existing ones."""
    c = c if c is not None else load_conf()
    wd = win_dir(c)
    out = []
    if c.get("bin"):
        p = to_wsl(c["bin"])
        p = p if p.suffix.lower() == ".exe" else p / "studio-ff.exe"
        b = c.get("built") or {}
        if p.is_file():
            out.append({"kind": "hand-built", "exe": p, "src_hash": _manifest(p.parent).get("src_hash") or b.get("src_hash"),
                        "version": b.get("version")})
    try:
        bj = json.loads((wd / "bundle.json").read_text(encoding="utf-8"))
        p = to_wsl(bj["dir"]) / "studio-ff.exe"
        if p.is_file():
            out.append({"kind": "bundled", "exe": p, "src_hash": bj.get("src_hash") or _manifest(p.parent).get("src_hash"),
                        "version": bj.get("version")})
    except (OSError, ValueError, KeyError):
        pass
    p = wd / "bin" / "studio-ff.exe"
    if p.is_file():
        b = c.get("built") or {}
        out.append({"kind": "hand-built", "exe": p, "src_hash": b.get("src_hash"), "version": b.get("version")})
    return out


def program(c: dict = None) -> dict:
    """The program in use: the first one built from these sources; else the first one found; else None."""
    ps = programs(c)
    h = src_hash()
    return next((p for p in ps if p["src_hash"] == h), ps[0] if ps else None)


def exe(c: dict = None) -> Path:
    p = program(c)
    return p["exe"] if p else win_dir(c) / "bin" / "studio-ff.exe"


def fonts_dir(c: dict = None) -> Path:
    return win_dir(c) / "fonts"


def src_hash() -> str:
    h = hashlib.sha256()
    for p in sorted([HERE / "Cargo.toml", HERE / "Cargo.lock", *(HERE / "src").rglob("*.rs")]):
        if p.is_file():
            h.update(p.name.encode() + p.read_bytes().replace(b"\r\n", b"\n"))   # a Windows checkout (CRLF) hashes the same
    return h.hexdigest()[:16]


# ------------------------------------------------------------------ the drawing program
def _invoke(args: list, timeout: int) -> subprocess.CompletedProcess:
    fake = os.environ.get("STUDIO_FF_FAKE")
    if fake:
        return subprocess.run([sys.executable, fake, *args], capture_output=True, text=True, timeout=timeout)
    win_args = [a if not a.startswith("/") else to_win(a) for a in args]
    env = {"STUDIO_FF_FAKE_DEVICE": os.environ["STUDIO_FF_FAKE_DEVICE"]} if os.environ.get("STUDIO_FF_FAKE_DEVICE") else None
    return _cmd([to_win(exe()), *win_args], timeout=timeout, env=env)


def _lines(out: str) -> list:
    rows = []
    for line in (out or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except ValueError:
                pass
    return rows


def probe() -> dict:
    """{"gpu", "type", "vulkan"}; FFError("software") when the first Vulkan device is not a GPU or there is none."""
    r = _invoke(["probe"], timeout=60)
    rows = _lines(r.stdout)
    row = rows[0] if rows else {}
    if r.returncode == 3 or row.get("type") not in ("discrete", "integrated"):
        why = row.get("error") or f"{row.get('gpu', '?')} ({row.get('type', '?')})"
        raise FFError("software", f"no GPU for the fast path: {why}")
    if r.returncode:
        raise FFError("deps", f"studio-ff probe failed: {(r.stderr or r.stdout).strip()[-200:]}")
    return row


def run_job(job: dict, job_file: Path, timeout: int = 6 * 3600, on_line=None) -> list:
    """Write job.json (Windows paths inside) and run studio-ff on it; the JSON lines, or FFError on an error line."""
    job_file.parent.mkdir(parents=True, exist_ok=True)
    job_file.write_text(json.dumps(job, indent=1), encoding="utf-8")
    r = _invoke(["run", str(job_file)], timeout=timeout)
    rows = _lines(r.stdout)
    for row in rows:
        if on_line and "done" in row:
            on_line(row)
    err = next((x for x in rows if "error" in x), None)
    if r.returncode or err:
        msg = (err or {}).get("error") or (r.stderr or r.stdout or "no output").strip()[-300:]
        code = "software" if r.returncode == 3 else "bad" if r.returncode == 2 else "check"
        e = FFError(code, f"studio-ff: {msg}")
        e.frame = (err or {}).get("frame")
        e.image = (err or {}).get("image")                      # specs/085: the plate it could not read
        raise e
    return rows


# ------------------------------------------------------------------ status
def _part(name, ok, info="", fix=""):
    return {"name": name, "ok": bool(ok), "info": info, "fix": fix}


def status(probe_gpu: bool = True) -> dict:
    """Each part of the fast path and a verdict: {"parts", "usable", "exit"} (contracts/cli.md)."""
    c = load_conf()
    parts = []
    if not available():
        parts.append(_part("windows", False, "not Windows + WSL", "the fast path runs only on Windows + WSL"))
        return {"parts": parts, "usable": False, "exit": 4}
    parts.append(_part("windows", True, "WSL interop"))
    fake = bool(os.environ.get("STUDIO_FF_FAKE"))
    try:
        wd = win_dir(c)
    except FFError as e:
        parts.append(_part("win_dir", False, e.message, "set it: sh bin/studio fframes config --win-dir '<folder>'"))
        return {"parts": parts, "usable": False, "exit": 4}
    pr = program(c)
    fresh = bool(pr) and pr["src_hash"] == src_hash()
    if not pr:
        parts.append(_part("program", False, "studio-ff.exe missing",
                           "install the Windows app (it brings it), or sh bin/studio fframes build"))
    elif not fresh:
        parts.append(_part("program", False, f"{pr['kind']} {to_win(pr['exe'])} is from other sources",
                           "update the Windows app, or sh bin/studio fframes build"))
    else:
        where = f"bundled {pr['version']}" if pr["kind"] == "bundled" else f"hand-built {to_win(pr['exe'])}"
        parts.append(_part("program", True, f"{where} (fframes {VERSION})"))
    bindir = pr["exe"].parent if pr else wd / "bin"
    miss = [d for d in DLLS if not (bindir / d).is_file()]
    parts.append(_part("ffmpeg", not miss, "FFmpeg 9.0 DLLs next to studio-ff.exe" if not miss
                       else f"missing {', '.join(miss)}", "sh bin/studio fframes build (copies them from ffmpeg_dir)"))
    want = [f"{fam.replace(' ', '')}-{w}.ttf" for fam, ws in FONTS.items() for w in ws] + alias_names()
    have = {p.name for p in fonts_dir(c).glob("*.ttf")} if fonts_dir(c).is_dir() else set()
    miss = [f for f in want if f not in have]
    parts.append(_part("fonts", not miss, f"{len(want) - len(miss)}/{len(want)} faces (kit + fallbacks)", "sh bin/studio fframes fonts"))
    code = 0 if all(p["ok"] for p in parts) else 4
    if code == 0 and probe_gpu:
        try:
            g = probe()
            parts.append(_part("gpu", True, f"{g['gpu']} ({g['type']}, Vulkan {g.get('vulkan', '?')})"))
        except FFError as e:
            parts.append(_part("gpu", False, e.message, "an NVIDIA (or other) GPU with its Windows Vulkan driver"))
            code = e.exit
    # the build tools: needed only for `fframes build`, listed for the owner (not asked of Windows in tests)
    if not fake:
        parts.extend(_build_parts(c, needed=not fresh))
        if any(not p["ok"] and p.get("needed") for p in parts):
            code = code or 4
    return {"parts": parts, "usable": code == 0, "exit": code,
            "program": {"kind": pr["kind"], "exe": to_win(pr["exe"]), "version": pr["version"]} if pr else None}


# ------------------------------------------------------------------ the default of new films (specs/083 R5)
CHECK_TTL = 600                                          # seconds a check result is reused for a new film


def check_path() -> Path:
    return conf_path().parent / "fframes-check.json"


def _check_key() -> list:
    """What a cached check depends on: the config file and the app's bundle.json (their mtimes)."""
    out = []
    for p in (conf_path(),):
        out.append(p.stat().st_mtime if p.is_file() else 0)
    try:
        out.append((win_dir() / "bundle.json").stat().st_mtime)
    except (OSError, FFError):
        out.append(0)
    return out


def _first_fail(st: dict) -> tuple:
    bad = next((p for p in st["parts"] if not p["ok"] and p.get("needed", True)), None)
    return (f"{bad['name']}: {bad['info']}", bad["fix"]) if bad else ("not usable", "sh bin/studio fframes status")


def write_check(st: dict) -> dict:
    gpu = next((p["info"].split(" (")[0] for p in st["parts"] if p["name"] == "gpu" and p["ok"]), None)
    why, fix = (None, None) if st["usable"] else _first_fail(st)
    r = {"at": time.time(), "key": _check_key(), "ok": st["usable"], "gpu": gpu, "why": why, "fix": fix,
         "program": (st.get("program") or {}).get("kind")}
    try:
        check_path().parent.mkdir(parents=True, exist_ok=True)
        check_path().write_text(json.dumps(r) + "\n", encoding="utf-8")
    except OSError:
        pass
    return r


def default(cache: bool = True) -> dict:
    """The renderer a new Remotion film gets on this machine: {"renderer", "reason", "gpu"}. Never raises.
    A team server (online mode with container jobs) and machines that are not Windows + WSL get Remotion without
    probing anything. The desktop app also runs in online mode, with RUNNER=local: it is checked like the CLI."""
    if os.environ.get("STUDIO_MODE") == "online" and os.environ.get("RUNNER") != "local":   # the desktop app is local
        return {"renderer": "remotion", "reason": "team server: jobs run without the Windows GPU", "gpu": None}
    if not available():
        return {"renderer": "remotion", "reason": "the fast path runs only on Windows + WSL", "gpu": None}
    try:
        r = None
        if cache:
            try:
                r = json.loads(check_path().read_text(encoding="utf-8"))
                if time.time() - r["at"] > CHECK_TTL or r.get("key") != _check_key():
                    r = None
            except (OSError, ValueError, KeyError):
                r = None
        r = r or write_check(status())
    except Exception as e:                               # noqa: BLE001 - a film is still made, on Remotion
        return {"renderer": "remotion", "reason": f"the fast path check failed: {e}", "gpu": None}
    if r["ok"]:
        return {"renderer": "fframes", "reason": None, "gpu": r.get("gpu")}
    return {"renderer": "remotion", "reason": f"{r['why']} → {r['fix']}", "gpu": None}


def peek() -> dict:
    """The last check as default() would answer it, without probing (None when never checked or the key changed);
    fresh is False when it is older than CHECK_TTL. For pages that must not wait (the app's /me)."""
    try:
        r = json.loads(check_path().read_text(encoding="utf-8"))
        if r.get("key") != _check_key():
            return None
    except (OSError, ValueError):
        return None
    out = ({"renderer": "fframes", "reason": None, "gpu": r.get("gpu")} if r.get("ok")
           else {"renderer": "remotion", "reason": f"{r.get('why')} → {r.get('fix')}", "gpu": None})
    return {**out, "fresh": time.time() - r.get("at", 0) <= CHECK_TTL}


def _build_parts(c: dict, needed: bool) -> list:
    out = []
    ff = c.get("ffmpeg_dir")
    ok = bool(ff) and all((to_wsl(ff) / "bin" / d).is_file() for d in DLLS)
    out.append({**_part("ffmpeg_dir", ok, ff or "not set", FFMPEG_HINT), "needed": needed})
    prof = (_cmd("echo %USERPROFILE%").stdout or "").strip()
    cargo = to_wsl(prof) / ".cargo" / "bin" / "cargo.exe" if prof and "%" not in prof else None
    out.append({**_part("cargo", bool(cargo and cargo.is_file()), "Rust on Windows", "winget install Rustlang.Rustup"),
                "needed": needed})
    vs = Path("/mnt/c/Program Files (x86)/Microsoft Visual Studio/2022/BuildTools/VC/Tools/MSVC")
    out.append({**_part("msvc", vs.is_dir() and any(vs.iterdir()), "C++ Build Tools",
                        'winget install Microsoft.VisualStudio.2022.BuildTools --override "--wait --passive --add '
                        'Microsoft.VisualStudio.Workload.VCTools --includeRecommended"'), "needed": needed})
    lib = c.get("libclang") or "C:\\Program Files\\LLVM\\bin"
    out.append({**_part("llvm", (to_wsl(lib) / "libclang.dll").is_file(), lib, "winget install LLVM.LLVM"),
                "needed": needed})
    return out


# ------------------------------------------------------------------ build, fonts
def busy() -> dict:
    """The live holder of <win_dir>\\lock ({film, who, token, pid, at}) or None: a program drawing on the GPU now."""
    try:
        cur = _live(win_dir() / "lock")
    except FFError:
        return None
    return cur if cur and cur.get("token") not in _MINE and (cur.get("token") or cur.get("pid") != os.getpid()) else None


def build(say=print) -> dict:
    c = load_conf()
    b = busy()
    if b:                                            # Windows will not replace an .exe that is running
        raise FFError("busy", f"a fast-path render is running ({b.get('film')}): build when it is done")
    st = {p["name"]: p for p in _build_parts(c, needed=True)}
    miss = [p for p in st.values() if not p["ok"]]
    if miss:
        raise FFError("deps", "missing for the build: " + "; ".join(f"{p['name']}: {p['fix']}" for p in miss))
    wd = win_dir(c)
    src = wd / "src"
    (src / "src").mkdir(parents=True, exist_ok=True)
    for f in ("Cargo.toml", "Cargo.lock"):
        if (HERE / f).is_file():
            shutil.copy2(HERE / f, src / f)
    for f in (HERE / "src").glob("*.rs"):
        shutil.copy2(f, src / "src" / f.name)
    ff, lib = c["ffmpeg_dir"], c.get("libclang") or "C:\\Program Files\\LLVM\\bin"
    bat = src / "build.bat"
    # the proc-macro of fframes links FFmpeg: its DLLs must be on PATH while compiling (research R9)
    bat.write_text("@echo off\r\n"
                   f"set FFMPEG_DIR={ff}\r\nset LIBCLANG_PATH={lib}\r\n"
                   f"set PATH={ff}\\bin;%USERPROFILE%\\.cargo\\bin;%PATH%\r\n"
                   f'cd /d "{to_win(src)}"\r\ncargo build --release --message-format short\r\n', encoding="utf-8")
    t0 = time.time()
    say(f"building studio-ff (fframes {VERSION}) in {to_win(src)} …")
    r = _cmd([to_win(bat)], timeout=3600)
    if r.returncode:
        tail = "\n".join([x for x in (r.stdout + r.stderr).splitlines() if "error" in x][-8:]) or r.stderr[-800:]
        raise FFError("check", f"cargo build failed:\n{tail}")
    (wd / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copy2(src / "target" / "release" / "studio-ff.exe", wd / "bin" / "studio-ff.exe")
    for d in DLLS:
        shutil.copy2(to_wsl(ff) / "bin" / d, wd / "bin" / d)
    if (src / "Cargo.lock").is_file():                        # the lock is kept in the repo (pinned build)
        shutil.copy2(src / "Cargo.lock", HERE / "Cargo.lock")
    c["built"] = {"version": VERSION, "src_hash": src_hash(), "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    save_conf(c)
    say(f"✓ studio-ff built in {time.time() - t0:.0f} s → {to_win(wd / 'bin' / 'studio-ff.exe')}")
    return c["built"]


def fonts(say=print) -> list:
    d = fonts_dir()
    d.mkdir(parents=True, exist_ok=True)
    got = []
    for fam, weights in FONTS.items():
        url = ("https://fonts.googleapis.com/css2?family=" + fam.replace(" ", "+") + ":wght@"
               + ";".join(str(w) for w in weights))
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/4.0"})
        css = urllib.request.urlopen(req, timeout=30).read().decode()
        blocks = re.findall(r"font-weight:\s*(\d+);[^}]*?url\((https://[^)]+\.ttf)\)", css, re.S)
        for w, u in blocks:
            out = d / f"{fam.replace(' ', '')}-{w}.ttf"
            if not out.is_file():
                urllib.request.urlretrieve(u, out)
            got.append(out.name)
    for fam, generic in GENERIC.items():                       # the faces Chrome falls back to, renamed
        for bold in (False, True):
            src = _fc_match(generic, bold)
            out = d / _alias_name(fam, bold)
            out.write_bytes(rename_font(src.read_bytes(), fam, "Bold" if bold else "Regular"))
            got.append(out.name)
    say(f"✓ {len(got)} font files in {to_win(d)} (kit faces OFL; fallbacks = this machine's {', '.join(GENERIC.values())})")
    return got


def _alias_name(fam: str, bold: bool) -> str:
    return f"fallback-{fam.replace(' ', '')}-{'700' if bold else '400'}.ttf"


def alias_names() -> list:
    return [_alias_name(f, b) for f in GENERIC for b in (False, True)]


def _fc_match(generic: str, bold: bool) -> Path:
    r = subprocess.run(["fc-match", "-f", "%{file}", f"{generic}:weight={'bold' if bold else 'regular'}"],
                       capture_output=True, text=True)
    p = Path(r.stdout.strip())
    if r.returncode or not p.suffix.lower() == ".ttf" or not p.is_file():
        raise FFError("deps", f"fontconfig gives no TrueType face for {generic} (fc-match): {r.stdout or r.stderr}")
    return p


def rename_font(data: bytes, family: str, sub: str) -> bytes:
    """The TrueType font `data` with a new name table (family, subfamily, full and PostScript names; Windows Unicode
    en-US): the old name table is left in place unreferenced and the new one appended (no font library needed)."""
    import struct
    if data[:4] not in (b"\x00\x01\x00\x00", b"true"):
        raise FFError("bad", "not a TrueType font")
    n = struct.unpack(">H", data[4:6])[0]
    recs = {}
    for i in range(n):
        tag, chk, off, ln = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
        recs[tag] = (i, off, ln)
    if b"name" not in recs:
        raise FFError("bad", "font has no name table")
    names = [(1, family), (2, sub), (4, f"{family} {sub}" if sub != "Regular" else family),
             (6, (family + "-" + sub).replace(" ", ""))]
    store, rows = b"", b""
    for nid, text in names:
        t = text.encode("utf-16-be")
        rows += struct.pack(">HHHHHH", 3, 1, 0x409, nid, len(t), len(store))
        store += t
    table = struct.pack(">HHH", 0, len(names), 6 + 12 * len(names)) + rows + store
    out = bytearray(data)
    out += b"\0" * (-len(out) % 4)
    off = len(out)
    out += table + b"\0" * (-len(table) % 4)
    i = recs[b"name"][0]
    chk = sum(struct.unpack(f">{(len(table) + 3) // 4}I", table + b"\0" * (-len(table) % 4))) & 0xFFFFFFFF
    struct.pack_into(">4sIII", out, 12 + 16 * i, b"name", chk, off, len(table))
    return bytes(out)


# ------------------------------------------------------------------ lock (one program on the GPU at a time)
LOCK_WAIT = 600                                          # seconds a render waits for the one before it (specs/084)
HOLDER = "STUDIO_FF_HOLDER"                              # the token of the lock this process works under
BEAT_S, DEAD_S = 5, 30                                   # a holder or a waiter touches its file; silent for DEAD_S: it is gone
YIELD_S = 60                                             # a long run gives the GPU to a waiter after this long (specs/087)
_MINE = {}                                               # token → the stop event of its heartbeat


def wait_s() -> float:
    """How long a render waits for its turn: a job of the app has no limit, its page says what it waits for (specs/087)."""
    return float("inf") if _who() == "app" else LOCK_WAIT


def _who() -> str:
    return "app" if os.environ.get("STUDIO_JOB") or os.environ.get("STUDIO_GPU_WHO") == "app" else "chat"


def _space() -> str:
    """The pid namespace: a pid of another Linux on this machine, or of a sandbox, says nothing here."""
    try:
        return f"{Path('/proc/sys/kernel/random/boot_id').read_text().strip()}:{os.readlink('/proc/self/ns/pid')}"
    except OSError:
        return ""


def _live(p: Path):
    """The lock or ticket in `p` when its process still lives, else None."""
    try:
        cur, age = json.loads(p.read_text()), time.time() - p.stat().st_mtime
    except (OSError, ValueError):
        return None
    if not isinstance(cur, dict):
        return None
    if not cur.get("token"):                             # written by a version before specs/087: the pid is all it has
        return cur if cur.get("pid") and Path(f"/proc/{cur['pid']}").exists() else None
    if cur.get("space") and cur["space"] == _space():     # we see that process ourselves: how old the file is says nothing
        born = _born(cur.get("pid"))
        return cur if born and cur.get("born") in (None, born) else None
    return cur if age < DEAD_S else None


def _born(pid):
    """When this process started: a pid used again is another process. None when there is none."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def _row(film: str, token: str) -> str:
    return json.dumps({"film": film, "who": _who(), "token": token, "pid": os.getpid(), "born": _born(os.getpid()),
                       "space": _space(), "at": time.strftime("%Y-%m-%dT%H:%M:%S")})


def waiting(token: str = None) -> list:
    """The live waiters for the GPU, first come first (without the one of `token`)."""
    try:
        rows = sorted((win_dir() / "queue").glob("*.json"))
    except (OSError, FFError):
        return []
    out = []
    for p in rows:
        cur = _live(p)
        if cur is None:
            p.unlink(missing_ok=True)
        elif cur.get("token") != token:
            out.append({**cur, "file": p.name})
    return out


def _beat(p: Path, token: str) -> None:
    stop = _MINE[token] = threading.Event()

    def run():
        while not stop.wait(BEAT_S):
            try:
                if json.loads(p.read_text()).get("token") != token:
                    return
                os.utime(p)
            except FileNotFoundError:
                return
            except (OSError, ValueError):                 # a drive that did not answer once: the next beat tries again
                continue
    threading.Thread(target=run, daemon=True, name="gpu-lock").start()


def _age(p: Path) -> float:
    try:
        return time.time() - p.stat().st_mtime
    except OSError:
        return float("inf")


def _sweep(p: Path) -> None:
    """Remove a dead lock. One process at a time does it: with two, the slower one could remove the new lock of the faster."""
    if not p.exists():
        return
    guard = p.with_name("lock.sweep")
    try:
        os.close(os.open(guard, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        if DEAD_S < _age(guard) < float("inf"):                      # whoever swept was stopped in the middle
            guard.unlink(missing_ok=True)
        return
    try:
        if _live(p):
            return
        try:
            other = json.loads(p.read_text()).get("space") != _space()
        except (OSError, ValueError, AttributeError):
            other = False
        if other:                                         # after the computer slept every beat looks old: let it beat once more
            was = _age(p)
            time.sleep(BEAT_S + 1)
            if _age(p) < was:
                return
        p.unlink(missing_ok=True)
    finally:
        guard.unlink(missing_ok=True)


def _take(p: Path, film: str, token: str) -> bool:
    """Make the lock file, if nobody holds it. It appears whole (a link to a written file): a lock seen empty for a moment
    looked dead to the next one, and two held the GPU."""
    if _live(p):
        return False
    if p.exists():
        try:
            json.loads(p.read_text())
        except ValueError:
            if _age(p) < 2:                               # a version before this one is writing it
                return False
        except OSError:
            return False
        _sweep(p)
    tmp = p.with_name(f"lock.{token}")
    try:
        tmp.write_text(_row(film, token))
        os.link(tmp, p)
        return True
    except FileExistsError:
        return False
    finally:
        tmp.unlink(missing_ok=True)


def lock(film: str, wait: float = 0, say=None, on_wait=None) -> Path:
    """Take <win_dir>\\lock for this process, waiting up to `wait` seconds for a live holder (FR-006); who came first
    goes first. None when the holder is the process that started this one (a step that draws, then calls `remotion
    frames`): its lock covers us. on_wait({film, who, ahead}) runs while it waits."""
    p = win_dir() / "lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = _live(p)
    if cur and cur.get("token") and cur["token"] == os.environ.get(HOLDER):
        return None
    if cur and (cur.get("token") in _MINE or not cur.get("token") and cur.get("pid") == os.getpid()):      # our own, left by an error
        unlock(p)
    token, end, told = uuid.uuid4().hex[:12], time.time() + wait, False
    ticket = p.parent / "queue" / f"{time.time_ns():020d}-{token}.json"
    try:
        while True:
            ahead = [x for x in waiting(token) if x["file"] < ticket.name]
            if not ahead and _take(p, film, token):
                _beat(p, token)
                os.environ[HOLDER] = token
                return p
            b = _live(p) or (ahead[0] if ahead else {})
            if time.time() >= end:
                raise FFError("busy", f"a fast-path render is running ({b.get('film')})"
                              + (f": still busy after {wait / 60:.0f} min, run this again later" if wait else ""))
            if ticket.exists():
                os.utime(ticket)
            else:
                ticket.parent.mkdir(exist_ok=True)
                tmp = ticket.with_suffix(".tmp")
                tmp.write_text(_row(film, token))
                os.replace(tmp, ticket)
            if say and not told:
                say(f"waiting: a fast-path render is running ({b.get('film')})")
                told = True
            if on_wait:
                on_wait({"film": b.get("film"), "who": b.get("who"), "ahead": len(ahead) + 1})
            time.sleep(min(1.0, max(0.05, end - time.time())))
    finally:
        ticket.unlink(missing_ok=True)


def unlock(p: Path) -> None:
    try:
        cur = json.loads(p.read_text())
        if cur.get("token") in _MINE or not cur.get("token") and cur.get("pid") == os.getpid():
            p.unlink()
            stop = _MINE.pop(cur.get("token"), None)
            if stop:
                stop.set()
            os.environ.pop(HOLDER, None)
    except (OSError, ValueError):
        pass


# ------------------------------------------------------------------ CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sh bin/studio fframes")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("status"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("config")
    p.add_argument("--ffmpeg"); p.add_argument("--libclang"); p.add_argument("--win-dir")
    p.add_argument("--bin", help="your own studio-ff.exe (or its folder); '' to use the app's or fframes build's")
    sub.add_parser("build")
    sub.add_parser("fonts")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "status":
            st = status()
            write_check(st)
            if a.json:
                print(json.dumps(st, ensure_ascii=False))
            else:
                for p in st["parts"]:
                    mark = "✓" if p["ok"] else ("✗" if p.get("needed", True) else "·")
                    print(f"{mark} {p['name']:<10} {p['info']}" + ("" if p["ok"] else f"  → {p['fix']}"))
                print("✓ the fast path is usable: new Remotion films use it" if st["usable"]
                      else "✗ the fast path is not usable yet: new Remotion films use Remotion")
            return st["exit"]
        if a.cmd == "config":
            c = load_conf()
            if a.ffmpeg:
                c["ffmpeg_dir"] = a.ffmpeg
            if a.libclang:
                c["libclang"] = a.libclang
            if a.win_dir:
                c["win_dir"] = a.win_dir
            if a.bin is not None:
                if a.bin:
                    c["bin"] = a.bin
                else:
                    c.pop("bin", None)
            save_conf(c)
            print(json.dumps({k: v for k, v in c.items() if k != "built"}, indent=1))
            return 0
        if a.cmd == "build":
            build()
            return 0
        if a.cmd == "fonts":
            fonts()
            return 0
    except FFError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit
    return 2


if __name__ == "__main__":
    sys.exit(main())
