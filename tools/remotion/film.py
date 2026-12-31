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
import sys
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


def _hash_files(files, strip_acting: bool = False, strip_build: bool = False) -> str:
    h = hashlib.sha256()
    for f in sorted(files):
        h.update(str(f.name).encode())
        h.update(_kit_bytes(f, strip_acting, strip_build) if (strip_acting or strip_build) and f == RIG else f.read_bytes())
    return h.hexdigest()[:16]


CAM = KIT / "cam"                                       # specs/065: the 3D camera, counted only for films using it
_USES_CAM = re.compile(r"""from\s+['"][./]*engine/cam['"]""")


RENDERERS = ("remotion", "fframes")                          # specs/082: who draws the video


def renderer(doc: dict) -> str:
    """film.json → renderer: "remotion" (default) or "fframes" (the fast path, specs/082)."""
    r = doc.get("renderer") or "remotion"
    if r not in RENDERERS:
        raise RmError("bad", f"film.json: renderer must be one of {', '.join(RENDERERS)}, not {r!r}")
    return r


def default_renderer() -> dict:
    """specs/083 FR-001: what a new Remotion film gets on this machine, {"renderer", "reason", "gpu"}; never raises."""
    try:
        sys.path.insert(0, str(HERE.parent / "fframes"))        # the code's own folder, not STUDIO_ROOT
        import ff
        return ff.default()
    except Exception as e:                               # noqa: BLE001 - film creation never fails on the check
        return {"renderer": "remotion", "reason": f"the fast path check failed: {e}", "gpu": None}


def uses_cam(doc: dict) -> bool:
    """specs/065 research R1: does an episode/*.ts(x) of the film import '../../engine/cam'?"""
    ep = doc["dir"] / "episode"
    if not ep.is_dir():
        return False
    return any(_USES_CAM.search(f.read_text(encoding="utf-8", errors="replace"))
               for f in ep.iterdir() if f.is_file() and f.suffix in (".ts", ".tsx"))


FOLLOW = KIT / "follow.tsx"                             # specs/067: counted only for films importing it
_USES_FOLLOW = re.compile(r"""from\s+['"][./]*engine/follow['"]""")
DESIGN_KIT = KIT / "design.tsx"                          # specs/076: model sheets only, never in a shot: no film counts it
DESIGN_FILE = "design.tsx"                               # specs/076: episode/design.tsx (the Design step), not a helper of shots
WALK = KIT / "walk.tsx"                                 # specs/068: counted only for films importing it
_USES_WALK = re.compile(r"""from\s+['"][./]*engine/walk['"]""")


PLATE = KIT / "plate.tsx"                               # specs/085: counted only for films importing it
_USES_PLATE = re.compile(r"""from\s+['"][./]*engine/plate['"]""")
PLATES_FILE = "plates.ts"                                # specs/085: episode/plates.ts, one declaration per camera view (generated)


STAGE_KIT = KIT / "stage"                                # specs/086: the pictures of stage scenes come from their own record
STAGE2_KIT = KIT / "stage2"                              # specs/092: the second way to draw the flat cast; counted by stageshots.py too
STAGE_VIEW = STAGE_KIT / "index.tsx"                     # (stageshots.py); a shot only imports <Stage>, which is <Plate>
_USES_STAGE = re.compile(r"""from\s+['"][./]*engine/stage['"]""")


def _imports(doc: dict, pat) -> bool:
    ep = doc["dir"] / "episode"
    return ep.is_dir() and any(pat.search(f.read_text(encoding="utf-8", errors="replace"))
                               for f in ep.iterdir() if f.is_file() and f.suffix in (".ts", ".tsx"))


def has_design(doc: dict) -> bool:
    """specs/076: the film declares model sheets (episode/design.tsx)."""
    return (doc["dir"] / "episode" / DESIGN_FILE).is_file()


def uses_walk(doc: dict) -> bool:
    return _imports(doc, _USES_WALK)


def uses_plate(doc: dict) -> bool:
    return _imports(doc, _USES_PLATE) or uses_stage(doc)


