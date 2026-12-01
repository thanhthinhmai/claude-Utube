"""blocking.json of an AE film (specs/043 data-model.md, contracts/blocking.md): the top view of each set.

Floor coordinates in metres of the Blender set (z up, floor z = 0). A view (camera direction) is frm, look, lens (mm on
a 36 mm film), the same numbers as a Blender plate (films/move-demo/plan/ls_plates.py); a person is a floor point `at`,
a facing vector `face` and a height `h`. The projection is the one of films/move-demo/plan/proj.py, so the same file
places the 2D rigs on the plates (angles place), checks the cuts (qc angles) and suggests angles (angles suggest).

Research R2–R5: the line of action of a shot, the side of a camera, the angle between two views on the floor, the
camera height from the pitch, and the shot size from the main person's height in the frame."""
import json
import math
from pathlib import Path

W, H = 1920, 1080
FILM_MM = 36.0
KID_M, KID_PX = 1.3, 1260.0          # ball@3: 1260 px from feet to head top for a 1.3 m kid at rig scale 1 (proj.py)
ON_LINE_M = 0.25                     # R2: a camera this close to the line stands on it
SIZES = ("ecu", "cu", "med", "wide", "huge")       # tight → loose; insert is apart
# R5: full-body person height / frame height. A ball@3 person is ~3.15 heads tall, so a medium (waist up) fills the
# frame at ~1.5 body heights and a close-up (head and shoulders) at ~2.6.
SIZE_EDGES = (("ecu", 3.6), ("cu", 1.9), ("med", 1.0), ("wide", 0.35), ("huge", 0.0))
SIZE_MID = {"ecu": 4.5, "cu": 2.6, "med": 1.4, "wide": 0.6, "huge": 0.25}


class BlockingError(Exception):
    """blocking.json cannot be used (exit code 2); the message names the shot or the key."""


def path(film_dir) -> Path:
    return Path(film_dir) / "blocking.json"


