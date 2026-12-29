"""The Blender backgrounds of a Remotion film (specs/085): episode/plates.ts read back, its pictures checked before
anything is drawn, and the pictures each frame shows (contracts/plates.md). Making them: `remotion plates`
(tools/blender/views.py)."""
import hashlib
import json
import math
import os
import re
import struct
from pathlib import Path
from urllib.parse import quote, unquote

import film as F

CAP = 2 * 10**9                                          # decoded bytes loaded at once (research R2, gate T005)
_VIEW = re.compile(r"^export const ([A-Za-z_$][\w$]*)\s*=\s*(?=\{)", re.M)
_IMPORT = re.compile(r"""import\s+\*\s+as\s+([\w$]+)\s+from\s+['"]\./plates['"]""")
_SHOT = re.compile(r"^export const (S[0-9]{1,3}[a-z]?)\b", re.M)
_SHA: dict = {}                                          # {(path, mtime, size): sha256}


def path(doc: dict) -> Path:
    return doc["dir"] / "episode" / F.PLATES_FILE


def uses(doc: dict) -> bool:
    return path(doc).is_file() or F.uses_plate(doc)


def read(doc: dict) -> dict:
    """{declaration name: view} of episode/plates.ts; {} without the file."""
    p = path(doc)
    if not p.is_file():
        return {}
    src, out = p.read_text(encoding="utf-8"), {}
    for m in _VIEW.finditer(src):
        try:
            v, _ = json.JSONDecoder().raw_decode(src, m.end())
            n = len(v["src"])
            ok = (isinstance(v["id"], str) and n and all(isinstance(s, str) for s in v["src"]) and len(v["cams"]) == n
                  and v["w"] > 0 and v["h"] > 0 and v["over"] >= 1 and isinstance(v["from"], int) and isinstance(v["sha"], str))
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            raise F.RmError("bad", f"episode/plates.ts: {m.group(1)} is not a view written by remotion plates; run: "
                                   f"sh bin/studio remotion plates {doc['dir'].name}")
        out[m.group(1)] = v
    return out


HEAD = """// Written by `sh bin/studio remotion plates` (specs/085): do not edit. One declaration per camera view of a Blender set.
// In a shot: import * as P from './plates'; <Plate view={P.name} t={t}>…</Plate>; at(P.name, t, x, y, z).
"""


def _round(x):
    return round(x, 6) + 0.0 if isinstance(x, float) else [_round(i) for i in x] if isinstance(x, list) else \
        {k: _round(v) for k, v in x.items()} if isinstance(x, dict) else x


