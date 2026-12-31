"""`design suggest` (specs/076 R4): what the Design step of a Remotion film should show, found in the film's code.

Each shot of shots.tsx reaches helper declarations (the same reach as the shot hashes, specs/054). From them:
  cast   UPPER_CASE looks (adult(…), elder(…), or objects with hair/skin/top… keys) reached by shots
  sets   PascalCase components named …Set, with a night variant when a shot that uses the set says night or dark
  props  other components drawn by ≥ 2 shots and by at most 60 % of them (helpers every shot uses are tools, not props)
         that look like an object: a place (x and y, or a hand h) and a size (s or r), and no children, text, people or
         camera (wrappers, captions, scenes, shadows and veils are not props)
  faces  the expression names (rig Expr) written in the shots that reach a character
A suggestion is a starting point: Claude checks and edits episode/design.tsx before `design build`."""
import json
import re
from pathlib import Path

from filmcheck import design

ROOT = Path(__file__).resolve().parents[2]
UPPER = re.compile(r"^[A-Z][A-Z0-9_]*$")
PASCAL = re.compile(r"^[A-Z][a-z0-9]+[A-Za-z0-9]*$")
LOOKISH = re.compile(r"\b(adult|elder|inkLook)\(|:\s*Look\b|\b(hair|skin|hood|shirt|jacket|hairdo|top|eyes|cheek)\s*:")
ALIAS = re.compile(r"^(?:export\s+)?const\s+\w+\s*(?::\s*\w+\s*)?=\s*([A-Z][A-Z0-9_]*)\s*;")
TOKEN = re.compile(r"[\w$]+")
COMPONENT = re.compile(r"React\.FC|=>\s*\(\s*<|return\s*\(\s*<|<g\b|<svg\b")
NIGHT = re.compile(r"\b(night|dark|NIGHT)\b")
FC_OPEN = re.compile(r"React\.FC<\s*\{")
PROP_KEY = re.compile(r"(\w+)\??\s*:\s*([\w.]+)?")
NOT_OBJECT = {"children", "txt", "text", "lines", "people", "set", "id", "len"}
CAMERA_TYPES = {"Cam", "Camera"}
PROP_MAX_SHARE = 0.6
PROP_CAP = 24


def expr_names() -> list:
    src = (ROOT / "tools" / "remotion" / "kit" / "rig.tsx").read_text(encoding="utf-8")
    m = re.search(r"export type Expr\s*=([^;]+);", src)
    return re.findall(r"'(\w+)'", m.group(1)) if m else []


def _decls(doc: dict) -> dict:
    """{name: {"file", "text", "exported"}} of every helper file (not shots, index, parts, design)."""
    F = design._rm()
    out = {}
    for f in F.code_files(doc):
        if f.name in F.CORE_CODE or f.name == F.DESIGN_FILE:
            continue
        decls, _ = F._split_top(f.read_text(encoding="utf-8"))
        for name, text in decls:
            out.setdefault(name, {"file": f.stem, "text": text, "exported": text.lstrip().startswith("export")})
    return out


def objectlike(text: str) -> bool:
    """A component drawn as an object: placed and sized, not a wrapper, caption, scene or overlay."""
    m = FC_OPEN.search(text[:800])
    if not m:
        return False
    depth, i, top = 1, m.end(), []
    while i < len(text) and depth:                 # the top level of the props type only (h: { x; y } stays one key)
        ch = text[i]
        depth += ch == "{"
        depth -= ch == "}"
        if depth == 1 and ch != "}":
            top.append(ch)
        i += 1
    pairs = PROP_KEY.findall("".join(top))
    if any(t in CAMERA_TYPES for _, t in pairs):
        return False
    keys = {k for k, _ in pairs}
    placed = {"x", "y"} <= keys or "h" in keys
    return placed and bool(keys & {"s", "r"}) and not keys & NOT_OBJECT