# ---------- vectors ----------
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross3(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def cross2(a, b): return a[0] * b[1] - a[1] * b[0]


def norm(a):
    n = math.sqrt(dot(a, a))
    if n < 1e-9:
        raise BlockingError(f"zero-length vector {list(a)}")
    return tuple(x / n for x in a)


class View:
    """One camera direction (a plate): frm, look, lens."""

    def __init__(self, name: str, frm, look, lens, plate=None):
        self.name, self.frm, self.look, self.lens, self.plate = name, tuple(frm), tuple(look), float(lens), plate
        self.f = self.lens / FILM_MM * W
        self.fw = norm(sub(self.look, self.frm))
        if abs(self.fw[2]) > 0.999:
            self.rt = (1.0, 0.0, 0.0)
        else:
            self.rt = norm(cross3(self.fw, (0, 0, 1)))
        self.up = cross3(self.rt, self.fw)

    @classmethod
    def of(cls, name: str, v: dict) -> "View":
        return cls(name, v["frm"], v["look"], v["lens"], v.get("plate"))

    def as_dict(self) -> dict:
        d = {"frm": [round(x, 3) for x in self.frm], "look": [round(x, 3) for x in self.look], "lens": round(self.lens, 1)}
        if self.plate:
            d["plate"] = self.plate
        return d

    @property
    def floor_dir(self):
        """The viewing direction on the floor (x, y), unit length."""
        return norm((self.fw[0], self.fw[1]))

    @property
    def pitch(self) -> float:
        """Degrees; negative looks down."""
        return math.degrees(math.asin(max(-1.0, min(1.0, self.fw[2]))))

    @property
    def height(self) -> str:
        """data-model: eye (|pitch| < 12°), high (down 12–50°), top (down > 50°), low (up > 8°)."""
        p = self.pitch
        if p < -50:
            return "top"
        if p <= -12:
            return "high"
        if p > 8:
            return "low"
        return "eye"

    def depth(self, p) -> float:
        return dot(sub(p, self.frm), self.fw)

    def project(self, p):
        d = sub(p, self.frm)
        zc = dot(d, self.fw)
        if zc <= 1e-6:
            return None
        return (W / 2 + self.f * dot(d, self.rt) / zc, H / 2 - self.f * dot(d, self.up) / zc)

    def person(self, at, h: float) -> dict:
        """Feet, head top and pixel height of a person standing at `at`; None behind the camera (contracts/blocking)."""
        foot3, head3 = (at[0], at[1], 0.0), (at[0], at[1], float(h))
        if self.depth(foot3) <= 0.3:
            return None
        ft, hd = self.project(foot3), self.project(head3)
        if ft is None or hd is None:
            return None
        return {"foot": ft, "head": hd, "px": ft[1] - hd[1]}

    def screen_side(self, vec2) -> float:
        """Signed: > 0 the floor vector points to screen right, < 0 to screen left (R4)."""
        v = norm(vec2)
        return dot((v[0], v[1], 0.0), self.rt)


def angle_between(a: View, b: View) -> float:
    """Degrees between two viewing directions on the floor (R3)."""
    c = max(-1.0, min(1.0, dot(a.floor_dir, b.floor_dir)))
    return math.degrees(math.acos(c))


def floor_dist(a: View, b: View) -> float:
    return math.hypot(a.frm[0] - b.frm[0], a.frm[1] - b.frm[1])


def size_of_ratio(r: float) -> str:
    for name, lo in SIZE_EDGES:
        if r >= lo:
            return name
    return "huge"


def size_step(a: str, b: str):
    """Levels moved at a cut on ecu…huge; None when one side is an insert or unknown."""
    if a not in SIZES or b not in SIZES:
        return None
    return SIZES.index(b) - SIZES.index(a)


# ---------- the film's blocking ----------
class Blocking:
    def __init__(self, doc: dict, shots: list):
        self.doc, self.shots = doc, list(shots)
        self.sets = doc.get("sets") or {}
        self.scenes = doc.get("scenes") or []
        self.shot_rows = doc.get("shots") or {}
        self.scene_of = {}
        for sc in self.scenes:
            for s in sc.get("shots") or []:
                self.scene_of[s] = sc

    def view(self, scene: dict, name: str) -> View:
        v = (self.sets.get(scene["set"]) or {}).get("views", {}).get(name)
        if v is None:
            raise BlockingError(f"view {name!r} is not in sets.{scene['set']}.views")
        return View.of(name, v)

    def views(self, set_id: str) -> dict:
        return {k: View.of(k, v) for k, v in ((self.sets.get(set_id) or {}).get("views") or {}).items()}

    def cast_at(self, scene: dict, shot: str) -> dict:
        """Positions in force at a shot: the scene's cast, then every shot's override up to this one (data-model)."""
        cast = {k: dict(v) for k, v in (scene.get("cast") or {}).items()}
        for s in scene.get("shots") or []:
            for who, ov in ((self.shot_rows.get(s) or {}).get("cast") or {}).items():
                cast.setdefault(who, {}).update(ov)
            if s == shot:
                break
        return cast

    def pair(self, scene: dict, shot: str):
        """R2: the main pair of a shot: the scene's pair, else the two people of a two-person scene, else the first two
        people in the frame."""
        if scene.get("pair"):
            return list(scene["pair"])
        cast = list((scene.get("cast") or {}).keys())
        if len(cast) == 2:
            return cast
        fr = (self.shot_rows.get(shot) or {}).get("frame") or []
        return fr[:2] if len(fr) >= 2 else None

    def line(self, scene: dict, shot: str):
        """((x, y), (dx, dy)) of the line of action at a shot, or None (no person)."""
        cast = self.cast_at(scene, shot)
        pr = self.pair(scene, shot)
        if pr and all(p in cast for p in pr):
            a, b = cast[pr[0]]["at"], cast[pr[1]]["at"]
            if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-6:
                return (tuple(a), norm(sub(b, a)))
        people = (self.shot_rows.get(shot) or {}).get("frame") or list(cast.keys())
        for who in people:
            c = cast.get(who) or {}
            path_ = (self.shot_rows.get(shot) or {}).get("path")
            if path_ and len(path_) >= 2:
                return (tuple(path_[0]), norm(sub(path_[-1], path_[0])))
            if c.get("at") and c.get("face"):
                return (tuple(c["at"]), norm(c["face"]))
        return None

    def side(self, view: View, line) -> str:
        """'A' (left of the line's direction), 'B', or 'on' (R2)."""
        if line is None:
            return "on"
        (px, py), d = line
        s = cross2(d, (view.frm[0] - px, view.frm[1] - py))
        if abs(s) < ON_LINE_M:
            return "on"
        return "A" if s > 0 else "B"

    def start_scale(self, shot: str, plan: dict) -> float:
        cam = ((plan or {}).get(shot) or {}).get("camera") or {}
        try:
            return float((cam.get("start") or {}).get("scale") or 1.0)
        except (TypeError, ValueError):
            return 1.0

    def size(self, shot: str, plan: dict = None, scale: float = None) -> str:
        """The shot's size: chosen in shot_plan (angle.size, else size), else measured from the main person (R5)."""
        row = ((plan or {}).get(shot) or {})
        if (row.get("angle") or {}).get("size"):
            return row["angle"]["size"]
        if row.get("size"):
            return row["size"]
        return self.measured_size(shot, scale if scale is not None else self.start_scale(shot, plan))

    def measured_size(self, shot: str, scale: float = 1.0):
        sc = self.scene_of.get(shot)
        r = self.shot_rows.get(shot) or {}
        if not sc or not r.get("frame"):
            return "insert"
        v = self.view(sc, r["view"])
        c = self.cast_at(sc, shot).get(r["frame"][0]) or {}
        p = v.person(c["at"], c.get("h", KID_M)) if c.get("at") else None
        if not p:
            return "insert"
        return size_of_ratio(p["px"] * scale / H)


def load(film_dir, shots: list = None):
    """The film's Blocking, checked against data-model.md; None when the film has no blocking.json."""
    d = Path(film_dir)
    p = path(d)
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise BlockingError(f"blocking.json cannot be read: {e}")
    if shots is None:
        try:
            shots = json.loads((d / "film.json").read_text(encoding="utf-8")).get("shots") or []
        except (OSError, ValueError):
            shots = []
    check(doc, shots)
    return Blocking(doc, shots)


def _pt(v, n) -> bool:
    return isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)


