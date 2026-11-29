"""Reference sets: references/<set>/set.json and paths (data-model.md: ReferenceSet, Video)."""
import datetime
import json
import os
import re
from pathlib import Path

SCHEMA = "style-learn/1"
SLUG = re.compile(r"^[a-z0-9-]{3,40}$")
MEDIA_EXT = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v", ".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


class UsageError(Exception):
    """Bad input from the user: exit code 2."""


class StepError(Exception):
    """A step could not finish: exit code 1."""


def root() -> Path:
    # STUDIO_ROOT lets tests point at a temporary project
    env = os.environ.get("STUDIO_ROOT")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[3]


def refs_dir() -> Path:
    return root() / "references"


def check_slug(name: str, what: str = "tên bộ") -> str:
    if not SLUG.match(name or ""):
        raise UsageError(f"{what} \"{name}\" không hợp lệ: chỉ chữ thường, số, gạch nối, 3–40 ký tự")
    return name


def set_dir(name: str) -> Path:
    return refs_dir() / check_slug(name)


def write_json(path: Path, data) -> None:
    """Write atomically: a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load(name: str) -> dict:
    p = set_dir(name) / "set.json"
    if not p.exists():
        raise StepError(f"chưa có bộ tham chiếu \"{name}\". Chạy trước: sh bin/studio learn fetch {name} …")
    return read_json(p)


def save(name: str, data: dict) -> None:
    write_json(set_dir(name) / "set.json", data)


WHOLE = 0          # specs/042: max_seconds 0 = measure every video from its first to its last frame (the default)


def max_seconds_arg(v) -> float:
    """--max-seconds: 'whole' (or 0) or 30–1800."""
    if str(v).strip().lower() in ("whole", "0", "0.0"):
        return WHOLE
    try:
        return float(v)
    except ValueError:
        raise ValueError("--max-seconds: whole, hoặc số giây 30–1800") from None


def new_set(name: str, kind: str, inputs, max_seconds: float = WHOLE, deny=()) -> dict:
    if max_seconds != WHOLE and not 30 <= max_seconds <= 1800:
        raise UsageError("--max-seconds phải là whole hoặc trong khoảng 30–1800")
    return {
        "schema": SCHEMA, "set": check_slug(name), "source": {"kind": kind, "inputs": list(inputs)},
        "max_seconds": max_seconds, "deny": list(deny), "videos": [],
        "created": datetime.date.today().isoformat(),
    }


def next_id(data: dict) -> str:
    return f"v{len(data['videos']) + 1:02d}"


def source_sig(path: Path) -> str:
    st = path.stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def video_path(name: str, v: dict) -> Path:
    return set_dir(name) / "videos" / v["file"]


def profile_dir(name: str, vid: str) -> Path:
    return set_dir(name) / "profile" / vid


def go_whole(name: str, log=print) -> Path:
    """specs/042 US1: back up what was measured from samples, switch the set to whole videos, and reset every video so
    measure → shots → … rebuild from the first to the last frame. Every video must be on the machine (learn refetch)."""
    import tarfile
    import time
    data = load(name)
    d = set_dir(name)
    missing = [v["id"] for v in data["videos"] if not video_path(name, v).exists()]
    if missing:
        raise StepError(f"video chưa có trên máy: {', '.join(missing)}. Tải lại trước: sh bin/studio learn refetch "
                        f"{name} --videos <URL…>")
    bak = d / f"profile.bak-{time.strftime('%Y%m%d-%H%M%S')}.tgz"
    with tarfile.open(bak, "w:gz") as t:
        for part in ("profile", "analysis", "style", "set.json"):
            if (d / part).exists():
                t.add(d / part, arcname=part)
    data["max_seconds"] = WHOLE
    for v in data["videos"]:
        v["state"] = "fetched"
        v.pop("segments", None)
    save(name, data)
    log(f"✓ {name}: whole videos · backup {bak}")
    log(f"  next: sh bin/studio learn measure {name}, then shots, strips, craft, camera, label, transcribe, …")
    return bak