def write(doc: dict, views: dict) -> bool:
    """episode/plates.ts from {declaration name: view}; False when it already reads so."""
    text = HEAD + "".join(f"export const {n} = {json.dumps(_round(views[n]), ensure_ascii=False)};\n" for n in sorted(views))
    p = path(doc)
    if p.is_file() and p.read_text(encoding="utf-8") == text:
        return False
    tmp = p.with_suffix(".ts.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, p)
    return True


def stage_shot(name: str):
    """specs/086: "S12" for the declaration stage_S12 (a stage scene, remotion stage), else None (a background of a set)."""
    m = re.fullmatch(r"stage_(S[0-9]{1,3}[a-z]?)", name)
    return m and m.group(1)


def command(doc: dict) -> str:
    return f"sh bin/studio remotion plates {doc['dir'].name}"


# ---------------------------------------------------------------- which shot shows which view
def _blocks(doc: dict) -> tuple:
    """(index.tsx and parts.tsx without their imports, {shot: its block}) of the film's code."""
    ep = doc["dir"] / "episode"
    get = lambda n: (ep / n).read_text(encoding="utf-8") if (ep / n).is_file() else ""  # noqa: E731
    src = get("shots.tsx")
    hits = list(_SHOT.finditer(src))
    shared = re.sub(r"(?ms)^import\b.*?;\s*$", "", get("index.tsx") + "\n" + get("parts.tsx"))
    return shared, {m.group(1): src[m.start():hits[i + 1].start() if i + 1 < len(hits) else len(src)] for i, m in enumerate(hits)}


def reach(doc: dict, views: dict = None) -> dict:
    """{shot: names of the views its code reaches} as the staleness hashes see it, plus "design" for design.tsx
    and "shared" for index.tsx and parts.tsx."""
    names = set(read(doc) if views is None else views)
    h = F.helpers(doc)
    of = lambda text: set(F._reach(text, h)) & names  # noqa: E731
    shared, blocks = _blocks(doc)
    out = {s: of(b) for s, b in blocks.items()}
    out["shared"] = of(shared)
    d = doc["dir"] / "episode" / F.DESIGN_FILE
    out["design"] = of(d.read_text(encoding="utf-8")) if d.is_file() else set()
    return out


def sheet_views(doc: dict) -> list:
    """[(sheet id, names of the views it reaches)] of design.tsx in order, drawn or not (specs/089 US4: a sheet needs only its own)."""
    from filmcheck import design
    ep, deps, own = doc["dir"] / "episode", {}, {}
    if not (ep / F.DESIGN_FILE).is_file():
        return []
    for f in F.code_files(doc):
        if f.name in (*F.CORE_CODE, F.PLATES_FILE) and f.name != "parts.tsx":
            continue
        src = f.read_text(encoding="utf-8")
        spaces = _IMPORT.findall(F._COMMENTS.sub("", src))
        named = lambda text: {n for ns in spaces for n in re.findall(rf"(?<![\w$.]){re.escape(ns)}\.([A-Za-z_$][\w$]*)", F._COMMENTS.sub("", text))}  # noqa: B023,E731
        if f.name == F.DESIGN_FILE:
            sheets_ = [(sid, text, named(text)) for sid, text in design._entries(src)]
        for name, text in F._split_top(src)[0]:
            if name != "DESIGN":
                deps[name] = deps.get(name, "") + text
                own[name] = own.get(name, set()) | named(text)
    out = []
    for sid, text, got in sheets_:
        todo, seen = list(design._uses(F, text, deps)), set()
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                got |= own[n]
                todo += design._uses(F, deps[n], deps)
        out.append((sid, got))
    return out


def undrawn(doc: dict) -> dict:
    """{sheet: names of its views without pictures of the code as it is now}; only the sheets that lack some."""
    if not uses(doc):
        return {}
    import stageshots
    views, out = read(doc), {}
    for sid, names in sheet_views(doc):
        miss = [n for n in sorted(names) if n not in views or stage_shot(n) and
                (stage_shot(n) not in stageshots.files(doc) or stageshots.stale(doc, stage_shot(n)))]
        if miss:
            out[sid] = miss
    return out


def unknown(doc: dict, views: dict) -> list:
    """[(shot or file, name)]: P.<name> written in the code with no such view."""
    _, blocks = _blocks(doc)
    out = []
    for f in F.code_files(doc):
        if f.name == F.PLATES_FILE:
            continue
        src = F._COMMENTS.sub("", f.read_text(encoding="utf-8"))
        for ns in _IMPORT.findall(src):
            for name in sorted(set(re.findall(rf"(?<![\w$.]){re.escape(ns)}\.([A-Za-z_$][\w$]*)", src)) - set(views)):
                at = [s for s, b in blocks.items() if re.search(rf"\b{re.escape(ns)}\.{re.escape(name)}\b", b)] if f.name == "shots.tsx" else []
                out.append((", ".join(at) or f.name, name))
    return out


# ---------------------------------------------------------------- the pictures on disk
def rel(href: str) -> str:
    """An href of a drawn frame (staticFile) as the src of a view: <slug>/plates/…"""
    return re.sub(r"^/?(public/)?", "", unquote(href.split("?")[0].split("#")[0]), count=1)


def href(src: str) -> str:
    """The href Node writes for a src: remotion's staticFile outside a browser."""
    return "/" + "/".join(quote(x, safe="!'()*") for x in src.split("/"))


def file_of(doc: dict, src: str) -> Path:
    """The one mapping from a src to the disk: <slug>/x → films/<film>/public/x, never outside the film."""
    pre = doc["slug"] + "/"
    pub = (doc["dir"] / "public").resolve()
    p = pub / src[len(pre):] if src.startswith(pre) else None
    if p is None or ".." in Path(src).parts or not p.resolve().is_relative_to(pub):
        raise F.RmError("bad", f"{src} is outside the film's public folder")
    return p


def size_of(p: Path):
    """(width, height) from the header of a JPEG or PNG; None when it is neither."""
    with open(p, "rb") as f:
        head = f.read(26)
        if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            m = f.read(4)
            if len(m) < 4 or m[0] != 0xFF:
                return None
            if 0xC0 <= m[1] <= 0xCF and m[1] not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">xHH", f.read(5))
                return w, h
            f.seek(struct.unpack(">H", m[2:])[0] - 2, 1)