def uses_stage(doc: dict) -> bool:
    return _imports(doc, _USES_STAGE)


_KIT2 = re.compile(r"""from\s+['"][./]*engine/stage2['"]""")


def uses_stage2(doc: dict) -> bool:
    """specs/092: episode/stage/cast.ts takes its people from engine/stage2."""
    p = doc["dir"] / "episode" / "stage" / "cast.ts"
    return p.is_file() and bool(_KIT2.search(p.read_text(encoding="utf-8")))


def uses_follow(doc: dict) -> bool:
    ep = doc["dir"] / "episode"
    return ep.is_dir() and any(_USES_FOLLOW.search(f.read_text(encoding="utf-8", errors="replace"))
                               for f in ep.iterdir() if f.is_file() and f.suffix in (".ts", ".tsx"))


ACTING = {KIT / "acting.tsx", KIT / "actface.ts", KIT / "actctx.ts"}   # specs/072: counted only for films importing it
RIG = KIT / "rig.tsx"
_USES_ACTING = re.compile(r"""from\s+['"][./]*engine/acting['"]""")
_ACT_BLOCK = re.compile(r"(?ms)^[ \t]*// act:begin\n.*?^[ \t]*// act:end\n")


def uses_acting(doc: dict) -> bool:
    return _imports(doc, _USES_ACTING)


def _kit_bytes(f: Path, act: bool = True, build: bool = True) -> bytes:
    """rig.tsx without its specs/072 acting lines (`// act:begin` … `// act:end` blocks and lines ending in `// act`)
    and/or its specs/074 build lines (ending in `// build` or `{/* build */}`): without an acting context, or with a
    look using no build, top or bald head, those lines change nothing drawn, so such films keep their old kit hash."""
    s = f.read_text(encoding="utf-8")
    if act:
        s = _ACT_BLOCK.sub("", s)
    keep = []
    for l in s.splitlines(True):
        e = l.rstrip("\n").rstrip()
        if (act and e.endswith("// act")) or (build and (e.endswith("// build") or e.endswith("{/* build */}"))):
            continue
        keep.append(l)
    return "".join(keep).encode("utf-8")


BUILD = KIT / "build.tsx"                               # specs/074: counted only for films using a build/top/bald look
_USES_BUILD = re.compile(r"""from\s+['"][./]*engine/build['"]|\b(?:build|top)\s*:\s*['"](?:adult|elder|kid|hoodie|sweater|cardigan|dress)['"]|\bbald\s*:\s*true""")


def uses_build(doc: dict) -> bool:
    return _imports(doc, _USES_BUILD)


def _strip(doc) -> bool:
    return doc is not None and not uses_acting(doc)


def _strip_build(doc) -> bool:
    return doc is not None and not uses_build(doc)


def kit_files(doc: dict = None) -> list:
    """The kit files a film's pictures depend on: all of kit/, but kit/cam/ only when the film imports it (so adding
    the 3D camera does not change old films' kit hash and force full re-renders). Without a film: all files."""
    files = [f for f in KIT.rglob("*") if f.is_file() and f.suffix in (".ts", ".tsx") and f != DESIGN_KIT]
    if doc is not None and not uses_cam(doc):
        files = [f for f in files if CAM not in f.parents]
    if doc is not None and not uses_follow(doc):
        files = [f for f in files if f != FOLLOW]
    if doc is not None and not uses_walk(doc):
        files = [f for f in files if f != WALK]
    if doc is not None and not uses_plate(doc):
        files = [f for f in files if f != PLATE]
    if doc is not None:                                  # specs/086: solving a scene is not drawing a shot
        files = [f for f in files if STAGE_KIT not in f.parents and STAGE2_KIT not in f.parents]
    if _strip(doc):
        files = [f for f in files if f not in ACTING]
    if _strip_build(doc):
        files = [f for f in files if f != BUILD]
    return files


