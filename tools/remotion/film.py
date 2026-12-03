"""A Remotion film folder (specs/044 data-model.md).

films/<name>/film.json        {"engine": "remotion", "slug": "...", "fps": 30}
films/<name>/episode/         index.tsx, shots.tsx, parts.tsx, timeline.json, episode.json, words.json
films/<name>/public/          voice.wav, music.wav, sfx.wav, take/
films/<name>/out/             <slug>-raw.mp4, <slug>-final.mp4, .prev/, .stills/, build.json, shots.json
films/<name>/.rm/             stage of links (stage.py); can be deleted
"""
import hashlib
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("STUDIO_ROOT") or HERE.parents[1])
KIT = HERE / "kit"
SLUG = re.compile(r"[a-z0-9-]{1,60}")
SHOT = re.compile(r"S[0-9]{1,3}[a-z]?")
FILM_FILES = ("index.tsx", "shots.tsx", "parts.tsx", "timeline.json", "episode.json")


class RmError(Exception):
    """code → exit: bad input 2, check failed 1, software 3, deps 4, waiting for a review point 5."""
    EXIT = {"bad": 2, "check": 1, "software": 3, "service": 3, "deps": 4, "review": 5}

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message

    @property
    def exit(self) -> int:
        return self.EXIT.get(self.code, 1)


def film_dir(name: str) -> Path:
    if not SLUG.fullmatch(name or ""):
        raise RmError("bad", f"bad film name: {name!r}")
    here = Path.cwd() / "films" / name             # a job works in its own folder
    return (here if (here / "film.json").is_file() else ROOT / "films" / name).resolve()


def load(d: Path) -> dict:
    """film.json + timeline.json of a Remotion film, checked (data-model.md "Luật kiểm")."""
    d = Path(d)
    p = d / "film.json"
    if not p.is_file():
        raise RmError("bad", f"{d.name}: no film.json, so it is a web page film; use sh bin/studio render")
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RmError("bad", f"film.json cannot be read: {e}")
    eng = doc.get("engine", "page")
    if eng == "ae":
        raise RmError("bad", f"{d.name} is an After Effects film; use sh bin/studio ae build|render|fix")
    if eng != "remotion":
        raise RmError("bad", f"{d.name} is drawn by the web page engine (engine {eng!r}); use sh bin/studio render")
    slug = doc.get("slug")
    if not (isinstance(slug, str) and SLUG.fullmatch(slug)):
        raise RmError("bad", "film.json: slug must be lower case letters, digits and dashes")
    doc.setdefault("fps", 30)
    doc["dir"] = d
    doc["timeline"] = timeline(d, slug)
    return doc


def timeline(d: Path, slug: str) -> dict:
    p = Path(d) / "episode" / "timeline.json"
    if not p.is_file():
        raise RmError("bad", f"episode/timeline.json is missing (make it with: sh bin/studio remotion wi {Path(d).name} plan)")
    try:
        tl = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise RmError("bad", f"timeline.json cannot be read: {e}")
    check_timeline(tl, slug)
    return tl


def check_timeline(tl: dict, slug: str = None) -> None:
    if slug and tl.get("slug") != slug:
        raise RmError("bad", f"timeline.json: slug {tl.get('slug')!r} is not the film's slug {slug!r}")
    segs, total = tl.get("segments"), tl.get("total")
    if not isinstance(segs, list) or not segs or not isinstance(total, int):
        raise RmError("bad", "timeline.json needs segments and a total frame count")
    seen, at = set(), 0
    for s in segs:
        sid, a, b = s.get("shot"), s.get("a"), s.get("b")
        if not (isinstance(sid, str) and SHOT.fullmatch(sid)):
            raise RmError("bad", f"timeline.json: bad shot id {sid!r}")
        if sid in seen:
            raise RmError("bad", f"timeline.json: shot {sid} appears twice")
        seen.add(sid)
        if a != at or not isinstance(b, int) or b <= a:
            raise RmError("bad", f"timeline.json: {sid} runs {a}–{b}, it must start at {at} and end after it")
        at = b
    if at != total:
        raise RmError("bad", f"timeline.json: the shots end at frame {at}, total is {total}")


def shots(doc: dict) -> list:
    return [s["shot"] for s in doc["timeline"]["segments"]]


def ranges(doc: dict, wanted) -> list:
    """[(shot, a, b)] in film order for the wanted shots; frames a ≤ f < b. Unknown ids raise."""
    by = {s["shot"]: (s["a"], s["b"]) for s in doc["timeline"]["segments"]}
    want = [w.strip() for w in wanted if w.strip()]
    bad = [w for w in want if w not in by]
    if bad:
        raise RmError("bad", f"no shot {', '.join(bad)} in timeline.json (shots: {', '.join(list(by)[:6])} …)")
    return [(s, *by[s]) for s in by if s in want]


def marks(doc: dict) -> list:
    """shots.json rows [t0, t1, set, id] in seconds (specs/029)."""
    fps = doc["fps"]
    return [[round(s["a"] / fps, 4), round(s["b"] / fps, 4), "", s["shot"]] for s in doc["timeline"]["segments"]]


def _hash_files(files) -> str:
    h = hashlib.sha256()
    for f in sorted(files):
        h.update(str(f.name).encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def kit_files() -> list:
    return [f for f in KIT.rglob("*") if f.is_file() and f.suffix in (".ts", ".tsx")]


def kit_hashes() -> dict:
    return {str(f.relative_to(KIT)): _hash_files([f]) for f in kit_files()}


def hashes(doc: dict) -> dict:
    ep = doc["dir"] / "episode"
    return {"kit_hash": _hash_files(kit_files()),
            "film_hash": _hash_files([ep / f for f in FILM_FILES if (ep / f).is_file()])}


def shot_hashes(doc: dict) -> dict:
    """Hash of each shot's source in shots.tsx: `export const S12 … ` up to the next export (FR-011)."""
    p = doc["dir"] / "episode" / "shots.tsx"
    if not p.is_file():
        return {}
    src = p.read_text(encoding="utf-8")
    pat = re.compile(r"^export const (S[0-9]{1,3}[a-z]?)\b", re.M)
    hits = list(pat.finditer(src))
    out = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(src)
        out[m.group(1)] = hashlib.sha256(src[m.start():end].encode()).hexdigest()[:12]
    return out


def out_dir(doc: dict) -> Path:
    o = doc["dir"] / "out"
    o.mkdir(exist_ok=True)
    return o


def raw(doc: dict) -> Path:
    return out_dir(doc) / f"{doc['slug']}-raw.mp4"


def final(doc: dict) -> Path:
    return out_dir(doc) / f"{doc['slug']}-final.mp4"


def build_record(doc: dict) -> dict:
    p = out_dir(doc) / "build.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_record(doc: dict, rec: dict) -> None:
    (out_dir(doc) / "build.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
