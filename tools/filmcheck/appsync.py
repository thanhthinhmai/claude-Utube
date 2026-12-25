"""Guarded push and pull of a film between the project and the desktop app's store (specs/067 US3, research R8).

On 2026-12-14 a hand copy to the app overwrote five fixes an app "Fix with Claude" job had made in the app's copy.
`film push` now looks at the app copy first and refuses when it holds code, video or notes the project has not
pulled; `film pull` brings them into the project (keeping the project's own files as backups).

The store is found in this order: (1) --dir, (2) the app running for this project (`app_film`), (3) the app's own
WSL distribution (`wsl.exe -l -q` lists ClaudeUtube): `wsl.exe -d ClaudeUtube -u studio --exec sh -c …`, the newest
`$HOME/.local/share/claude-utube/accounts/*/films/<film>`. Every store operation is a small `sh` script, run
locally or through wsl.exe, so both kinds of store behave the same; files go in as a tar stream into a staging
folder inside the film, then each is renamed into place (a new file: hard links of the old one are untouched).

Sync record `.sync.json` in the app copy: {"at", "by": "push"|"pull", "files": {relpath: md5}} over episode/**,
public/**, blender/**, shot-notes.json, shots.json and <film>.mp4 (data-model.md)."""
import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

DISTRO = "ClaudeUtube"          # desktop/core.js DISTRO
WSL_USER = "studio"
RECORD = ".sync.json"
NOTES = "shot-notes.json"
CODE_DIRS = ("episode", "public", "blender")
SKIP_PARTS = ("out", "node_modules", "__pycache__")
PLATES = "public/plates/"        # Blender pictures: old ones leave the app copy with a push (specs/085)