def find(d: Path) -> dict:
    """{"cast": [...], "sets": [...], "props": [...]}: items {item, file, uses, expressions?, variants?}."""
    F = design._rm()
    doc = design._doc(d)
    h = F.helpers(doc)
    dec = _decls(doc)
    src = (doc["dir"] / "episode" / "shots.tsx").read_text(encoding="utf-8")
    pat = re.compile(r"^export const (S[0-9]{1,3}[a-z]?)\b", re.M)
    hits = list(pat.finditer(src))
    reach, text = {}, {}
    for i, m in enumerate(hits):
        block = src[m.start():hits[i + 1].start() if i + 1 < len(hits) else len(src)]
        names = F._reach(block, h)
        reach[m.group(1)] = set(names)
        # the shot's own words: its block and the shot-id declarations it reaches (coin-flip keeps shots in k01.tsx …)
        text[m.group(1)] = block + "".join(dec[n]["text"] for n in names if n in dec and F._SHOT_ID.fullmatch(n))
    shots = list(reach)
    users = {}     # a shot uses a name it writes, or one its own helpers write (the full reach follows shared tables)
    for s, names in reach.items():
        own = set(TOKEN.findall(F._COMMENTS.sub("", text[s]))) & names
        near = own | {x for n in own if not F._SHOT_ID.fullmatch(n) for x in h["deps"].get(n, ())}   # one step deeper
        for n in near:
            users.setdefault(n, []).append(s)
    looks = {n for n, i in dec.items() if len(n) > 1 and UPPER.match(n) and LOOKISH.search(i["text"][:600])}
    # export const YOU = HERO; → YOU is a look too (HERO may come from the kit, so any UPPER_CASE target counts)
    looks |= {n for n, i in dec.items() if len(n) > 1 and UPPER.match(n) and ALIAS.match(i["text"].strip())}
    exprs = expr_names()
    cast, sets, props = [], [], []
    for n, us in users.items():
        info = dec.get(n)
        if not info or not info["exported"] or F._SHOT_ID.fullmatch(n):
            continue
        if n in looks:
            faces = sorted({e for s in us for e in exprs if f"'{e}'" in text[s] or f'"{e}"' in text[s]},
                           key=exprs.index)
            cast.append({"item": n, "file": info["file"], "uses": us, "expressions": faces})
        elif PASCAL.match(n) and n.endswith("Set"):
            night = any(NIGHT.search(text[s]) for s in us)
            sets.append({"item": n, "file": info["file"], "uses": us, "variants": ["day", "night"] if night else ["day"]})
        elif PASCAL.match(n) and COMPONENT.search(info["text"]) and objectlike(info["text"]) \
                and 2 <= len(us) <= max(2, PROP_MAX_SHARE * len(shots)):
            props.append({"item": n, "file": info["file"], "uses": us})
    key = lambda r: (-len(r["uses"]), r["item"])  # noqa: E731
    return {"stage": find_stage(d, shots), "cast": sorted(cast, key=key), "sets": sorted(sets, key=key), "props": sorted(props, key=key)[:PROP_CAP],
            "shots": len(shots)}


# ---------- films of stage scenes (specs/086) ----------
CAST_KEY = re.compile(r"^  (?:'([\w-]+)'|(\w+)):\s*\{", re.M)
PLACE = re.compile(r"\bplace:\s*'([^']+)'")


def mouths() -> list:
    src = (ROOT / "tools" / "remotion" / "kit" / "stage" / "face.ts").read_text(encoding="utf-8")
    return list(dict.fromkeys(re.findall(r"case '(\w+)'", src[src.index("export function mouth("):src.index("throw new Error(`no mouth")])))


def find_stage(d: Path, shots: list) -> dict:
    """{"cast": [{item, uses, expressions}], "sets": [{item, uses, view}]} from episode/stage/; empty lists without it."""
    st = Path(d) / "episode" / "stage"
    text = {s: (st / f"{s}.tsx").read_text(encoding="utf-8") for s in shots if (st / f"{s}.tsx").is_file()}
    who = CAST_KEY.findall((st / "cast.ts").read_text(encoding="utf-8")) if text and (st / "cast.ts").is_file() else []
    cast, places = [], {}
    for n in (a or b for a, b in who):
        us = [s for s, x in text.items() if re.search(rf"(?<![\w.']){re.escape(n)}\s*:|'{re.escape(n)}'\s*:", x)]
        if us:
            cast.append({"item": n, "uses": us, "expressions": [m for m in mouths() if any(f"'{m}'" in text[s] for s in us)]})
    plates = Path(d) / "episode" / "plates.ts"
    drawn = plates.read_text(encoding="utf-8") if plates.is_file() else ""
    for s, x in text.items():
        if m := PLACE.search(x):
            places.setdefault(m.group(1), []).append(s)
    sets = [{"item": p, "uses": us, "view": next((f"stage_{s}" for s in us if f"stage_{s}" in drawn), None)} for p, us in places.items()]
    kit = "stage2" if who and re.search(r"engine/stage2['\"]", (st / "cast.ts").read_text(encoding="utf-8")) else "stage"   # specs/092
    return {**({"kit": kit} if cast else {}), "cast": sorted(cast, key=lambda r: (-len(r["uses"]), r["item"])), "sets": sorted(sets, key=lambda r: (-len(r["uses"]), r["item"]))}


def _label(n: str) -> str:
    n = re.sub(r"Set$", "", n)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", n).replace("_", " ").strip().title() if not UPPER.match(n) else n