def stage_sheets(doc: dict) -> str:
    """specs/086: what draws the model sheets of stage figures (design.tsx importing ./stage/cast): the cast and kit/stage,
    which no shot counts. "" for a film whose sheets show no stage figure."""
    p = doc["dir"] / "episode" / DESIGN_FILE
    cast = doc["dir"] / "episode" / "stage" / "cast.ts"
    if not cast.is_file() or not p.is_file() or "./stage/cast" not in p.read_text(encoding="utf-8"):
        return ""
    return _hash_files([DESIGN_KIT, cast, *sorted(f for k in (STAGE_KIT, *([STAGE2_KIT] if uses_stage2(doc) else [])) for f in k.rglob("*") if f.suffix in (".ts", ".tsx"))])


def kit_hashes(doc: dict = None) -> dict:
    return {str(f.relative_to(KIT)): _hash_files([f], _strip(doc), _strip_build(doc)) for f in kit_files(doc)}


CORE_CODE = ("shots.tsx", "index.tsx", "parts.tsx")      # parts/index: shared; shots: one block per shot


def code_files(doc: dict) -> list:
    """specs/054: every .ts/.tsx of the film's episode/ (helper files such as kinds.tsx, inserts.tsx included)."""
    ep = doc["dir"] / "episode"
    return sorted(f for f in ep.iterdir() if f.is_file() and f.suffix in (".ts", ".tsx")) if ep.is_dir() else []


def hashes(doc: dict) -> dict:
    ep = doc["dir"] / "episode"
    data = [ep / f for f in FILM_FILES if f.endswith(".json") and (ep / f).is_file()]
    return {"kit_hash": _hash_files(kit_files(doc), _strip(doc), _strip_build(doc)), "film_hash": _hash_files(code_files(doc) + data)}


_TOP = re.compile(r"^[A-Za-z@]", re.M)
_DECL = re.compile(r"^(?:export\s+)?(?:default\s+)?(?:declare\s+)?(?:async\s+)?"
                   r"(?:const|let|var|function\*?|type|interface|class|enum)\s+([A-Za-z_$][\w$]*)")


def _split_top(src: str) -> tuple:
    """([(name, text)] top-level declarations, [other top-level text]) of a TS file: a block starts at a column-0 line
    that begins with a letter and runs to the next one (comments and closing lines stay with the block above)."""
    starts = [m.start() for m in _TOP.finditer(src)]
    head = src[:starts[0]] if starts else src
    decls, other = [], [head] if head.strip() else []
    for i, a in enumerate(starts):
        block = src[a:starts[i + 1] if i + 1 < len(starts) else len(src)]
        m = _DECL.match(block)
        if m:
            decls.append((m.group(1), block))
        else:
            other.append(block)
    return decls, other


_SHOT_ID = re.compile(r"S[0-9]{1,3}[a-z]?")
_COMMENTS = re.compile(r"/\*.*?\*/|^[ \t]*//[^\n]*", re.S | re.M)
_TOKEN = re.compile(r"[\w$]+")


def _words(text: str, names) -> set:
    """Declared names used in a block; whole-line // comments and /* */ comments do not count (a section header
    such as `// kind: macro inserts` would tie every shot of the declaration above it to `macro`)."""
    text = _COMMENTS.sub("", text)
    # a name is used when it is a whole run of [\w$] (same as searching it between non-[\w$] edges, one pass)
    return set(_TOKEN.findall(text)) & set(names)


_HELPERS: dict = {}          # {episode dir: (files' names and text, result)}: the job page asks ~100 times a view


def helpers(doc: dict) -> dict:
    """specs/054: the film's helper files (every episode/*.ts(x) but shots, index, parts) by top-level declaration.
    {"decls": {name: hash}, "deps": {name: names it uses}, "shared": text whose change touches every shot}.
    Remembered while the helper files read the same (reading is cheap, parsing is not); callers get their own copy."""
    files = [(f.name, f.read_text(encoding="utf-8")) for f in code_files(doc)
             if f.name not in CORE_CODE and f.name != DESIGN_FILE]
    hit = _HELPERS.get(str(doc["dir"]))
    if hit and hit[0] == files:
        h = hit[1]
    else:
        h = _helpers(files)
        _HELPERS[str(doc["dir"])] = (files, h)
    return {"decls": dict(h["decls"]), "deps": {n: set(v) for n, v in h["deps"].items()}, "shared": h["shared"]}


