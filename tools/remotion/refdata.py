"""specs/067 T003: read a reference set's learned data (no writes). A reference set lives in references/<set>/:
  set.json                     videos [{id, file, …}]
  videos/<file>                the downloaded video (learn fetch)
  profile/sets.json            settings: {name: {ids: [S028, …], …}} (optional)
  profile/<v>/shots.json       {shots: [{id, t0, t1, …}]}
  profile/<v>/camera.json      {shots: [{id: "v01:S028", move, zoom_pct, ease, drift_px, reliable, why_unreliable…}]}
  profile/<v>/words.json       {language, words: [{word, start, end}]}
  profile/<v>/sfx.json         {events, silences, seconds} (learn sfx)
  profile/<v>/lines.json       {S028: {t0, t1, said, also, markers}} (learn lines, specs/067 US1; optional)
A film names a reference shot as "<video>:<shot>" (v01:S028)."""
import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("STUDIO_ROOT") or Path(__file__).resolve().parents[2])


class RefError(Exception):
    """Reference data missing or unreadable; .command names what makes it."""

    def __init__(self, message: str, command: str = ""):
        super().__init__(message)
        self.message, self.command = message, command


def root() -> Path:
    return Path(os.environ.get("STUDIO_ROOT") or ROOT)


def set_dir(name: str) -> Path:
    return root() / "references" / name


def profile(name: str, video: str = None) -> Path:
    p = set_dir(name) / "profile"
    return p / video if video else p


def _json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except (OSError, ValueError) as e:
        raise RefError(f"{p} cannot be read: {e}") from None


def parse_ref(ref: str) -> tuple:
    """'v01:S028' → ('v01', 'S028'); a bare 'S028' → (None, 'S028')."""
    ref = str(ref or "").strip()
    if ":" in ref:
        v, s = ref.split(":", 1)
        return v.strip(), s.strip()
    return None, ref


def videos(name: str) -> list:
    doc = _json(set_dir(name) / "set.json", {}) or {}
    return [v for v in doc.get("videos") or [] if isinstance(v, dict) and v.get("id")]


def video_file(name: str, video: str):
    """The reference video file, or None when it is not downloaded."""
    for v in videos(name):
        if v["id"] == video:
            f = set_dir(name) / "videos" / (v.get("file") or f"{video}.mp4")
            return f if f.is_file() else None
    f = set_dir(name) / "videos" / f"{video}.mp4"
    return f if f.is_file() else None


def shots(name: str, video: str) -> dict:
    """{shot id: {id, t0, t1, …}} of one reference video, in order."""
    doc = _json(profile(name, video) / "shots.json")
    if doc is None:
        raise RefError(f"references/{name}/profile/{video}/shots.json is missing", f"sh bin/studio learn run {name}")
    rows = doc.get("shots") if isinstance(doc, dict) else doc
    return {str(s["id"]): s for s in rows or [] if isinstance(s, dict) and "id" in s}


def camera(name: str, video: str) -> dict:
    """{shot id (S028): measurement} from learn camera."""
    doc = _json(profile(name, video) / "camera.json")
    if doc is None:
        raise RefError(f"references/{name}/profile/{video}/camera.json is missing", f"sh bin/studio learn camera {name}")
    out = {}
    for s in doc.get("shots") or []:
        if isinstance(s, dict) and s.get("id"):
            out[parse_ref(s["id"])[1]] = s
    return out


def words(name: str, video: str):
    """[{word, start, end}] (learn transcribe) or None."""
    doc = _json(profile(name, video) / "words.json")
    if doc is None:
        return None
    return doc.get("words") if isinstance(doc, dict) else doc


def sets(name: str) -> dict:
    """{setting name: [shot ids]} from profile/sets.json, {} when absent. Ids may carry the video ('v01:S028')."""
    doc = _json(profile(name) / "sets.json", {}) or {}
    out = {}
    for k, v in doc.items():
        ids = v.get("ids") if isinstance(v, dict) else v
        if isinstance(ids, list):
            out[k] = [str(i) for i in ids]
    return out


def setting_of(name: str, video: str, shot: str, table: dict = None):
    """(setting name, [shot ids of that setting in this video]); a shot in no setting is its own setting."""
    table = sets(name) if table is None else table
    for k, ids in table.items():
        mine = [parse_ref(i)[1] for i in ids if parse_ref(i)[0] in (None, video)]
        if shot in mine:
            return k, mine
    return shot, [shot]


def sfx(name: str, video: str):
    return _json(profile(name, video) / "sfx.json")


def lines(name: str, video: str):
    return _json(profile(name, video) / "lines.json")
