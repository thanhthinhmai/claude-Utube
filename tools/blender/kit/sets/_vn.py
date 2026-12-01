"""Shared parts of the Vietnamese sets (specs/047): ceiling fans, barred windows, trees, slogan banners, benches.

The name starts with "_" so k.set() can never load it as a set. Parts follow the world rules of kit/worldcheck.py:
the parts of one thing share a `cu_group` and only the parts that touch the floor (or what is under them) stay
"standing"; wall-hung parts are never standing."""
import math
import random

from kit import mesh, toon

INK = "#1d1b2e"


def tube(name, a, b, r, m, **kw):
    """A cylinder with flat ends (mesh.tube's default ends are round caps)."""
    kw.setdefault("caps", False)
    return mesh.tube(name, a, b, r, m, **kw)


def src(o, name: str):
    """Name the thing a lamp's light visibly comes from (worldcheck light_source)."""
    o["cu_source"] = name
    return o


def hang(*objs):
    """Parts fixed to a wall or ceiling: not standing (they do not float, they hang)."""
    for o in objs:
        o["cu_standing"] = False
    return objs[0] if len(objs) == 1 else objs


def group(name: str, feet: list, rest: list):
    """One thing made of parts: `feet` touch what is under them, `rest` sits on the feet."""
    for o in feet:
        o["cu_group"] = name
    for o in rest:
        o["cu_group"] = name
        o["cu_standing"] = False
    return feet + rest


def room(w: float, d0: float, d1: float, h: float, wall, floor, ceil=None, left=True, right=True, back=True):
    """Floor, ceiling and the walls the camera can see (x -w..w, y d0..d1, the back wall at y = d1)."""
    out = [mesh.box("floor", (0, (d0 + d1) / 2, -0.05), (2 * w, d1 - d0, 0.1), floor)]
    if ceil is not None:
        out.append(mesh.box("ceiling", (0, (d0 + d1) / 2, h + 0.05), (2 * w, d1 - d0, 0.1), ceil))
    if back:
        out.append(mesh.box("backwall", (0, d1 + 0.05, h / 2), (2 * w, 0.1, h), wall, layer="bg"))
    if left:
        out.append(mesh.box("leftwall", (-w - 0.05, (d0 + d1) / 2, h / 2), (0.1, d1 - d0, h), wall))
    if right:
        out.append(mesh.box("rightwall", (w + 0.05, (d0 + d1) / 2, h / 2), (0.1, d1 - d0, h), wall))
    return out


def fan(x: float, y: float, h: float, layer: str = "mid", seed: int = 0):
    """A ceiling fan: rod, motor, three blades."""
    body, blade = toon.mat("fanbody", "#e9edf2"), toon.mat("fanblade", "#d6dde6")
    parts = [tube("fanrod", (x, y, h), (x, y, h - 0.45), 0.02, body, layer=layer),
             mesh.sphere("fanmotor", (x, y, h - 0.5), 0.12, body, scale=(1, 1, 0.55), outline=0.006, layer=layer)]
    a0 = random.Random(seed).uniform(0, 2 * math.pi)
    for i in range(3):
        a = a0 + i * 2 * math.pi / 3
        parts.append(mesh.box("fanblade", (x + 0.42 * math.cos(a), y + 0.42 * math.sin(a), h - 0.5), (0.62, 0.13, 0.015),
                              blade, outline=0.005, rot=(0, 0, a), layer=layer))
    return hang(*parts)


def barred_window(cx: float, cy: float, z: float, width: float, height: float, axis: str, frame, glass, bars: int = 7,
                  layer: str = "mid"):
    """A window on a wall with vertical iron bars (song cửa sổ). axis "x": in a wall that runs along x (back wall);
    "y": in a side wall. The glass is named window so the sun has a source."""
    if axis == "x":
        g = mesh.box("window", (cx, cy, z), (width, 0.03, height), glass, layer=layer)
        f = mesh.box("winframe", (cx, cy + 0.03, z), (width + 0.16, 0.03, height + 0.16), frame, outline=0.01, layer=layer)
        bs = [tube("winbar", (cx - width / 2 + (i + 1) * width / (bars + 1), cy - 0.05, z - height / 2),
                        (cx - width / 2 + (i + 1) * width / (bars + 1), cy - 0.05, z + height / 2), 0.012,
                        toon.mat("bar", "#5a6470"), layer=layer) for i in range(bars)]
    else:
        g = mesh.box("window", (cx, cy, z), (0.03, width, height), glass, layer=layer)
        f = mesh.box("winframe", (cx + (-0.03 if cx < 0 else 0.03), cy, z), (0.03, width + 0.16, height + 0.16), frame, outline=0.01, layer=layer)
        s = 1 if cx < 0 else -1
        bs = [tube("winbar", (cx + s * 0.05, cy - width / 2 + (i + 1) * width / (bars + 1), z - height / 2),
                        (cx + s * 0.05, cy - width / 2 + (i + 1) * width / (bars + 1), z + height / 2), 0.012,
                        toon.mat("bar", "#5a6470"), layer=layer) for i in range(bars)]
    hang(g, f, *bs)
    return [g, f] + bs