def _helpers(files: list) -> dict:
    blocks, shared, views = {}, [], set()
    for fname, src in files:
        decls, other = _split_top(src)
        shared.append(f"== {fname}\n" + "".join(other))
        if fname == PLATES_FILE:                     # specs/085: data; its words (ids, paths) are not uses
            views = {n for n, _ in decls}
        for name, text in decls:
            if name in blocks:                       # declared twice: the whole film depends on both
                shared.append(f"== {fname} {name}\n{text}")
            blocks[name] = blocks.get(name, "") + text
    names = sorted(blocks)
    # specs/085: a view added or removed must not touch the shots that do not use it, so its name is not shared
    shared.append("names " + " ".join(n for n in names if n not in views))
    # a shot's id named inside a non-shot declaration (FOLLOW's per-shot table, a list of shots) is data, not a use:
    # following it made every shot reach every other shot (coin-flip: editing S20 made S1 "changed")
    ids = {n for n in names if _SHOT_ID.fullmatch(n)}
    deps = {n: _words(t, names) - {n} - (set() if n in ids else ids) for n, t in blocks.items()}
    deps.update({n: set() for n in views})
    return {"decls": {n: hashlib.sha256(t.encode()).hexdigest()[:12] for n, t in blocks.items()},
            "deps": deps, "shared": "\n".join(shared)}


def _reach(text: str, h: dict) -> list:
    todo, seen = list(_words(text, h["decls"])), set()
    while todo:
        n = todo.pop()
        if n not in seen:
            seen.add(n)
            todo += list(h["deps"].get(n, ()))
    return sorted(seen)


def shot_hashes(doc: dict) -> dict:
    """Hash of each shot's source in shots.tsx (`export const S12 … ` up to the next export, FR-011) and, specs/054,
    of the helper declarations that source reaches."""
    p = doc["dir"] / "episode" / "shots.tsx"
    if not p.is_file():
        return {}
    src = p.read_text(encoding="utf-8")
    pat = re.compile(r"^export const (S[0-9]{1,3}[a-z]?)\b", re.M)
    hits = list(pat.finditer(src))
    h = helpers(doc)
    out = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(src)
        block = src[m.start():end]
        dep = "".join(f"|{n}:{h['decls'][n]}" for n in _reach(block, h))
        out[m.group(1)] = hashlib.sha256((block + dep).encode()).hexdigest()[:12]
    return out


_SHOT_EXPORT = re.compile(r"^export const S[0-9]{1,3}[a-z]?\b", re.M)


def _json_without(p: Path, *keys: str) -> bytes:
    """The file's JSON without some top keys, in a stable form (b"" when the file is missing)."""
    if not p.is_file():
        return b""
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return p.read_bytes()
    if isinstance(d, dict):
        for key in keys:
            d.pop(key, None)
    return json.dumps(d, sort_keys=True, ensure_ascii=False).encode()


def segments_key(doc: dict) -> str:
    """The shot list and lengths: a fix can splice only into a video with the same ones (specs/050 R1)."""
    rows = [[g.get("shot"), g["a"], g["b"]] for g in doc["timeline"]["segments"]]
    return hashlib.sha256(json.dumps([rows, doc["timeline"]["total"]]).encode()).hexdigest()[:16]


def reuse_key(doc: dict) -> str:
    """Everything the picture of every shot shares (specs/050 research R1): the kit, index.tsx, parts.tsx, shots.tsx
    before its first shot, timeline.json without "audio", episode.json without "sound" (and "follow", "keys" of specs/067: data for the generated
    follow.tsx and the qc key rule, not drawn). Same key + same shot hashes =
    same frames, so the current raw video can be kept."""
    ep = doc["dir"] / "episode"
    h = hashlib.sha256()
    h.update(hashes(doc)["kit_hash"].encode())
    for name in ("index.tsx", "parts.tsx"):
        f = ep / name
        h.update(name.encode() + b"\0" + (f.read_bytes() if f.is_file() else b"") + b"\0")
    sh = ep / "shots.tsx"
    src = sh.read_text(encoding="utf-8") if sh.is_file() else ""
    m = _SHOT_EXPORT.search(src)
    h.update(b"shots.tsx\0" + src[:m.start() if m else len(src)].encode() + b"\0")
    h.update(b"timeline\0" + _json_without(ep / "timeline.json", "audio") + b"\0")
    h.update(b"episode\0" + _json_without(ep / "episode.json", "sound", "follow", "keys") + b"\0")
    h.update(b"helpers\0" + helpers(doc)["shared"].encode() + b"\0")      # specs/054
    return h.hexdigest()[:16]


