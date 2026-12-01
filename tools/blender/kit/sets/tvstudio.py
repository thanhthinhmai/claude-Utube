"""TV studio for a live show (specs/047): x -7..7, y -9 (audience end, camera side) .. 7 (back wall). A round stage
with a lit rim and a microphone stand, a big screen (LED wall) with the show's shapes, a judges' desk on the right,
light trusses with spotlights over the stage, two studio cameras on tripods, and banked audience rows facing the
stage. k.objects["mic"] is the performer's spot, "judges" the judges' chairs, "seats" the audience places.
Layers: fg the nearest audience row, mid the floor and cameras, bg the stage and screen, far the back wall."""
import math
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "stage", seed: int = 53):
    random.seed(seed)
    w, d0, d1, h = 7.0, -9.0, 7.0, 6.0
    wall, floor = toon.mat("swall", "#2a2440"), toon.mat("sfloor", "#3a3350")
    _vn.room(w, d0, d1, h, wall, floor, toon.mat("sceil", "#1d1830"))
    sx, sy = 0.0, 3.2
    _vn.tube("stage", (sx, sy, 0), (sx, sy, 0.5), 3.0, toon.mat("stagetop", "#5a4f8a"), outline=0.012, layer="bg")
    _vn.hang(mesh.torus("stagerim", (sx, sy, 0.5), 3.0, 0.05, toon.mat("stagerim", "#7fe0f0", emit=True), segs=64, layer="bg"))
    _vn.hang(mesh.torus("stagerim2", (sx, sy, 0.15), 3.02, 0.03, toon.mat("stagerim2", "#e85aa8", emit=True), segs=64, layer="bg"))
    _vn.group("micstand", [_vn.tube("micbase", (sx, sy - 1.0, 0.5), (sx, sy - 1.0, 0.53), 0.18, toon.mat("mic", "#1d1b2e"), layer="bg")],
              [_vn.tube("micpole", (sx, sy - 1.0, 0.53), (sx, sy - 1.0, 1.95), 0.015, toon.mat("mic", "#1d1b2e"), layer="bg"),
               mesh.sphere("mic", (sx, sy - 1.04, 1.98), 0.05, toon.mat("micgrill", "#8a96a2"), seg=10, layer="bg")])
    screen = toon.mat("ledwall", "#3a6ad0", emit=True)
    _vn.hang(mesh.box("ledwall", (0, d1 - 0.2, 3.2), (8.0, 0.1, 3.8), screen, layer="far"),
             mesh.box("ledframe", (0, d1 - 0.15, 3.2), (8.3, 0.08, 4.1), toon.mat("ledframe", "#1d1b2e"), layer="far"))
    for i in range(7):                                                        # laughing-mouth arcs on the screen
        a = i * 2 * math.pi / 7
        _vn.hang(mesh.sphere("screenshape", (math.cos(a) * 2.6, d1 - 0.27, 3.2 + math.sin(a) * 1.2), 0.35,
                             toon.mat(f"shape{i % 3}", ["#f7e08a", "#e85aa8", "#7fe0f0"][i % 3], emit=True),
                             scale=(1, 0.05, 0.55), seg=12, layer="far"))
    _vn.hang(mesh.box("showtitle", (0, d1 - 0.28, 3.3), (3.6, 0.03, 0.9), toon.mat("showtitle", "#fbf3e0", emit=True), layer="far"))
    # judges' desk
    jx, jy = 4.6, -0.5
    mesh.box("judgedesk", (jx, jy, 0.5), (1.0, 3.2, 1.0), toon.mat("jdesk", "#c8423a"), outline=0.012)
    _vn.hang(mesh.box("judgestripe", (jx - 0.51, jy, 0.7), (0.02, 3.2, 0.12), toon.mat("jstripe", "#f7e08a", emit=True)))
    judges = []
    for i in range(3):
        y = jy - 1.0 + i
        _vn.group(f"judgechair{i}", [_vn.tube("jchairpole", (jx + 0.8, y, 0), (jx + 0.8, y, 0.5), 0.04, toon.mat("jpole", "#8a96a2"))],
                  [mesh.box("jchairseat", (jx + 0.8, y, 0.55), (0.5, 0.5, 0.1), toon.mat("jseat", "#1d1b2e"), outline=0.008),
                   mesh.box("jchairback", (jx + 1.05, y, 0.95), (0.08, 0.5, 0.7), toon.mat("jseat", "#1d1b2e"), outline=0.008)])
        mesh.box("judgecard", (jx - 0.2, y, 1.02), (0.2, 0.3, 0.04), toon.mat("jcard", "#ffffff"), outline=0.004)
        judges.append((jx + 0.8, y, 0.0))
    # trusses and spotlights
    truss = toon.mat("truss", "#8a96a2", spec=0.3)
    _vn.hang(mesh.box("truss", (0, sy, h - 0.6), (10, 0.25, 0.25), truss, outline=0.006),
             mesh.box("truss2", (0, sy - 3.5, h - 0.6), (10, 0.25, 0.25), truss, outline=0.006))
    for i in range(6):
        x = -4 + i * 1.6
        for ty in (sy, sy - 3.5):
            _vn.hang(_vn.tube("spotlight", (x, ty, h - 0.75), (x, ty - 0.25, h - 1.1), 0.12, toon.mat("spotbody", "#1d1b2e"), outline=0.004),
                     mesh.sphere("spotlens", (x, ty - 0.27, h - 1.13), 0.1, toon.mat("spotlens", "#fff6d0", emit=True), seg=10))
    # studio cameras
    for cx, cy in ((-3.8, -1.5), (2.2, -3.0)):
        _vn.group(f"tvcam{cx}", [_vn.tube("tripodleg", (cx, cy, 0), (cx, cy, 1.2), 0.04, toon.mat("tripod", "#33384a"))],
                  [mesh.box("tvcamera", (cx, cy, 1.4), (0.35, 0.7, 0.35), toon.mat("tvcam", "#4a4f5e"), outline=0.008),
                   _vn.tube("tvlens", (cx, cy + 0.35, 1.4), (cx, cy + 0.55, 1.4), 0.1, toon.mat("tvlens", "#1d1b2e")),
                   mesh.sphere("tallylight", (cx, cy - 0.2, 1.62), 0.04, toon.mat("tally", "#ff4040", emit=True), seg=8)])
    # banked audience rows
    seat, step = toon.mat("aseat", "#7a3a6a"), toon.mat("astep", "#4a4060")
    seats = []
    for r in range(5):
        y, z = -4.6 - r * 0.9, r * 0.35
        layer = "fg" if r == 0 else "mid"
        if r:
            mesh.box("audiencestep", (0, y, z / 2), (12, 0.9, z), step, outline=0.008, layer=layer)
        for side in (-1, 1):
            _vn.group(f"arow{r}{side}", [mesh.box("rowbase", (side * 3.4, y, z + 0.2), (5.6, 0.45, 0.4), step, layer=layer)],
                      [mesh.box("rowseat", (side * 3.4, y, z + 0.45), (5.6, 0.5, 0.1), seat, outline=0.008, layer=layer),
                       mesh.box("rowback", (side * 3.4, y - 0.25, z + 0.8), (5.6, 0.08, 0.6), seat, outline=0.008, layer=layer)])
            for j in range(7):
                seats.append({"at": (side * 3.4 - 2.4 + j * 0.8, y, z), "face": 0, "row": r})
    _vn.src(lights.preset(k, light if light in lights.PRESETS else "stage"), "spotlens")
    _vn.src(lights.lamp("SPOT", "stagekey", (0, sy - 3.5, h - 1.2), (30, 0, 0), 900, "#fff0d8", size=0.4), "spotlens")
    _vn.src(lights.lamp("AREA", "stagefill", (0, sy, h - 0.8), (0, 0, 0), 300, "#d8c8ff", size=5), "spotlens")
    _vn.src(lights.lamp("AREA", "audience", (0, -6.5, h - 0.5), (0, 0, 0), 120, "#ffe0c8", size=6), "spotlens")
    k.objects["light"] = light
    k.objects.update({"look": (0.0, 2.5, 1.6), "cam_dir": (0.0, -1.0, 0.0), "mic": (sx, sy - 1.0, 0.5), "judges": judges,
                      "seats": seats, "floor": (-w + 0.8, w - 0.8, -3.8, d1 - 1.0), "walk": [(-3.0, 0.0), (sx, sy - 1.0)]})
    return k.objects