def write_tsx(found: dict) -> str:
    """The first episode/design.tsx for what find() returned."""
    imports, lines, k = {}, [], 0

    def sheet(group, name, item, body, variant=None):
        nonlocal k
        k += 1
        v = f", variant: '{variant}'" if variant else ""
        lines.append(f"  {{ id: 'D{k}', group: '{group}', name: {json.dumps(name)}, item: '{item}'{v}, C: () => {body} }},")

    for grp in ("cast", "sets", "props"):
        for r in found[grp]:
            imports.setdefault(r["file"], set()).add(r["item"])
    cast = found["cast"]
    if cast:
        roster = ", ".join(f"{{ name: '{r['item']}', draw: who({r['item']}) }}" for r in cast)
        sheet("cast", "Cast line-up", "*", f"<CastLineup cast={{[{roster}]}} />", "lineup")
        for r in cast:
            sheet("cast", f"{r['item']}: turnaround", r["item"], f"<CastTurn name='{r['item']}' draw={{who({r['item']})}} />", "turn")
            if r.get("expressions"):
                faces = ", ".join(f"'{e}'" for e in r["expressions"])
                sheet("cast", f"{r['item']}: expressions", r["item"],
                      f"<ExprRow name='{r['item']}' draw={{who({r['item']})}} faces={{[{faces}]}} />", "expressions")
    for r in found["sets"]:
        for v in r["variants"]:
            extra = ", night: true" if v == "night" else ""
            nm = _label(r["item"]) + (" (night)" if v == "night" else "")
            sheet("sets", nm, r["item"], f"<SetPlate name={json.dumps(nm)} uses={{{len(r['uses'])}}}>"
                  f"{{React.createElement({r['item']} as any, {{ t: 0, len: 30, f: 0{extra} }})}}</SetPlate>", v)
    for r in found["props"]:
        sheet("props", _label(r["item"]), r["item"],
              f"<PropSheet name={json.dumps(_label(r['item']))} uses={{{len(r['uses'])}}} "
              f"draw={{(x, y, s) => React.createElement({r['item']} as any, {{ x, y, s, scale: s, t: 0 }})}} />")
    st = found.get("stage") or {"cast": [], "sets": []}
    head = ""
    if st["cast"]:
        head += ("import { CAST } from './stage/cast';\n"
                 "import { StageFaces, StageLineup, StageTurn } from '../../engine/" + st.get("kit", "stage") + "/sheets';\n")
        sheet("cast", "Cast line-up", "*", "<StageLineup cast={CAST} />", "lineup")
        for r in st["cast"]:
            who = f"CAST[{json.dumps(r['item'])}]"
            sheet("cast", f"{r['item']}: turnaround", r["item"], f"<StageTurn name={json.dumps(r['item'])} who={{{who}}} />", "turn")
            if r["expressions"]:
                sheet("cast", f"{r['item']}: expressions", r["item"],
                      f"<StageFaces name={json.dumps(r['item'])} who={{{who}}} faces={{{json.dumps(r['expressions'])}}} />", "expressions")
    if any(r["view"] for r in st["sets"]):
        head += "import { Stage } from '../../engine/stage';\nimport * as P from './plates';\n"
    for r in st["sets"]:                                      # a place is seen once one of its scenes is drawn (stage --draft)
        if r["view"]:
            sheet("sets", _label(r["item"]), r["item"], f"<SetPlate name={json.dumps(_label(r['item']))} uses={{{len(r['uses'])}}}>"
                  f"<Stage view={{P.{r['view']}}} t={{0}} /></SetPlate>")
    imp = head + "".join(f"import {{ {', '.join(sorted(v))} }} from './{f}';\n" for f, v in sorted(imports.items()))
    return ("// The Design step of this film (specs/076): model sheets drawn with the film's own code.\n"
            "// Written by `design suggest`: check every sheet. Draw people the way the film does (replace `who` with\n"
            "// the film's own drawer), give props their real size, and keep only what the film repeats.\n"
            "import React from 'react';\n"
            "import { Hero, standAt } from '../../engine';\n"
            "import { Sheet, DrawWho, CastLineup, CastTurn, ExprRow, SetPlate, PropSheet } from '../../engine/design';\n"
            + imp +
            "\nconst who = (look: any): DrawWho => (x, y, s, p = {}) => <Hero pose={standAt(x, y, s, p)} look={look} />;\n\n"
            "export const DESIGN: Sheet[] = [\n" + "\n".join(lines) + "\n];\n")


def suggest(d: Path, write: bool = False, force: bool = False) -> dict:
    d = Path(d)
    found = find(d)
    if write:
        if design.exists(d) and not force:
            raise design.DesignError("episode/design.tsx exists: edit it, or add --force to write it again")
        design.tsx(d).write_text(write_tsx(found), encoding="utf-8")
        items = [{"group": g, **{k: v for k, v in r.items()}} for g in ("cast", "sets", "props") for r in found[g] + found["stage"].get(g, [])]
        design.ddir(d).mkdir(parents=True, exist_ok=True)
        (design.ddir(d) / "plan.json").write_text(json.dumps({"made_at": design.now(), "shots": found["shots"], "items": items},
                                                             indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return found