class SyncError(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _when(s):
    try:
        t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except (TypeError, ValueError):
        return None


def synced(rel: str, name: str) -> bool:
    """A file push/pull looks at: code and sound layers, the notes book, the shot marks, the video. Never the job's
    leftovers (.rm, .job*), out/, locks, temp files, hidden files or the record itself."""
    parts = rel.split("/")
    if any(p.startswith(".") for p in parts) or any(p in SKIP_PARTS for p in parts):
        return False
    if rel.endswith((".lock", ".tmp")):
        return False
    if len(parts) == 1:
        return rel in (NOTES, "shots.json", f"{name}.mp4")
    return parts[0] in CODE_DIRS


def is_code(rel: str) -> bool:
    return rel.split("/")[0] in CODE_DIRS


def md5_file(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


# ---------- the store ----------
LIST_SH = r'''cd "$1" || exit 3
{ for d in episode public blender; do [ -d "$d" ] && find "$d" -type f; done
  for f in shot-notes.json shots.json "$2.mp4"; do [ -f "$f" ] && echo "$f"; done; } | while IFS= read -r f; do md5sum "$f"; done'''
PUT_SH = r'''set -e
cd "$1"
s=".sync-in.$$"
rm -rf "$s"; mkdir "$s"
tar -C "$s" -xf -
if [ -n "${2:-}" ] && [ -f "$2.mp4" ]; then
  rm -f "$2.prev.mp4" shots.prev.json
  mv "$2.mp4" "$2.prev.mp4"
  if [ -f shots.json ]; then mv shots.json shots.prev.json; fi
  rm -rf .shots/thumbs
fi
(cd "$s" && find . -type f) | while IFS= read -r f; do
  f=${f#./}; mkdir -p "$(dirname "$f")"; mv -f "$s/$f" "$f"
done
rm -rf "$s"'''
DROP_SH = r'''cd "$1" || exit 3
while IFS= read -r f; do rm -f "./$f"; rmdir "$(dirname "./$f")" 2>/dev/null || :; done'''
FIND_SH = r'''ls -dt "$HOME"/.local/share/claude-utube/accounts/*/films/"$1" 2>/dev/null | head -n 1 | grep . ||
ls -dt "$HOME"/.local/share/claude-utube/jobs/*/films/"$1" 2>/dev/null | head -n 1'''
JOBS = "/jobs/"                 # a film still being made lives in its job's folder until it is finished (specs/085)


def wsl_exe() -> str:
    return os.environ.get("STUDIO_WSL_EXE") or shutil.which("wsl.exe") or ""


class Store:
    """The app's copy of one film: a folder, reached by `sh` on this machine or through wsl.exe."""

    def __init__(self, path: str, name: str, prefix=(), where: str = "local"):
        self.path, self.name, self.prefix, self.where = str(path), name, list(prefix), where

    def label(self) -> str:
        return self.path if self.where == "local" else f"{self.where}:{self.path}"

    def in_job(self) -> bool:
        return JOBS in self.path and self.path.rstrip("/").endswith(f"/films/{self.name}") and "/accounts/" not in self.path

    def _argv(self, script: str, *args) -> list:
        return [*self.prefix, "sh", "-c", script, "sh", self.path, *args]

    def _run(self, script: str, *args, stdin=None, stdout=subprocess.PIPE, check=True):
        cwd = "/mnt/c" if self.prefix and os.path.isdir("/mnt/c") else None
        r = subprocess.run(self._argv(script, *args), stdin=stdin, stdout=stdout, stderr=subprocess.PIPE, cwd=cwd)
        if check and r.returncode != 0:
            raise SyncError(2, f"store command failed ({self.label()}): {r.stderr.decode(errors='replace').strip()[:300]}")
        return r

    def md5s(self) -> dict:
        out = {}
        for line in self._run(LIST_SH, self.name).stdout.decode("utf-8", "replace").splitlines():
            h, _, rel = line.partition("  ")
            rel = rel[2:] if rel.startswith("./") else rel
            if h.startswith("\\"):
                h = h[1:]
            if rel and synced(rel, self.name):
                out[rel] = h
        return out

    def read(self, rel: str):
        r = self._run('cd "$1" && [ -f "$2" ] && cat "$2"', rel, check=False)
        return r.stdout if r.returncode == 0 else None

    def fetch(self, rel: str, dest: Path) -> None:
        """Stream one file of the store to dest (via a temp file + rename: a new file, hard links untouched)."""
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_name(f".{dest.name}.{os.getpid()}.pull.tmp")
        try:
            with open(tmp, "wb") as f:
                self._run('cd "$1" && cat "$2"', rel, stdout=f)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)

    def put(self, files: dict, rotate: bool = False) -> None:
        """files {relpath in the store: local path or bytes}: one tar stream into a staging folder, then rename.
        rotate: once everything arrived, keep the current video + shots.json as the previous pair (one kept)."""
        if not files:
            return
        p = subprocess.Popen(self._argv(PUT_SH, self.name if rotate else ""), stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                             cwd="/mnt/c" if self.prefix and os.path.isdir("/mnt/c") else None)
        try:
            with tarfile.open(fileobj=p.stdin, mode="w|") as tf:
                for rel, src in files.items():
                    if isinstance(src, (bytes, bytearray)):
                        ti = tarfile.TarInfo(rel)
                        ti.size, ti.mode, ti.mtime = len(src), 0o644, int(dt.datetime.now().timestamp())
                        tf.addfile(ti, io.BytesIO(src))
                    else:
                        ti = tf.gettarinfo(str(src), arcname=rel)
                        ti.uid = ti.gid = 0
                        ti.uname = ti.gname = ""
                        with open(src, "rb") as fh:
                            tf.addfile(ti, fh)
            p.stdin.close()
        except BrokenPipeError:
            pass
        err = p.stderr.read()
        p.stderr.close()
        if p.wait() != 0:
            raise SyncError(2, f"copy into the store failed ({self.label()}): {err.decode(errors='replace').strip()[:300]}")

    def drop(self, rels: list) -> None:
        if rels:
            with tempfile.TemporaryFile() as f:
                f.write("".join(f"{r}\n" for r in rels).encode())
                f.seek(0)
                self._run(DROP_SH, stdin=f)

    def record(self):
        b = self.read(RECORD)
        try:
            doc = json.loads(b) if b else None
        except ValueError:
            doc = None
        return doc if isinstance(doc, dict) and isinstance(doc.get("files"), dict) else None


def _wsl_distros(exe: str) -> list:
    try:
        r = subprocess.run([exe, "-l", "-q"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=30,
                           cwd="/mnt/c" if os.path.isdir("/mnt/c") else None)
    except (OSError, subprocess.SubprocessError):
        return []
    raw = r.stdout
    text = raw.decode("utf-16-le", "replace") if b"\x00" in raw else raw.decode("utf-8", "replace")
    return [x.strip().strip("﻿\x00") for x in text.splitlines() if x.strip().strip("﻿\x00")]


def find_store(name: str, given_dir=None, app_film=None) -> Store:
    """--dir, else the app running for this project, else the app's own WSL distribution. SyncError 2 when none."""
    if given_dir:
        d = Path(given_dir).expanduser().resolve()
        if not d.is_dir():
            raise SyncError(2, f"app film folder not found: {d}")
        return Store(d, name)
    local = app_film(name) if app_film else None
    if local:
        return Store(Path(local), name)
    exe = wsl_exe()
    if exe and DISTRO in _wsl_distros(exe):
        prefix = [exe, "-d", DISTRO, "-u", WSL_USER, "--exec"]
        r = subprocess.run([*prefix, "sh", "-c", FIND_SH, "sh", name], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           cwd="/mnt/c" if os.path.isdir("/mnt/c") else None)
        path = r.stdout.decode("utf-8", "replace").strip()
        if r.returncode == 0 and path.rstrip("/").endswith("/films/" + name):     # never films/ itself
            return Store(path, name, prefix, where=DISTRO)
        raise SyncError(2, f"the app ({DISTRO}) has no film {name}")
    raise SyncError(2, f"no app store found for {name}: give --dir, or start the app")


# ---------- the project side ----------
def project_slug(film: Path) -> str:
    try:
        s = json.loads((film / "film.json").read_text(encoding="utf-8")).get("slug")
        if isinstance(s, str) and s:
            return s
    except (OSError, ValueError):
        pass
    return film.name


def project_video(film: Path) -> Path:
    return film / "out" / f"{project_slug(film)}-final.mp4"


def project_code(film: Path, name: str) -> dict:
    """{relpath: local path} of the project's code and sound layers (episode/**, public/**, blender/**)."""
    out = {}
    for top in CODE_DIRS:
        base = film / top
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if p.is_file():
                rel = p.relative_to(film).as_posix()
                if synced(rel, name):
                    out[rel] = p
    return out


def _notes_after(raw, since) -> list:
    """Notes written, fixed or changed in the app after `since` (None: every fixed note, for the first push)."""
    try:
        doc = json.loads(raw) if raw else {}
    except ValueError:
        return []
    out = []
    for sid, sh in (doc.get("shots") or {}).items():
        for n in (sh or {}).get("notes", []) if isinstance(sh, dict) else []:
            t = _when(n.get("updated") or n.get("created"))
            if (since is None and n.get("done")) or (since is not None and t and t > since):
                out.append({"shot": sid, "id": n.get("id"), "done": bool(n.get("done")), "by": n.get("by"),
                            "updated": n.get("updated"), "text": (n.get("text") or "")[:80]})
    return out


def app_changes(film: Path, store: Store, app: dict = None) -> dict:
    """What the app copy holds that the project has not pulled.
    With a record: files whose app md5 differs from the record (and from the project), notes newer than it.
    Without one (first push): app code files that differ from the project's (the 2026-12-14 case)."""
    name = store.name
    app = store.md5s() if app is None else app
    rec = store.record()
    proj = {rel: md5_file(p) for rel, p in project_code(film, name).items()}
    vid = project_video(film)
    files = []
    if rec:
        base = rec["files"]
        for rel in sorted(set(app) | {r for r in base if synced(r, name)}):
            if rel == NOTES or app.get(rel) == base.get(rel):
                continue
            if is_code(rel) and app.get(rel) is not None and app.get(rel) == proj.get(rel):
                continue                                  # the project already has the app's version
            if rel == f"{name}.mp4" and vid.is_file() and app.get(rel) == md5_file(vid):
                continue
            if rel == "shots.json":
                continue                                  # follows the video
            files.append({"file": rel, "app": "deleted" if rel not in app else ("new" if rel not in base else "changed")})
        notes = _notes_after(store.read(NOTES), _when(rec.get("at"))) if app.get(NOTES) != base.get(NOTES) else []
    else:
        for rel in sorted(r for r in app if r.startswith(("episode/", "blender/"))):
            if app[rel] != proj.get(rel):
                files.append({"file": rel, "app": "differs" if rel in proj else "only in app"})
        notes = _notes_after(store.read(NOTES), None) if files else []
    return {"files": files, "notes": notes, "record": rec, "app": app}


def _write_record(store: Store, by: str, app: dict = None) -> dict:
    rec = {"at": now_iso(), "by": by, "files": store.md5s() if app is None else app}
    store.put({RECORD: (json.dumps(rec, ensure_ascii=False, indent=1) + "\n").encode()})
    return rec


def pull(film: Path, store: Store, stamp: str = None, force: bool = False) -> dict:
    """Bring the app's changed code files into the project (project versions to .pulled/<time>/) and the app's video
    as out/<slug>-final.mp4 (the old one moved aside, never written through). Writes the record.
    With a record, a file changed on both sides since it is a conflict: nothing is pulled (SyncError 1, .changes)
    unless force (the project's version is still kept in .pulled/)."""
    name = store.name
    film = Path(film)
    app = store.md5s()
    rec = store.record()
    proj = {rel: md5_file(p) for rel, p in project_code(film, name).items()}
    if rec and not force:
        base = rec["files"]
        both = [rel for rel, h in sorted(app.items()) if is_code(rel) and rel in proj and proj[rel] != h
                and base.get(rel) != h and proj[rel] != base.get(rel)]
        if both:
            e = SyncError(1, "changed in both the app and the project since the last sync: " + ", ".join(both))
            e.changes = {"files": [{"file": r, "app": "both changed"} for r in both], "notes": []}
            raise e
    stamp = stamp or dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = film / ".pulled" / stamp
    got, kept = [], []
    for rel, h in sorted(app.items()):
        if not is_code(rel) or proj.get(rel) == h:
            continue
        if rec and rec["files"].get(rel) == h:
            continue                                      # unchanged on the app side: the project's newer version wins
        dest = film / rel
        if dest.is_file():
            (bak / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, bak / rel)
            kept.append(rel)
        store.fetch(rel, dest)
        got.append(rel)
    video = None
    vrel = f"{name}.mp4"
    vid = project_video(film)
    app_video_moved = not (rec and rec["files"].get(vrel) == app.get(vrel))   # no record: cannot tell, take the app's
    if vrel in app and app_video_moved and not (vid.is_file() and md5_file(vid) == app[vrel]):
        if vid.is_file():
            (bak / "out").mkdir(parents=True, exist_ok=True)
            os.replace(vid, bak / "out" / vid.name)       # detach: a hard link of the old master stays as it was
            kept.append(f"out/{vid.name}")
        store.fetch(vrel, vid)
        if md5_file(vid) != app[vrel]:
            raise SyncError(4, f"pulled video differs from the app's: {vid}")
        video = str(vid)
    rec = _write_record(store, "pull", app)
    return {"store": store.label(), "files": got, "backups": str(bak) if kept else None, "kept": kept,
            "video": video, "record": rec["at"]}


def push(film: Path, store: Store, video=None, shots=None, code: bool = False, say=lambda m: None) -> dict:
    """Refuse (SyncError 1, details in .changes) when the app holds unpulled work; else keep the app's current
    video as previous (only when the new one differs), copy video, shots.json, episode/, public/, blender/, check md5 (4).
    code: leave the video and shots.json alone (a film with no video yet); the same refusal."""
    name = store.name
    film = Path(film)
    src_video = Path(video).expanduser().resolve() if video else project_video(film)
    if not code and not src_video.is_file():
        raise SyncError(2, f"no video to push: {src_video} (--code copies the code and pictures without a video)")
    shots_src = Path(shots).expanduser().resolve() if shots else film / "out" / "shots.json"
    app = store.md5s()
    ch = app_changes(film, store, app)
    if ch["files"] or ch["notes"]:
        e = SyncError(1, "the app copy has changes the project does not have")
        e.changes = ch
        raise e
    if not code and store.in_job():
        raise SyncError(2, f"{name} is still being made in the app ({store.label()}): the app draws its video; push the code and pictures with --code")
    want = {}
    vrel = f"{name}.mp4"
    new_md5 = None if code else md5_file(src_video)
    video_new = not code and app.get(vrel) != new_md5
    if code:
        pass
    elif video_new:
        want[vrel] = (src_video, new_md5)
        if shots_src.is_file():
            want["shots.json"] = (shots_src, md5_file(shots_src))
    elif shots_src.is_file() and app.get("shots.json") != md5_file(shots_src):
        want["shots.json"] = (shots_src, md5_file(shots_src))
    proj = project_code(film, name)
    for rel, p in proj.items():
        h = md5_file(p)
        if app.get(rel) != h:
            want[rel] = (p, h)
    old = sorted(r for r in ch["record"]["files"] if r.startswith(PLATES) and r in app and r not in proj) if ch["record"] else []
    say(f"copying {len(want)} files, {sum(p.stat().st_size for p, _ in want.values()) / 1e6:.1f} MB"
        + (f", and taking {len(old)} old plate pictures out of the app copy" if old else ""))
    store.put({rel: p for rel, (p, _) in want.items()}, rotate=video_new)
    store.drop(old)
    after = store.md5s()
    bad = [rel for rel, (_, h) in want.items() if after.get(rel) != h]
    if bad:
        raise SyncError(4, f"copied files differ from the source: {', '.join(bad[:10])}")
    rec = _write_record(store, "push", after)
    return {"store": store.label(), "video": "not touched" if code else "copied, previous kept" if video_new and vrel in app else
            ("copied" if video_new else "identical, not copied"), "files": sorted(r for r in want if is_code(r)),
            "shots": "shots.json" in want, "checked": len(want), "dropped": old, "record": rec["at"]}