def tree(x: float, y: float, s: float = 1.0, layer: str = "far", kind: str = "bang", seed: int = 0):
    """A tree: bang (wide flat crown, school yards), round, or palm-free street tree."""
    r = random.Random(seed)
    trunk = toon.mat("trunk", "#7a5434")
    leaf = toon.mat(f"leaf_{kind}", {"bang": "#4f9a3e", "round": "#6db34a", "dark": "#3d7a3a"}.get(kind, "#5aa84a"))
    parts = [tube("trunk", (x, y, 0), (x, y, 2.4 * s), 0.16 * s, trunk, r2=0.11 * s, layer=layer)]
    crowns = 4 if kind == "bang" else 3
    for i in range(crowns):
        flat = (1.3, 1.3, 0.45) if kind == "bang" else (1, 1, 0.9)
        parts.append(mesh.sphere("crown", (x + r.uniform(-0.7, 0.7) * s, y + r.uniform(-0.7, 0.7) * s,
                                           (2.6 + i * 0.35) * s), r.uniform(0.8, 1.05) * s, leaf, scale=flat, seg=16,
                                 outline=0.01, layer=layer))
    group(f"tree{seed}", parts[:1], parts[1:])
    return parts


def banner(cx: float, cy: float, z: float, width: float, axis: str = "x", col: str = "#c8423a", lines: int = 1,
           layer: str = "bg"):
    """A slogan banner: a red cloth with white strokes for words (no real text)."""
    cloth, ink = toon.mat("banner", col), toon.mat("bannerink", "#fbf3e0")
    hgt = 0.28 + 0.2 * lines
    if axis == "x":
        parts = [mesh.box("banner", (cx, cy, z), (width, 0.02, hgt), cloth, outline=0.008, layer=layer)]
        rr = random.Random(int(cx * 10 + z * 7))
        for li in range(lines):
            xx = cx - width / 2 + 0.25
            zz = z + hgt / 2 - 0.22 - li * 0.2
            while xx < cx + width / 2 - 0.4:
                wd = rr.uniform(0.15, 0.45)
                parts.append(mesh.box("bannerword", (xx + wd / 2, cy - 0.015, zz), (wd, 0.01, 0.09), ink, layer=layer))
                xx += wd + 0.1
    else:
        parts = [mesh.box("banner", (cx, cy, z), (0.02, width, hgt), cloth, outline=0.008, layer=layer)]
    hang(*parts)
    return parts


def bench(name: str, x: float, y: float, length: float, m, leg, seat_h: float = 0.45, depth: float = 0.32,
          axis: str = "x", layer: str = "mid"):
    """A long bench (ghế băng): a plank on two legs."""
    if axis == "x":
        top = mesh.box(name, (x, y, seat_h), (length, depth, 0.05), m, outline=0.01, bevel=0.01, layer=layer)
        legs = [mesh.box(name + "leg", (x + s * (length / 2 - 0.15), y, seat_h / 2), (0.05, depth - 0.04, seat_h - 0.03),
                         leg, layer=layer) for s in (-1, 1)]
    else:
        top = mesh.box(name, (x, y, seat_h), (depth, length, 0.05), m, outline=0.01, bevel=0.01, layer=layer)
        legs = [mesh.box(name + "leg", (x, y + s * (length / 2 - 0.15), seat_h / 2), (depth - 0.04, 0.05, seat_h - 0.03),
                         leg, layer=layer) for s in (-1, 1)]
    return group(f"{name}{x:.1f}{y:.1f}", legs, [top])


def table(name: str, x: float, y: float, sx: float, sy: float, h: float, m, leg, layer: str = "mid"):
    """A table: a top on four legs."""
    top = mesh.box(name, (x, y, h), (sx, sy, 0.05), m, outline=0.012, bevel=0.015, layer=layer)
    legs = [mesh.box(name + "leg", (x + a * (sx / 2 - 0.08), y + b * (sy / 2 - 0.08), (h - 0.025) / 2),
                     (0.05, 0.05, h - 0.025), leg, layer=layer) for a in (-1, 1) for b in (-1, 1)]
    return group(f"{name}{x:.1f}{y:.1f}", legs, [top])


def ceiling_lamp(x: float, y: float, h: float, length: float = 1.2, axis: str = "x"):
    """A tube light under the ceiling (đèn tuýp), emissive so the room light has a source."""
    m = toon.mat("tubelamp", "#fffbe8", emit=True)
    size = (length, 0.08, 0.06) if axis == "x" else (0.08, length, 0.06)
    return hang(mesh.box("lamptube", (x, y, h - 0.05), size, m))
