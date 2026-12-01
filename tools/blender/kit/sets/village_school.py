"""A rural school classroom of the early 1960s (specs/047), for history asides told with respect (no people, nothing
mocking): x -4..4, y -5 (open front) .. 4 (back wall). Whitewashed brick walls with worn patches, a corrugated tin
roof on wooden beams, a blackboard on an easel, long wooden desks with benches, open shuttered windows onto dry
grass and acacia-like trees, a water jug, a hand bell. Warm, dusty light. Layers: fg the nearest bench, mid the
room, bg the board wall, far the land outside."""
import math
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 59):
    random.seed(seed)
    w, d0, d1, h = 4.0, -5.0, 4.0, 3.0
    wall, floor = toon.mat("wwall", "#efe6d2"), toon.mat("wfloor", "#b89a72")
    mesh.box("floor", (0, (d0 + d1) / 2, -0.05), (2 * w, d1 - d0, 0.1), floor)
    mesh.box("backwall", (0, d1 + 0.1, h / 2), (2 * w, 0.2, h), wall, layer="bg")
    mesh.box("rightwall", (w + 0.1, (d0 + d1) / 2, h / 2), (0.2, d1 - d0, h), wall)
    patch = toon.mat("wpatch", "#c98c66")
    for i in range(7):
        side = i % 2
        c = (random.uniform(-3.4, 3.4), d1 - 0.01, random.uniform(0.3, 2.4)) if side else (w - 0.01, random.uniform(-4, 3), random.uniform(0.3, 2.4))
        size = (random.uniform(0.25, 0.5), 0.02, random.uniform(0.12, 0.22)) if side else (0.02, random.uniform(0.25, 0.5), random.uniform(0.12, 0.22))
        _vn.hang(mesh.box("brickpatch", c, size, patch, layer="bg" if side else "mid"))
    mesh.box("wainsband", (0, d1 - 0.01, 0.4), (2 * w, 0.03, 0.8), toon.mat("wband", "#d8c8a4"), layer="bg")
    # left wall with open shutters
    ys = [d0, -3.4, -1.8, -0.6, 0.9, 2.1]
    for i in range(0, len(ys), 2):
        mesh.box("lwall", (-w - 0.1, (ys[i] + ys[i + 1]) / 2, h / 2), (0.2, ys[i + 1] - ys[i], h), wall)
    shutter = toon.mat("shutter", "#4f7f6a")
    for y0, y1 in ((-3.4, -1.8), (-0.6, 0.9), (2.1, 4.0)):
        cy, ly = (y0 + y1) / 2, y1 - y0
        _vn.hang(mesh.box("lwall_lo", (-w - 0.1, cy, 0.45), (0.2, ly, 0.9), wall),
                 mesh.box("lwall_hi", (-w - 0.1, cy, 2.6), (0.2, ly, 0.8), wall),
                 mesh.box("window", (-w - 0.25, cy, 1.55), (0.02, ly, 1.3), toon.mat("wsky", "#f6e2b0")),
                 mesh.box("shutterl", (-w - 0.15, y0 - 0.3, 1.55), (0.04, 0.6, 1.3), shutter, outline=0.008),
                 mesh.box("shutterr", (-w - 0.15, y1 + 0.3, 1.55), (0.04, 0.6, 1.3), shutter, outline=0.008))
    # tin roof on beams
    tin, beam = toon.mat("tin", "#a8b0b8", spec=0.3, rough=0.35), toon.mat("beam", "#7a5434")
    for s in (-1, 1):
        mesh.box("tinroof", (s * w / 2, (d0 + d1) / 2, h + 0.35), (w + 0.3, d1 - d0 + 0.6, 0.04), tin,
                 rot=(0, s * math.radians(-12), 0))
    for i in range(5):
        _vn.hang(mesh.box("roofbeam", (0, d0 + 0.6 + i * 2.0, h), (2 * w, 0.15, 0.15), beam, outline=0.008))
    _vn.hang(mesh.box("ridgebeam", (0, (d0 + d1) / 2, h + 0.75), (0.18, d1 - d0, 0.18), beam))
    # blackboard on an easel, teacher's table
    _vn.group("easel", [mesh.box("easelleg", (s * 0.8, d1 - 0.6, 0.9), (0.06, 0.06, 1.8), beam) for s in (-1, 1)],
              [mesh.box("blackboard", (0, d1 - 0.65, 1.45), (2.0, 0.05, 1.1), toon.mat("bboard", "#2a2e2a"), outline=0.012)])
    chalk = toon.mat("wchalk", "#e8e4d8")
    for r in range(3):
        _vn.hang(mesh.box("chalkrow", (-0.3 + r * 0.15, d1 - 0.68, 1.75 - r * 0.25), (1.1 - r * 0.2, 0.01, 0.04), chalk))
    _vn.table("teachertable", 2.0, d1 - 0.9, 1.2, 0.6, 0.78, toon.mat("ttable", "#8a5a34"), beam, layer="bg")
    _vn.tube("waterjug", (1.7, d1 - 0.9, 0.805), (1.7, d1 - 0.9, 1.05), 0.09, toon.mat("jug", "#c86a3a"), r2=0.06, layer="bg")
    _vn.group("handbell", [mesh.sphere("handbell", (2.2, d1 - 0.9, 0.885), 0.07, toon.mat("bell", "#c9a24a", spec=0.5), scale=(1, 1, 1.1), seg=12, layer="bg")],
              [_vn.tube("bellhandle", (2.2, d1 - 0.9, 0.955), (2.2, d1 - 0.9, 1.07), 0.015, beam, layer="bg")])
    mesh.box("slate", (2.4, d1 - 0.8, 0.81), (0.3, 0.22, 0.02), toon.mat("slate", "#3a3e44"), layer="bg")
    # long desks with benches
    desk, bench = toon.mat("wdesk", "#a07a50"), toon.mat("wbench", "#8a6a44")
    for ri, ry in enumerate((1.4, -0.2, -1.8, -3.4)):
        layer = "fg" if ri == 3 else "mid"
        for cx in (-1.9, 1.9):
            _vn.table("longdesk", cx, ry, 2.8, 0.5, 0.72, desk, beam, layer=layer)
            _vn.bench("longbench", cx, ry - 0.5, 2.7, bench, beam, seat_h=0.42, layer=layer)
            if random.random() < 0.6:
                mesh.box("exercisebook", (cx + random.uniform(-1, 1), ry, 0.755), (0.25, 0.18, 0.015), toon.mat("ebook", "#e9e0c8"), layer=layer)
    # land outside
    mesh.box("dryland", (-13, 0, -0.06), (18, 40, 0.1), toon.mat("dryland", "#d8b878"), layer="far")
    for i in range(5):
        x, y = -8.5 - (i % 2) * 2.5, -5 + i * 2.6
        _vn.group(f"acacia{i}", [_vn.tube("acaciatrunk", (x, y, 0), (x + 0.3, y, 2.4), 0.12, toon.mat("trunk", "#7a5434"), layer="far")],
                  [mesh.sphere("acaciacrown", (x + 0.3, y, 2.7), 1.4, toon.mat("acacia", "#7a9a4a"), scale=(1.4, 1.4, 0.35), seg=16,
                               outline=0.01, layer="far")])
    sun = lights.preset(k, "dusk" if light == "dusk" else "day", energy=3.5)
    sun.data.color = (1.0, 0.86, 0.66)
    _vn.src(lights.lamp("AREA", "windowlight", (-w + 0.3, -0.5, 1.6), (0, -90, 0), 160, "#ffe2b0", size=4), "window")
    k.objects.update({"look": (0.0, 1.0, 1.2), "cam_dir": (0.15, -1.0, 0.0),
                      "floor": (-w + 0.6, w - 0.6, d0 + 0.5, d1 - 1.4), "walk": [(0.0, d0 + 0.8), (0.0, d1 - 1.6)]})
    return k.objects
