"""The Design step of a Remotion film in the full workflow (specs/076 US1): model sheets of the cast, the sets and
the props, drawn with the film's own code and approved per group on the app.

  episode/design.tsx   export const DESIGN: Sheet[] (contracts/design-tsx.md); the stage registers <Id>Design
  design/plan.json     what `design suggest` found: items, the shots that use them, expressions, variants
  design/design.json   built sheets: {sheets: {D1: {png, small, src_sha, built_at, group, name, item}}}
  design/D#.png, design/small/D#.jpg
  design/notes.json    pins on the sheets (pins.Book), pictures in design/note-images/
  design/.approved/<group>.json   grey copies of the approved sheets (picapprove)

Approval: checks.json → reviews.approved["design@<group>"]; a group's fingerprint = its sheets' src_sha + open notes.
An edit that does not change any sheet's picture keeps the approval (picapprove.carry)."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

from filmcheck import picapprove, pins, shotnotes

HERE = Path(__file__).resolve().parent
GROUPS = ("cast", "sets", "props")
LABEL = {"cast": "Cast", "sets": "Sets", "props": "Props"}
KEY = "design@{}"
NOTES = pins.Book("design/notes.json", "sheets")
IMG_DIR = "design/note-images"
SMALL_W = 960


class DesignError(Exception):
    def __init__(self, message: str, code: str = "bad", exit_code: int = None):
        super().__init__(message)
        self.message, self.code = message, code
        self._exit = exit_code if exit_code is not None else {"bad": 2, "engine": 3, "software": 3, "base": 4}.get(code, 1)

    def exit_code(self) -> int:
        return self._exit


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _rm():
    p = str(HERE.parent / "remotion")
    if p not in sys.path:
        sys.path.insert(0, p)
    import film as rmfilm
    return rmfilm


def ddir(d: Path) -> Path:
    return Path(d) / "design"


def tsx(d: Path) -> Path:
    return Path(d) / "episode" / "design.tsx"


def exists(d: Path) -> bool:
    return tsx(d).is_file()


# ---------- the sheets declared in design.tsx ----------
_ENTRY = re.compile(r"\{\s*id:\s*['\"](D\d{1,3})['\"]")
_FIELD = lambda k: re.compile(k + r"""\s*:\s*(['"])(.*?)\1""")      # noqa: E731
_T = re.compile(r"\bt\s*:\s*([0-9.]+)")
_ARRAY = re.compile(r"export const DESIGN\b[^=]*=\s*\[")


def _entries(src: str) -> list:
    """[(id, text)] of the DESIGN array, in order."""
    m = _ARRAY.search(src)
    if not m:
        raise DesignError("episode/design.tsx needs `export const DESIGN: Sheet[] = [ … ]`")
    body = src[m.end():]
    hits = list(_ENTRY.finditer(body))
    out = []
    for i, h in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(body)
        out.append((h.group(1), body[h.start():end]))
    return out


def sheets(d: Path) -> list:
    """[{id, group, name, item, variant, t}] in order. DesignError on a bad declaration."""
    if not exists(d):
        return []
    src = tsx(d).read_text(encoding="utf-8")
    out, seen = [], set()
    for sid, text in _entries(src):
        g = (_FIELD("group").search(text) or [None, None, ""])[2]
        if g not in GROUPS:
            raise DesignError(f"design.tsx {sid}: group must be cast, sets or props")
        if sid in seen:
            raise DesignError(f"design.tsx: {sid} twice")
        seen.add(sid)
        name = (_FIELD("name").search(text) or [None, None, sid])[2]
        item = (_FIELD("item").search(text) or [None, None, ""])[2]
        var = _FIELD("variant").search(text)
        t = _T.search(text)
        out.append({"id": sid, "group": g, "name": name, "item": item, "variant": var.group(2) if var else None,
                    "t": float(t.group(1)) if t else 0.0})
    return out


def _doc(d: Path) -> dict:
    F = _rm()
    try:
        return F.load(Path(d))
    except F.RmError as e:
        raise DesignError(e.message) from None


_SHAS: dict = {}               # (film, episode key, kit files' size and time) → src_shas: a page asks ~14 times


def src_shas(d: Path, doc: dict = None) -> dict:
    """{sheet: hash of its entry + every declaration it reaches (film helpers and design.tsx's own) + the kit}."""
    if not exists(d):
        return {}
    F = _rm()
    from filmcheck import board
    try:
        key = (str(Path(d).resolve()), board._rm_key(Path(d)),
               tuple((str(f), st.st_size, st.st_mtime_ns) for f in sorted(F.KIT.rglob("*.ts*")) for st in (f.stat(),)))
    except OSError:
        key = None
    if key is not None and key in _SHAS:
        return dict(_SHAS[key])
    out = _src_shas(d, doc, F)
    if key is not None and board.settled(key[2]) and str(key[1]) in board._RM_KEYS.values():   # settled episode and kit
        if len(_SHAS) > 50:
            _SHAS.clear()
        _SHAS[key] = dict(out)
    return out


def _uses(F, text: str, names) -> set:
    """Names a block of design.tsx uses. A shot id ("S5") there is data (the keys and timeline of the film the sheets
    were carried from), not the film's own S5, unless the block draws it: <S5, S5(, createElement(S5. Without this,
    fixing S5 made every Cast and Sets sheet stale (coin-flip, 2026-12-18)."""
    got = F._words(text, names)
    ids = {n for n in got if F._SHOT_ID.fullmatch(n)}
    drawn = {n for n in ids if re.search(rf"<{n}\b|(?<![\w$\"']){n}\s*\(|createElement\(\s*{n}\b", text)}
    return got - ids | drawn


def _src_shas(d: Path, doc, F) -> dict:
    doc = doc or _doc(d)
    h = F.helpers(doc)
    src = tsx(d).read_text(encoding="utf-8")
    own, _ = F._split_top(src)
    decls = dict(h["decls"])
    deps = {k: set(v) for k, v in h["deps"].items()}
    for name, text in own:
        if name == "DESIGN":
            continue
        decls[name] = hashlib.sha256(text.encode()).hexdigest()[:12]
    names = set(decls)
    for name, text in own:
        if name != "DESIGN":
            deps[name] = _uses(F, text, names) - {name}
    hh = {"decls": decls, "deps": deps}
    kit = F.hashes(doc)["kit_hash"] + F._hash_files([F.DESIGN_KIT])
    stage = F.stage_sheets(doc)                        # specs/086: the figures of stage scenes are drawn by kit/stage
    out = {}
    for sid, text in _entries(src):
        top = _uses(F, text, names)
        seen = set(top)
        todo = list(top)
        while todo:                                    # F._reach, from the names this sheet really uses
            for m in hh["deps"].get(todo.pop(), ()):
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
        dep = "".join(f"|{n}:{decls[n]}" for n in sorted(seen))
        if stage and re.search(r"\bCAST\b", text):
            dep += "|stage:" + stage
        out[sid] = hashlib.sha256((text + dep + kit).encode()).hexdigest()[:12]
    return out


# ---------- built sheets ----------
def load(d: Path) -> dict:
    try:
        b = json.loads((ddir(d) / "design.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        b = {}
    b.setdefault("sheets", {})
    b.setdefault("rounds", {})
    return b


def save(d: Path, b: dict) -> None:
    ddir(d).mkdir(parents=True, exist_ok=True)
    shotnotes.write_atomic(ddir(d) / "design.json", (json.dumps(b, indent=1, ensure_ascii=False) + "\n").encode())


def stale(d: Path, shas: dict = None, b: dict = None) -> list:
    shas = src_shas(d) if shas is None else shas
    b = b or load(d)
    return [s for s, h in shas.items() if (b["sheets"].get(s) or {}).get("src_sha") != h
            or not (Path(d) / ((b["sheets"].get(s) or {}).get("png") or "-")).is_file()]


def default_draw(d: Path, jobs: list) -> str:
    """Render the <Id>Design frames on the GPU; returns the renderer mode ("gpu" or "software")."""
    F = _rm()
    import engine
    doc = _doc(d)
    br = engine.browser(doc)
    engine.run(doc, jobs, br, comp=engine.comp_id(doc) + "Design")
    return "software" if br["renderer"] == "software" else "gpu"


def _undrawn(d: Path) -> dict:
    F = _rm()
    import plates
    try:
        return plates.undrawn(_doc(d))
    except F.RmError as e:
        raise DesignError(e.message) from None


def build(d: Path, want=None, group: str = None, say=print, draw=None, force: bool = False) -> dict:
    """Draw the named sheets (default: every changed one). {"built": [...], "unchanged": [...], "skipped": {sheet: views
    of Blender it shows that are not drawn yet}, "seconds"}."""
    d = Path(d)
    t0 = time.time()
    sh = sheets(d)
    if not sh:
        raise DesignError(f"no model sheets yet (sh bin/studio design suggest {d.name} --write, then edit episode/design.tsx)")
    order = [s["id"] for s in sh]
    shas = src_shas(d)
    b = load(d)
    if want:
        bad = [x for x in want if x not in order]
        if bad:
            raise DesignError(f"no sheet {', '.join(bad)} (sheets: {', '.join(order)})")
        todo = list(want)
    else:
        pool = [s["id"] for s in sh if not group or s["group"] == group]
        todo = pool if force else [x for x in stale(d, shas, b) if x in pool]
    same = [x for x in order if x not in todo and (not group or next(s for s in sh if s["id"] == x)["group"] == group)]
    skipped = {s: n for s, n in _undrawn(d).items() if s in todo} if todo else {}     # specs/089: only these wait for Blender
    todo = [s for s in todo if s not in skipped]
    if todo:
        out = ddir(d)
        (out / "small").mkdir(parents=True, exist_ok=True)
        jobs = [{"kind": "still", "frame": order.index(s), "out": str(out / f"{s}.png"), "scale": 1} for s in todo]
        say(f"… drawing {len(jobs)} model sheet(s) on the GPU")
        try:
            mode = (draw or default_draw)(d, jobs)
        except Exception as e:               # noqa: BLE001 (RmError: software, deps, type errors)
            code = getattr(e, "code", "")
            raise DesignError(getattr(e, "message", str(e)), "software" if code in ("software", "deps") else "check") from None
        if mode == "software":
            raise DesignError("the sheets were drawn in software, not on the GPU: stop and ask the owner", "software")
        from PIL import Image
        meta = {s["id"]: s for s in sh}
        for s in todo:
            png = out / f"{s}.png"
            if not png.is_file():
                raise DesignError(f"{s}: not drawn", "check")
            im = Image.open(png).convert("RGB")
            im.resize((SMALL_W, round(im.height * SMALL_W / im.width))).save(out / "small" / f"{s}.jpg", quality=86)
            b["sheets"][s] = {"png": f"design/{s}.png", "small": f"design/small/{s}.jpg", "src_sha": shas.get(s),
                              "built_at": now(), "group": meta[s]["group"], "name": meta[s]["name"], "item": meta[s]["item"]}
    for gone in [x for x in b["sheets"] if x not in order]:
        b["sheets"].pop(gone)
    save(d, b)
    return {"built": todo, "unchanged": same, "skipped": skipped, "seconds": round(time.time() - t0, 1)}


# ---------- groups, approvals ----------
def _plan(d: Path) -> dict:
    try:
        return json.loads((ddir(d) / "plan.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def uses_of(d: Path) -> dict:
    """{item: [shots]} from design/plan.json."""
    return {it["item"]: it.get("uses") or [] for it in _plan(d).get("items") or [] if it.get("item")}


def open_notes(d: Path) -> dict:
    try:
        return NOTES.open_by(d)
    except pins.PinError:
        return {}


def _aux(d: Path, ids: list) -> str:
    opn = {s: [[n.get("id"), n.get("text")] for n in ns] for s, ns in open_notes(d).items() if s in ids}
    return hashlib.sha256(json.dumps([ids, opn], sort_keys=True).encode()).hexdigest()[:16]


def group_ids(d: Path, group: str, sh: list = None) -> list:
    return [s["id"] for s in (sh if sh is not None else sheets(d)) if s["group"] == group]


def fingerprint(d: Path, group: str = None, shas: dict = None) -> str:
    """A group's fingerprint (its sheets' code and open notes); without group, the whole step's."""
    d = Path(d)
    if not exists(d):
        return ""
    shas = src_shas(d) if shas is None else shas
    sh = sheets(d)
    if group is None:
        return hashlib.sha256("".join(fingerprint(d, g, shas) for g in GROUPS).encode()).hexdigest()[:16]
    ids = group_ids(d, group, sh)
    return hashlib.sha256(json.dumps([[s, shas.get(s)] for s in ids]).encode() + _aux(d, ids).encode()).hexdigest()[:16]


def _snap_path(d: Path, group: str) -> Path:
    return ddir(d) / ".approved" / f"{picapprove.safe(group)}.json"


def _pics(d: Path, ids: list, shas: dict, b: dict) -> dict:
    """{sheet: png} for sheets drawn from the current code; None for the others."""
    out = {}
    for s in ids:
        row = b["sheets"].get(s) or {}
        ok = row.get("png") and row.get("src_sha") == shas.get(s) and (Path(d) / row["png"]).is_file()
        out[s] = Path(d) / row["png"] if ok else None
    return out


def _approved(d: Path) -> dict:
    from filmcheck import points
    return points.load(Path(d))["approved"]


def group_state(d: Path, group: str, shas: dict = None, sh: list = None, b: dict = None, pending: bool = False) -> dict:
    """{state, new: [sheets added after approval], changed: [sheets whose picture differs], approved_at}.
    state: empty (no sheet in this group) · not_reached (not drawn) · ready · waiting · approved · stale."""
    d = Path(d)
    sh = sheets(d) if sh is None else sh
    ids = group_ids(d, group, sh)
    if not ids:
        return {"state": "empty", "new": [], "changed": [], "approved_at": None}
    shas = src_shas(d) if shas is None else shas
    b = b or load(d)
    fp = fingerprint(d, group, shas)
    a = _approved(d).get(KEY.format(group))
    new, changed = [], []
    if a:
        if a.get("fingerprint") == fp:
            return {"state": "approved", "new": [], "changed": [], "approved_at": a.get("at")}
        pics = _pics(d, ids, shas, b)
        snap = picapprove.load(_snap_path(d, group))
        if picapprove.carry(d, KEY.format(group), _snap_path(d, group), pics, _aux(d, ids), fp):
            return {"state": "approved", "new": [], "changed": [], "approved_at": a.get("at")}
        old = set((snap.get("pictures") or {}))
        new = [s for s in ids if s not in old]
        m = picapprove.matches(snap, {s: p for s, p in pics.items() if s in old})
        changed = [s for s, ok in m.items() if not ok]
        st = "waiting" if pending else ("ready" if new and not changed else "stale")
        return {"state": st, "new": new, "changed": changed, "approved_at": a.get("at")}
    if not any((b["sheets"].get(s) or {}).get("png") for s in ids):
        return {"state": "not_reached", "new": [], "changed": [], "approved_at": None}
    sent = (b.get("rounds") or {}).get(group) or {}
    st = "waiting" if pending or sent.get("sent_fp") == fp else "ready"
    return {"state": st, "new": [], "changed": [], "approved_at": None}


def items(d: Path, pending: bool = False) -> list:
    """[{id: group, label, state, approved_at, sheets, undrawn, new, changed}] for the workflow step."""
    d = Path(d)
    if not exists(d):
        return [{"id": g, "label": LABEL[g], "state": "not_reached", "approved_at": None} for g in GROUPS]
    sh, shas, b = sheets(d), src_shas(d), load(d)
    out = []
    for g in GROUPS:
        gs = group_state(d, g, shas, sh, b, pending)
        if gs["state"] == "empty":
            continue
        ids = group_ids(d, g, sh)
        out.append({"id": g, "label": LABEL[g], **gs, "sheets": ids,
                    "undrawn": [s for s in ids if not (b["sheets"].get(s) or {}).get("png")]})
    return out


def overall(d: Path, pending: bool = False) -> str:
    """The design point's state: approved when every group with sheets is."""
    d = Path(d)
    if not exists(d):
        return "not_reached"
    try:
        st = [i["state"] for i in items(d, pending)]
    except DesignError:
        return "ready"
    if st and all(s == "approved" for s in st):
        return "approved"
    if pending:
        return "waiting"
    if "stale" in st:
        return "stale"
    return "not_reached" if all(s == "not_reached" for s in st) else "ready"


def problems(d: Path, group: str) -> list:
    """Why a group cannot be approved: sheets not drawn from the current code."""
    shas = src_shas(d)
    b = load(d)
    ids = group_ids(d, group)
    why = [f"{s} is not drawn from the current code (sh bin/studio design build {Path(d).name} {s})"
           for s in ids if not _pics(d, [s], shas, b)[s]]
    opn = open_notes(d)
    noted = [s for s in ids if opn.get(s)]
    if noted:
        why.append(f"open notes on {', '.join(noted)}: send them to Claude first")
    return why


def approve(d: Path, group: str, base: str = None, source: str = "chat", by: str = "local") -> tuple:
    """(code, reasons): 0 approved · 1 the group cannot be approved · 4 base is not the group's fingerprint."""
    from filmcheck import points
    d = Path(d)
    if group not in GROUPS:
        return 2, [f"no group {group} (cast, sets, props)"]
    if not group_ids(d, group):
        return 1, [f"no {group} sheets"]
    shas = src_shas(d)
    fp = fingerprint(d, group, shas)
    if base is not None and base != fp:
        return 4, [f"the {group} sheets changed since they were shown: reload"]
    why = problems(d, group)
    if why:
        return 1, why

    def f(rv):
        rv["approved"][KEY.format(group)] = {"fingerprint": fp, "at": points.now(), "by": by or "local", "source": source}
        rv["rejected"].pop(KEY.format(group), None)
    points._save(d, f)
    ids = group_ids(d, group)
    picapprove.snapshot(_snap_path(d, group), {s: p for s, p in _pics(d, ids, shas, load(d)).items() if p}, _aux(d, ids))
    return 0, []


def approve_clean(d: Path, source: str = "chat", by: str = "local") -> tuple:
    done, why = [], []
    for it in items(d):
        if it["state"] == "approved":
            continue
        code, w = approve(d, it["id"], None, source, by)
        if code:
            why += [f"{it['id']}: {x}" for x in w[:3]]
        else:
            done.append(it["id"])
    return done, why


def send(d: Path, groups=None) -> dict:
    """A new round for the groups with changes (or the named ones)."""
    d = Path(d)
    shas = src_shas(d)
    sent = {}
    with shotnotes.locked(ddir(d) / "design.json"):
        b = load(d)
        for it in items(d):
            g = it["id"]
            if groups and g not in groups or it["state"] == "approved":
                continue
            why = problems(d, g)
            if why:
                raise DesignError(f"{g} cannot be sent: " + "; ".join(why[:4]), "check")
            row = b["rounds"].setdefault(g, {})
            row["round"] = int(row.get("round") or 0) + 1
            row["sent_at"], row["sent_fp"] = now(), fingerprint(d, g, shas)
            sent[g] = row["round"]
        save(d, b)
    return sent


def gate(d: Path) -> list:
    """[] when the step after Design may start; else one reason per group that waits."""
    d = Path(d)
    if not exists(d):
        return [f"no Design yet (sh bin/studio design suggest {d.name} --write, then design build)"]
    why = []
    for it in items(d):
        if it["state"] != "approved":
            why.append(f"Design {it['label']} is {it['state'].replace('_', ' ')} (approve it on the job page)")
    return why


# ---------- notes ----------
def notes_base(d: Path) -> str:
    return NOTES.base(d)


def notes_load(d: Path) -> dict:
    try:
        return NOTES.load(d)
    except pins.PinError:
        return NOTES.empty()


def image_path(d: Path, name: str) -> Path:
    if not isinstance(name, str) or not re.fullmatch(shotnotes.IMAGE_NAME, name):
        raise DesignError("bad picture name", "bad_image", 2)
    return Path(d) / IMG_DIR / name


def save_image(d: Path, data: bytes) -> str:
    import secrets
    if len(data) > shotnotes.MAX_IMAGE_BYTES:
        raise DesignError(f"the picture is larger than {shotnotes.MAX_IMAGE_BYTES // (1024 * 1024)} MB", "too_large", 2)
    ext = shotnotes.image_kind(data)
    if not ext:
        raise DesignError("only PNG, JPEG or WebP pictures", "bad_image", 2)
    while True:
        p = image_path(d, f"img-{secrets.token_hex(6)}.{ext}")
        if not p.exists():
            break
    shotnotes.write_atomic(p, data)
    return p.name


def note_add(d: Path, sheet: str, text: str, x=None, y=None, by: str = "owner", b: str = None, images=None) -> dict:
    try:
        NOTES.check_base(d, b)
        sheet = (sheet or "").strip().upper()
        if sheet not in [s["id"] for s in sheets(d)]:
            raise DesignError(f"no sheet {sheet or '?'}", "bad_sheet", 2)
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        imgs = list(images or [])
        if len(imgs) > shotnotes.MAX_IMAGES:
            raise DesignError(f"a note can have up to {shotnotes.MAX_IMAGES} pictures", "bad_image", 2)
        for im in imgs:
            if not image_path(d, im).is_file():
                raise DesignError(f"no picture {im}", "bad_image", 2)
        if imgs and not (text or "").strip():
            text = "(see the picture)"
        book = NOTES.load(d)
        n = NOTES.new(book, sheet, by=by, sheet=sheet, x=x, y=y, text=pins.text(text), **({"images": imgs} if imgs else {}))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise DesignError(e.message, e.code, e.exit_code()) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        doc = NOTES.load(d)
        for key, n in NOTES.all_notes(doc):
            if n.get("id") == nid:
                NOTES.delete(d, key, nid, b)
                return
    except pins.PinError as e:
        raise DesignError(e.message, e.code, e.exit_code()) from None
    raise DesignError(f"no note {nid}", "no_note", 2)


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(d, nid, text, done, b)
    except pins.PinError as e:
        raise DesignError(e.message, e.code, e.exit_code()) from None


def notes_summary(d: Path) -> str:
    by = open_notes(d)
    n = sum(len(v) for v in by.values())
    return f"{n} Design note{'' if n == 1 else 's'} on: {', '.join(sorted(by))}" if n else ""


def summary(d: Path, pending: bool = False) -> dict:
    """The app's Design block: groups with their sheets, notes."""
    d = Path(d)
    if not exists(d):
        return {"groups": {}, "state": "not_reached"}
    b, uses = load(d), uses_of(d)
    opn = open_notes(d)
    groups = {}
    for it in items(d, pending):
        rows = []
        for s in [x for x in sheets(d) if x["group"] == it["id"]]:
            row = b["sheets"].get(s["id"]) or {}
            rows.append({**s, "png": row.get("png"), "small": row.get("small"), "uses": len(uses.get(s["item"], [])),
                         "open_notes": len(opn.get(s["id"], [])), "new": s["id"] in it.get("new", []),
                         "changed": s["id"] in it.get("changed", [])})
        groups[it["id"]] = {**it, "fingerprint": fingerprint(d, it["id"]),
                            "round": ((b.get("rounds") or {}).get(it["id"]) or {}).get("round", 0), "sheets": rows}
    return {"groups": groups, "state": overall(d, pending)}