def sha_of(p: Path) -> str:
    st = p.stat()
    k = (str(p), st.st_mtime_ns, st.st_size)
    if k not in _SHA:
        _SHA[k] = hashlib.sha256(p.read_bytes()).hexdigest()
    return _SHA[k]


def view_sha(files: list) -> str:
    """The sha of a view: of its picture, or of the list of its pictures' shas."""
    shas = [sha_of(p) for p in files]
    return shas[0] if len(shas) == 1 else hashlib.sha256("\n".join(shas).encode()).hexdigest()


def bad_view(doc: dict, v: dict):
    """What is wrong with the pictures of a view, naming the picture; None when all is well."""
    files = []
    for s in v["src"]:
        if Path(s).suffix.lower() not in (".jpg", ".jpeg", ".png"):
            return f"{s} is not a JPG or PNG"
        try:
            p = file_of(doc, s)
        except F.RmError as e:
            return e.message if hasattr(e, "message") else str(e)
        if not p.is_file():
            return f"{s} is missing"
        try:
            wh = size_of(p)
        except (OSError, struct.error):
            wh = None
        if wh is None:
            return f"{s} cannot be read as a picture"
        if tuple(wh) != (v["w"], v["h"]):
            return f"{s} is {wh[0]}x{wh[1]}, the view is {v['w']}x{v['h']}"
        files.append(p)
    if view_sha(files) != v["sha"]:
        return f"{v['src'][0]}{f' … ({len(files)} pictures)' if len(files) > 1 else ''} changed since remotion plates wrote it"
    return None


def _shots_of(doc: dict, jobs: list, comp: str = None):
    """The shots the picture jobs draw; None = cannot tell (all)."""
    ids = [s["id"] for s in doc["timeline"].get("shots") or []]
    out = set()
    for j in jobs:
        a, b = (int(j["frame"]), int(j["frame"])) if j.get("kind") == "still" else (int(j["from"]), int(j["to"]))
        if comp and comp.endswith("Board"):
            out |= set(ids[a:b + 1])
        else:
            out |= {s["shot"] for s in doc["timeline"]["segments"] if s["a"] <= b and a < s["b"]}
    return sorted(out)


def check(doc: dict, jobs: list, comp: str = None) -> None:
    """Before anything is drawn, on both paths (FR-005): every view the drawn shots reach has all its pictures, unchanged.
    RmError naming the picture and the shots. Nothing to do for a film without plates."""
    jobs = [j for j in jobs if j.get("kind", "video") in ("video", "still")]
    if not jobs or not uses(doc):
        return
    if F.uses_cam(doc):
        raise F.RmError("bad", "this film uses the kit's 3D camera (withCam): Blender backgrounds are not supported with it yet (specs/085)")
    design = [sheet_views(doc)[int(j["frame"])] for j in jobs] if comp and comp.endswith("Design") else None
    if design is not None and not path(doc).is_file():
        write(doc, {})                                   # the shots import it, and are bundled with the sheets
    views = read(doc)
    miss = unknown(doc, views) if design is None else [(s, n) for s, ns in design for n in sorted(ns - set(views))]
    drawn = [stage_shot(n) for _, n in miss if stage_shot(n)]
    if drawn:
        raise F.RmError("check", f"the stage scene of {', '.join(drawn[:6])} is not drawn yet; draw it: "
                                 f"sh bin/studio remotion stage {doc['dir'].name} {','.join(drawn)}")
    if miss:
        raise F.RmError("check", "no Blender background for " + "; ".join(f"{n} ({s})" for s, n in miss[:6]) + f"; make it: {command(doc)}")
    got = reach(doc, views)
    if got["shared"]:                                    # the hashes of a shot do not follow parts.tsx into helper files
        raise F.RmError("check", f"index.tsx or parts.tsx uses the background {', '.join(sorted(got['shared']))}: a new picture would not "
                                 "mark any shot as changed. Use it in the shot itself, or in a helper file the shot imports")
    by = {}
    for s, ns in design if design is not None else [(s, got.get(s, ())) for s in _shots_of(doc, jobs, comp)]:
        for n in ns:
            by.setdefault(n, []).append(s)
    for n in sorted(by):
        if stage_shot(n):
            _check_stage(doc, n, by[n], jobs if comp is None else None)
            continue
        why = bad_view(doc, views[n])
        if why:
            raise F.RmError("check", f"background {views[n]['id']} of {', '.join(by[n][:8])}: {why}. Make it again: {command(doc)} {views[n]['id']}")


