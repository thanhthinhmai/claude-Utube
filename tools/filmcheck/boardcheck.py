"""The Board's check list (specs/045 FR-003, data-model "BoardShot", research R10).

Eleven items per key frame plus the picture traps of tools/ae/TRAPS.md. Six items block sending the Board, five remind.
Some items are measured by the studio (machine); the rest are looked at by Claude, who records each one with
`sh bin/studio board check <film> S# --item <id> --pass | --fail "<what>" [--at x,y]`.
Pure Python, standard library only."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRAPS = ROOT / "tools" / "ae" / "TRAPS.md"

# id: (level, machine-measured, what to look for)
ITEMS = {
    "perspective":     ("block", False, "the perspective holds: floor, walls, furniture and people share one horizon"),
    "float_or_shadow": ("block", False, "nothing floats: every standing thing touches the ground with a contact shadow"),
    "hands_face_hero": ("block", False, "hands and face are not hidden, and the main character is the strongest thing in the frame"),
    "continuity":      ("block", False, "continuity with the shots before and after (side, direction, props, clothes, light)"),
    "same_size_angle": ("block", True,  "the shot does not repeat the size and angle of the shot next to it"),
    "our_character":   ("block", False, "the character is our approved rig (Cast), not another look"),
    "read_1s":         ("remind", False, "the idea reads in one second"),
    "light_source":    ("remind", False, "the light comes from a source you can see or guess"),
    "depth":           ("remind", False, "there is depth: foreground, middle, background"),
    "enough_objects":  ("remind", False, "the place has enough things in it (20 or more in a wide shot)"),
    "little_text":     ("remind", True,  "little text on screen"),
}
BLOCK = tuple(k for k, v in ITEMS.items() if v[0] == "block")

# specs/073: a Remotion film's Board checks its flipbooks with the 11 What If points (tools/remotion/refs/look.md) and
# four physical-sense points; the 11 are written through to selfcheck.json so the render gate keeps one source.
RM_ITEMS = {
    "read":        ("remind", False, "the idea reads in one second"),
    "sizes":       ("remind", False, "the size and angle change from the shot before"),
    "light":       ("remind", False, "the light comes from a source you can see or guess"),
    "pop":         ("remind", False, "the subject pops from the background"),
    "depth":       ("remind", False, "there is depth: foreground, middle, background"),
    "full":        ("block",  False, "the frame is full: no empty edge, nothing cut wrongly"),
    "perspective": ("block",  False, "one horizon for floor, furniture and people"),
    "acting":      ("block",  False, "the body and face act the line, and move across the flipbook"),
    "continuity":  ("block",  False, "continuity with the shots before and after (side, direction, props, clothes)"),
    "text":        ("remind", False, "little text on screen, readable"),
    "ours":        ("block",  False, "our characters and our world, not another look"),
    "contact":     ("block",  False, "who sits, stands or leans touches what holds them (seat, bed, floor), no floating"),
    "cause":       ("block",  False, "an object moves only when a hand, a body or a force moves it (a coin is tossed by a hand)"),
    "task":        ("block",  False, "work is done the real way (washing in the sink, scrubbing, writing, flipping)"),
    "place":       ("block",  False, "furniture and fixtures are where they belong (sink in the counter, dishes in the sink)"),
}
RM_WHATIF = ("read", "sizes", "light", "pop", "depth", "full", "perspective", "acting", "continuity", "text", "ours")


def items_for(engine: str = "ae", path: Path = None) -> dict:
    """The check items of a Board: AE key frames or Remotion flipbooks."""
    return dict(RM_ITEMS) if engine == "remotion" else all_items(path)


def base_items(engine: str = "ae") -> dict:
    """The items every shot must have (without the reminder traps)."""
    return RM_ITEMS if engine == "remotion" else ITEMS
TEXT_LAYERS_MAX = 2                      # more text layers than this in one shot is a reminder
OBJECTS_MIN = 20                         # FR-014: a wide Blender shot has at least 20 things
FG_BLUR_RANGE = (0.20, 0.50)             # US3: about one shot in three has a blurred foreground


class BoardCheckError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def traps(path: Path = None) -> dict:
    """{"trap:<slug>": (level, False, title)} for every picture trap of TRAPS.md (group "hình")."""
    p = Path(path or TRAPS)
    try:
        text = p.read_text(encoding="utf-8")
    except OSError:
        return {}
    out = {}
    for m in re.finditer(r"^## ([a-z0-9-]+): (.+?)\n(.*?)(?=^## |\Z)", text, re.M | re.S):
        slug, title, body = m.group(1), m.group(2).strip(), m.group(3)
        g = re.search(r"^Nhóm:\s*(.+)$", body, re.M)
        if g and "hình" in g.group(1):
            out[f"trap:{slug}"] = ("remind", False, title)
    return out


def all_items(path: Path = None) -> dict:
    return {**ITEMS, **traps(path)}


def level(item: str, path: Path = None, engine: str = "ae") -> str:
    it = items_for(engine, path).get(item)
    if not it:
        names = ", ".join(base_items(engine)) + ("" if engine == "remotion" else " or trap:<slug>")
        raise BoardCheckError("bad_item", f"unknown item \"{item}\" (one of {names})")
    return it[0]


# ---------- machine checks ----------
SIZE_ORDER = ("ews", "ws", "ms", "mcu", "cu", "ecu")


def _plan(doc: dict, sid: str) -> dict:
    return (doc.get("shot_plan") or {}).get(sid) or {}


def same_size_angle(doc: dict, sid: str):
    """(ok, note): the shot repeats neither neighbour's size and angle (both known)."""
    shots = list(doc.get("shots") or [])
    if sid not in shots:
        return True, ""
    i = shots.index(sid)
    me = _size_height(_plan(doc, sid))
    if not me[0]:
        return True, "no size in the plan"
    for j in (i - 1, i + 1):
        if 0 <= j < len(shots):
            if _size_height(_plan(doc, shots[j])) == me:
                return False, f"same size ({me[0]}) and angle ({me[1]}) as {shots[j]}"
    return True, ""