_AUDIO_IN_CODE = re.compile(r"<Audio\b|\bAudio\b[^;]*from\s+['\"]remotion['\"]")


def audio_cacheable(doc: dict) -> bool:
    """False when the film's own code may play sound (an <Audio> in a shot): then its sound is always made again."""
    for f in code_files(doc):                         # specs/054: helper files too
        if _AUDIO_IN_CODE.search(f.read_text(encoding="utf-8")):
            return False
    return True


def audio_key(doc: dict):
    """Hash of every input of the film's sound (specs/050 research R2): timeline "audio" (files and volumes), fps,
    total, the bytes of each sound file, the kit's episode.tsx and the pinned Remotion. None when not sure (a file
    cannot be read, a path outside the film's public folder, or sound in the film's own code)."""
    if not audio_cacheable(doc):
        return None
    tl = doc["timeline"]
    a = tl.get("audio") or {}
    h = hashlib.sha256(json.dumps([a, tl.get("fps") or doc.get("fps") or 30, tl["total"]], sort_keys=True).encode())
    for k in ("voice", "sfx", "music"):
        rel = a.get(k)
        if not rel:
            continue
        pre = doc["slug"] + "/"
        if not isinstance(rel, str) or not rel.startswith(pre):
            return None
        f = doc["dir"] / "public" / rel[len(pre):]
        try:
            h.update(k.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
        except OSError:
            return None
    for f in (KIT / "episode.tsx", HERE / "package-lock.json"):
        h.update(f.read_bytes() if f.is_file() else b"")
    return h.hexdigest()[:16]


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


def last_draw(doc: dict) -> dict:
    """specs/083 FR-011: who drew the raw video last, {path, gpu, encoder, draw_s, at} (empty when never rendered).
    Needs only doc["dir"]."""
    try:
        rec = json.loads((Path(doc["dir"]) / "out" / "build.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rec = {}
    if not rec:
        return {}
    st = rec.get("stages") or {}
    path = rec.get("path", "remotion")
    gpu = rec.get("gpu") or ("Chrome on the GPU" if rec.get("renderer") == "gpu" else rec.get("renderer"))
    return {"path": path, "gpu": gpu, "encoder": rec.get("encoder") or ("x264" if path == "fframes" else None),
            "draw_s": round(sum(st.values()), 1) if st else rec.get("seconds"), "at": rec.get("at") or rec.get("time")}


def set_renderer(d: Path, value: str) -> dict:
    """specs/083 FR-010: switch a film's renderer. Switching to the fast path on a machine that cannot use it is
    refused (RmError deps). Nothing is rendered; the next render draws the whole video again (reuse_plan)."""
    if value not in RENDERERS:
        raise RmError("bad", f"renderer must be one of {', '.join(RENDERERS)}")
    if value == "fframes":
        dflt = default_renderer()
        if dflt["renderer"] != "fframes":
            raise RmError("deps", f"the fast path is not usable here: {dflt['reason']}")
    p = Path(d) / "film.json"
    raw = json.loads(p.read_text(encoding="utf-8"))
    was = raw.get("renderer") or "remotion"
    raw["renderer"] = value
    p.write_text(json.dumps(raw, indent=1) + "\n", encoding="utf-8")
    return {"film": raw.get("slug") or Path(d).name, "renderer": value, "was": was, "redraw": was != value}


def write_record(doc: dict, rec: dict) -> None:
    (out_dir(doc) / "build.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False), encoding="utf-8")