def _check_stage(doc: dict, name: str, by: list, jobs: list = None) -> None:
    """specs/086: the pictures of a stage scene show its code as it is now, and those of the frames to draw are there."""
    import stageshots
    shot = stage_shot(name)
    run = f"Draw it again: {stageshots.command(doc, [shot])}"
    why = stageshots.stale(doc, shot) if shot in stageshots.files(doc) else "its scene file is gone"
    if why:
        raise F.RmError("check", f"the stage scene of {', '.join(by[:8])} is old: {why}. {run}")
    ticks = set()
    for j in jobs or ():                                  # the Board and the sheets pick their own ticks: shown() looks there
        a, b = (int(j["frame"]),) * 2 if j.get("kind") == "still" else (int(j["from"]), int(j["to"]))
        for s in doc["timeline"]["segments"]:
            n = s["b"] - s["a"]
            if s["shot"] == shot:
                ticks |= {math.floor(s["t0"] + (f - s["a"]) * (s["t1"] - s["t0"]) / n + .5) for f in range(max(a, s["a"]), min(b, s["b"] - 1) + 1)}
    miss = stageshots.lacks(doc, shot, ticks, "full" if any(j.get("kind", "video") == "video" for j in jobs or ()) else "draft")
    if miss:
        raise F.RmError("check", f"{shot}: {len(miss)} frames of its stage scene are not drawn in full (the first is {miss[0]}). {run}")


def shown(doc: dict, hrefs: dict, shot_of) -> dict:
    """{file number: [src]} of the frames Node drew, checked: every picture belongs to a view its shot's code names
    (else the shot would not go stale when the picture changes). shot_of(n) names the shot of a file number."""
    if not hrefs:
        return {}
    views = read(doc)
    owner = {s: n for n, v in views.items() for s in v["src"]}
    got = reach(doc, views)
    out = {}
    for n, hs in sorted(hrefs.items(), key=lambda x: int(x[0])):
        shot = shot_of(int(n))
        mine = got.get("design" if shot.startswith("model sheet") else shot, set())
        for h in hs:
            src = "" if h.startswith("data:") else rel(h)
            if src not in owner:
                raise F.RmError("check", f"{shot}: the picture {h[:80]} is not a background made by remotion plates; fframes cannot draw it. "
                                         f"Use <Plate> with a view of episode/plates.ts")
            if owner[src] not in mine:
                raise F.RmError("check", f"{shot}: it shows the background {views[owner[src]]['id']} but its code does not name {owner[src]}, "
                                         f"so a new picture would not mark the shot as changed. Write P.{owner[src]} in full")
            if stage_shot(owner[src]) and not file_of(doc, src).is_file():
                raise F.RmError("check", f"{shot}: frame {Path(src).stem} of its stage scene is not drawn; draw it: "
                                         f"sh bin/studio remotion stage {doc['dir'].name} {stage_shot(owner[src])} --draft")
            out.setdefault(int(n), []).append(src)
    return out


def weights(doc: dict) -> dict:
    """{src: decoded bytes}."""
    return {s: v["w"] * v["h"] * 4 for v in read(doc).values() for s in v["src"]}


def split(a: int, b: int, show: dict, size: dict, cap: int = None) -> list:
    """Frames a..b (inclusive) in runs whose distinct pictures stay within cap: [(a, b, [src])]."""
    cap = CAP if cap is None else cap
    out, lo, own, used = [], a, {}, 0
    for f in range(a, b + 1):
        new = [s for s in show.get(f, ()) if s not in own]
        add = sum(size[s] for s in new)
        if own and used + add > cap:
            out.append((lo, f - 1, list(own)))
            lo, own, used = f, {}, 0
            new = list(show.get(f, ()))
            add = sum(size[s] for s in new)
        own.update(dict.fromkeys(new))
        used += add
    return out + [(lo, b, list(own))]
