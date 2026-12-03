"""The world rules of a Blender set (specs/045 US3, FR-010): `blender check <film> [S#]` → blender/check/S#.json.

    {"shot", "objects", "wide", "unshadowed": [names], "lights": [{name, kind, visible_source, by}],
     "foreground_blur": bool, "issues": [{rule, level, note}]}

Rules (the Board reads them, tools/filmcheck/boardcheck.py):
  unshadowed       a standing thing floats (its lowest point is more than 2 cm above the floor or the top of what is
                   under it) or casts no shadow — blocks at the Board (float_or_shadow)
  enough_objects   a wide shot holds fewer than 20 things — a reminder
  light_source     a lamp with no thing you can see it coming from (an emissive mesh, a window, a lamp, a door or a
                   screen within 1.5 m, or the light's `cu_source` property) — a reminder
  foreground_blur  a foreground layer (cu_layer "fg") in view: the film aims at about one shot in three
A thing is a mesh object that is not part of the room (floor, wall, ceiling, sky, ground, outline); the parts of one
thing can share a `cu_group` property and count once. analyze() is plain Python (tests run it without Blender);
collect() reads the scene inside Blender."""
import math
import re

OBJECTS_MIN = 20
FLOAT_GAP = 0.02            # m
SOURCE_DIST = 1.5           # m
ROOM = re.compile(r"(floor|wall|ceil|sky|ground|backdrop|outline|^cu_|^cam$)", re.I)
SOURCE = re.compile(r"(window|lamp|bulb|light|door|screen|tv|monitor|sun|fire|candle|neon|sign)", re.I)
WIDE = ("wide", "huge")


def _base(name: str) -> str:
    return re.sub(r"\.\d{3}$", "", name)


def analyze(data: dict) -> dict:
    """data: {"shot", "size", "objects": [{name, group, layer, standing, gap, shadow, emissive, loc, in_view}],
    "lights": [{name, kind, loc, source}], "dof": bool}."""
    objs = [o for o in data.get("objects") or [] if not ROOM.search(_base(o["name"]))]
    things = {o.get("group") or _base(o["name"]) for o in objs}
    unshadowed = sorted({o.get("group") or _base(o["name"]) for o in objs
                         if o.get("standing") and (o.get("gap", 0) > FLOAT_GAP or not o.get("shadow", True))})
    sources = [o for o in data.get("objects") or [] if o.get("emissive") or SOURCE.search(_base(o["name"]))]
    lights = []
    for L in data.get("lights") or []:
        by = None
        if L.get("source"):
            by = str(L["source"])
        elif L.get("kind") == "SUN":
            win = next((o for o in sources if re.search(r"window|door|sky|sun", o["name"], re.I)), None)
            by = win["name"] if win else None
        else:
            near = [(math.dist(L["loc"], o["loc"]), o["name"]) for o in sources if o.get("loc") and L.get("loc")]
            near = [x for x in near if x[0] <= SOURCE_DIST]
            by = min(near)[1] if near else None
        lights.append({"name": L["name"], "kind": L.get("kind"), "visible_source": by is not None, "by": by})
    wide = data.get("size") in WIDE
    fg = any(o.get("layer") == "fg" and o.get("in_view", True) for o in data.get("objects") or [])
    issues = []
    if unshadowed:
        issues.append({"rule": "float_or_shadow", "level": "block",
                       "note": "no contact shadow or floating: " + ", ".join(unshadowed[:8])})
    if wide and len(things) < OBJECTS_MIN:
        issues.append({"rule": "enough_objects", "level": "remind",
                       "note": f"{len(things)} things in a wide shot (wants ≥ {OBJECTS_MIN})"})
    bad = [x["name"] for x in lights if not x["visible_source"]]
    if bad:
        issues.append({"rule": "light_source", "level": "remind",
                       "note": "light without a source you can see: " + ", ".join(bad[:6])})
    return {"shot": data.get("shot"), "objects": len(things), "wide": wide, "unshadowed": unshadowed,
            "lights": lights, "foreground_blur": fg, "issues": issues}


def collect(k) -> dict:                                   # pragma: no cover — runs inside Blender
    """The scene of a built shot as analyze() wants it."""
    import bpy
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    sc = bpy.context.scene
    cam = sc.camera
    deps = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in sc.objects if o.type == "MESH" and not o.hide_render]
    boxes = {}
    for o in meshes:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        boxes[o.name] = (min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts),
                         min(p.z for p in pts), max(p.z for p in pts))

    def support(name):                                    # the highest top under the object's footprint (floor = 0)
        x0, x1, y0, y1, z0, _ = boxes[name]
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        best = 0.0
        for n, (a0, a1, b0, b1, c0, c1) in boxes.items():
            if n != name and a0 <= cx <= a1 and b0 <= cy <= b1 and c1 <= z0 + FLOAT_GAP:
                best = max(best, c1)
        return best

    out = []
    for o in meshes:
        x0, x1, y0, y1, z0, z1 = boxes[o.name]
        mats = [s.material for s in o.material_slots if s.material]
        emissive = any(m.get("cu_emit") or "emit" in m.name.lower() for m in mats)
        in_view = False
        if cam:
            c = world_to_camera_view(sc, cam, Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)))
            in_view = 0 <= c.x <= 1 and 0 <= c.y <= 1 and c.z > 0
        standing = bool(o.get("cu_standing", z1 - z0 > 0.05 and z0 < 2.5 and not ROOM.search(o.name)))
        out.append({"name": o.name, "group": o.get("cu_group"), "layer": o.get("cu_layer"), "standing": standing,
                    "gap": round(z0 - support(o.name), 4) if standing else 0.0,
                    "shadow": bool(getattr(o, "visible_shadow", True)), "emissive": emissive,
                    "loc": tuple(o.matrix_world.translation), "in_view": in_view})
    lights = [{"name": o.name, "kind": o.data.type, "loc": tuple(o.matrix_world.translation),
               "source": o.get("cu_source")} for o in sc.objects if o.type == "LIGHT" and not o.hide_render]
    info = k.objects.get("cam_info") or {}
    del deps
    return {"shot": k.shot["id"], "size": info.get("size") or (k.plan or {}).get("size"), "objects": out,
            "lights": lights, "dof": bool(cam and cam.data.dof.use_dof)}


def run(k) -> dict:                                       # pragma: no cover
    return analyze(collect(k))