def check(doc: dict, shots: list) -> None:
    """data-model.md validation; every error names the shot or the key."""
    if not isinstance(doc, dict) or doc.get("version") != 1:
        raise BlockingError("blocking.json: version must be 1")
    sets = doc.get("sets")
    if not isinstance(sets, dict) or not sets:
        raise BlockingError("blocking.json: sets must name at least one set")
    for sid, st in sets.items():
        fl = st.get("floor")
        if not (isinstance(fl, list) and len(fl) == 2 and all(_pt(x, 2) for x in fl)):
            raise BlockingError(f"blocking.json: sets.{sid}.floor must be [[xmin, ymin], [xmax, ymax]]")
        for vid, v in (st.get("views") or {}).items():
            if not (_pt(v.get("frm"), 3) and _pt(v.get("look"), 3)):
                raise BlockingError(f"blocking.json: sets.{sid}.views.{vid} needs frm and look as [x, y, z]")
            if not (isinstance(v.get("lens"), (int, float)) and 8 <= v["lens"] <= 300):
                raise BlockingError(f"blocking.json: sets.{sid}.views.{vid}.lens must be 8–300 mm")
            View.of(vid, v)
    seen = {}
    rows = doc.get("shots") or {}
    for i, sc in enumerate(doc.get("scenes") or []):
        name = sc.get("id") or f"#{i + 1}"
        if sc.get("set") not in sets:
            raise BlockingError(f"blocking.json: scene {name} uses set {sc.get('set')!r}, which is not in sets")
        (x0, y0), (x1, y1) = sets[sc["set"]]["floor"]
        for who, c in (sc.get("cast") or {}).items():
            if not _pt(c.get("at"), 2):
                raise BlockingError(f"blocking.json: scene {name} cast {who} needs at: [x, y]")
            if not (min(x0, x1) <= c["at"][0] <= max(x0, x1) and min(y0, y1) <= c["at"][1] <= max(y0, y1)):
                raise BlockingError(f"blocking.json: scene {name} cast {who} stands at {c['at']}, outside the floor of {sc['set']}")
            if c.get("face") is not None and not _pt(c["face"], 2):
                raise BlockingError(f"blocking.json: scene {name} cast {who}.face must be [dx, dy]")
        for s in sc.get("shots") or []:
            if s not in shots:
                raise BlockingError(f"blocking.json: scene {name} lists {s}, which is not in film.json shots")
            if s in seen:
                raise BlockingError(f"blocking.json: {s} is in scene {seen[s]} and scene {name}")
            seen[s] = name
            r = rows.get(s)
            if not isinstance(r, dict) or not r.get("view"):
                raise BlockingError(f"blocking.json: {s} (scene {name}) has no view in shots.{s}")
            if r["view"] not in (sets[sc["set"]].get("views") or {}):
                raise BlockingError(f"blocking.json: {s} uses view {r['view']!r}, not in sets.{sc['set']}.views")
            cast = dict(sc.get("cast") or {})
            for who in r.get("frame") or []:
                if who not in cast and who not in (r.get("cast") or {}):
                    raise BlockingError(f"blocking.json: {s} frames {who}, who is not in the cast of scene {name}")
        order = [shots.index(s) for s in sc.get("shots") or []]
        if order != sorted(order) or (order and order[-1] - order[0] != len(order) - 1):
            raise BlockingError(f"blocking.json: scene {name} shots must be consecutive in film order")
