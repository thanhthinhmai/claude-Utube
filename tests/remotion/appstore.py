"""Helpers for specs/067 US3: a fake desktop app store and a fake `wsl.exe` (never the real ClaudeUtube distro).

The fake wsl.exe answers `-l -q` in UTF-16LE like the real one and runs `-d ClaudeUtube -u studio -- cmd…` locally
with HOME set to a fake home holding `.local/share/claude-utube/accounts/<owner>/films/<film>/`."""
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLI = ROOT / "tools" / "filmcheck" / "cli.py"
sys.path.insert(0, str(ROOT / "tools"))

FAKE_WSL = r'''#!/bin/sh
echo "$*" >> "$FAKE_WSL_LOG"
if [ "$1" = "-l" ]; then cat "$FAKE_WSL_LIST"; exit 0; fi
# the real wsl.exe joins the words after "--" into one line for the login shell, so "$1" in sh -c is lost;
# only --exec passes them as they are (found on the real store, 2026-12-15)
[ "$1" = "-d" ] && [ "$2" = "ClaudeUtube" ] && [ "$3" = "-u" ] && [ "$4" = "studio" ] && [ "$5" = "--exec" ] || exit 9
shift 5
HOME="$FAKE_WSL_HOME" exec "$@"
'''


def fake_wsl(base: Path, distros=("Ubuntu", "ClaudeUtube")) -> dict:
    """A fake wsl.exe in base/bin and the env that makes the studio use it (and nothing else)."""
    b = base / "bin"
    b.mkdir(parents=True, exist_ok=True)
    exe = b / "wsl.exe"
    exe.write_text(FAKE_WSL)
    exe.chmod(exe.stat().st_mode | stat.S_IEXEC)
    lst = base / "wsl-list.bin"
    lst.write_bytes("".join(f"{d}\r\n" for d in distros).encode("utf-16-le"))
    home = base / "wslhome"
    home.mkdir(exist_ok=True)
    return {"STUDIO_WSL_EXE": str(exe), "PATH": f"{b}{os.pathsep}{os.environ.get('PATH', '')}",
            "FAKE_WSL_HOME": str(home), "FAKE_WSL_LIST": str(lst), "FAKE_WSL_LOG": str(base / "wsl.log")}


def write_tree(d: Path, files: dict) -> Path:
    for rel, data in files.items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data if isinstance(data, bytes) else data.encode())
    return d


def app_store(home: Path, name: str, files: dict, owner="u-owner") -> Path:
    """The app owner's copy of a film inside the fake WSL home."""
    d = home / ".local" / "share" / "claude-utube" / "accounts" / owner / "films" / name
    d.mkdir(parents=True, exist_ok=True)
    return write_tree(d, files)


def project_film(base: Path, name: str, files: dict, slug=None) -> Path:
    d = base / "films" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": slug or name, "fps": 30}))
    return write_tree(d, files)


def notes(*items) -> str:
    """shot-notes.json with (shot, id, done, updated) notes."""
    doc = {"version": 1, "shots": {}}
    for sid, nid, done, updated in items:
        doc["shots"].setdefault(sid, {"status": "fixed" if done else "fix", "notes": []})["notes"].append(
            {"id": nid, "at": None, "text": f"fix {sid}", "images": [], "done": done, "by": "local",
             "created": updated, "updated": updated})
    return json.dumps(doc)


def snapshot(d: Path) -> dict:
    """{relpath: md5} of every file under d (hidden ones too): proof that nothing changed."""
    return {p.relative_to(d).as_posix(): hashlib.md5(p.read_bytes()).hexdigest()
            for p in sorted(d.rglob("*")) if p.is_file()}


def studio(base: Path, env: dict, *args) -> subprocess.CompletedProcess:
    e = {**os.environ, **env, "STUDIO_ROOT": str(base)}
    return subprocess.run([sys.executable, str(CLI), *args], env=e, capture_output=True, text=True, cwd=str(base))