def _size_height(p: dict) -> tuple:
    """(size, camera height) of a shot plan: the chosen angle of specs/043 (shot_plan.<S>.angle, an object) wins over
    the plan's own size and cam_height; no height = eye level."""
    a = p.get("angle") if isinstance(p.get("angle"), dict) else {}
    return (a.get("size") or p.get("size"), a.get("height") or p.get("cam_height") or "eye")


def text_layers(d: Path, doc: dict, sid: str) -> int:
    """Text layers the shot's AE code adds (CU.text / addText / TextLayer calls inside CU.shot<N>)."""
    n = 0
    pat = re.compile(rf"CU\.shot{re.escape(sid[1:])}\s*=\s*function(.*?)(?=\nCU\.shot\d+\s*=\s*function|\Z)", re.S)
    for f in doc.get("ae_files") or []:
        p = Path(d) / "ae" / f
        if not p.is_file():
            continue
        m = pat.search(p.read_text(encoding="utf-8", errors="replace"))
        if m:
            n += len(re.findall(r"\b(?:CU\.text|CU\.label|CU\.caption|addText|addBoxText)\s*\(", m.group(1)))
    return n


def world(d: Path, sid: str):
    """blender/check/S#.json of `blender check`, or None."""
    try:
        return json.loads((Path(d) / "blender" / "check" / f"{sid}.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def machine(d: Path, doc: dict, sid: str, engine: str = "ae") -> dict:
    """{item: CheckResult} for what the studio measures itself."""
    out = {}
    ok, note = same_size_angle(doc, sid)
    out["same_size_angle"] = {"ok": ok, "note": note}
    if engine == "ae":
        n = text_layers(d, doc, sid)
        out["little_text"] = {"ok": n <= TEXT_LAYERS_MAX, "note": f"{n} text layer(s)" if n > TEXT_LAYERS_MAX else ""}
    w = world(d, sid) if engine == "blender" else None
    if w:
        un = w.get("unshadowed") or []
        if un:                                         # FR-003: a missing contact shadow blocks
            out["float_or_shadow"] = {"ok": False, "note": "no contact shadow: " + ", ".join(un[:6])}
        lights = [x["name"] for x in w.get("lights") or [] if not x.get("visible_source")]
        out["light_source"] = {"ok": not lights, "note": ("light without a visible source: " + ", ".join(lights[:4])) if lights else ""}
        if w.get("wide"):
            n = int(w.get("objects") or 0)
            out["enough_objects"] = {"ok": n >= OBJECTS_MIN, "note": f"{n} objects (wide shot wants ≥ {OBJECTS_MIN})" if n < OBJECTS_MIN else ""}
    # an item Claude also looks at is only settled by the machine when it fails (a pass still needs Claude's look)
    out = {k: r for k, r in out.items() if ITEMS[k][1] or not r["ok"]}
    for k, r in out.items():
        r.update({"level": ITEMS[k][0], "at": None, "by": "machine"})
    return out


def fg_blur_share(d: Path, doc: dict) -> tuple:
    """(share, checked) of Blender shots with a blurred foreground, from blender/check/*.json."""
    rows = [world(d, s) for s in doc.get("shots") or []]
    rows = [r for r in rows if r]
    if not rows:
        return None, 0
    return sum(1 for r in rows if r.get("foreground_blur")) / len(rows), len(rows)
