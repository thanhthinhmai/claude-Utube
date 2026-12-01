"""Dental clinic (specs/047): x -3..3, y -3.5 (open front) .. 3 (back wall). A dentist's chair in the middle with an
overhead light on an arm, a tray of tools, a spit bowl, a stool; a cabinet with a sink along the back wall, a tooth
poster and a certificate, a window with blinds, a plant; a waiting bench by the door on the left.
k.objects["chair"] is the patient's head end, "dentist" where the dentist stands. Layers: fg the stool, mid the
chair, bg the back wall."""
import math

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 43):
    w, d0, d1, h = 3.0, -3.5, 3.0, 3.0
    wall, floor = toon.mat("dwall", "#e2f0ee"), toon.mat("dfloor", "#e9e4d8", tex="tiles", tex_col="#d8d2c2")
    _vn.room(w, d0, d1, h, wall, floor, toon.mat("dceil", "#ffffff"))
    mesh.box("dwains", (0, d1 - 0.01, 0.6), (2 * w, 0.03, 1.2), toon.mat("dwains", "#bfe0dc"), layer="bg")
    chair, base, steel = toon.mat("dchair", "#3fa0a0"), toon.mat("dbase", "#e9edf2"), toon.mat("dsteel", "#c9d1d8", spec=0.4, rough=0.25)
    cx, cy = 0.2, 0.2
    _vn.group("dentistchair", [_vn.tube("chairbase", (cx, cy, 0), (cx, cy, 0.5), 0.22, base, outline=0.008, r2=0.12)],
              [mesh.box("chairseat", (cx, cy - 0.1, 0.6), (0.6, 0.7, 0.14), chair, outline=0.01, bevel=0.04),
               mesh.box("chairback", (cx, cy + 0.55, 0.85), (0.58, 0.7, 0.12), chair, outline=0.01, bevel=0.04, rot=(math.radians(-55), 0, 0)),
               mesh.box("chairfoot", (cx, cy - 0.75, 0.48), (0.5, 0.6, 0.1), chair, outline=0.01, bevel=0.03, rot=(math.radians(25), 0, 0)),
               mesh.box("headrest", (cx, cy + 0.95, 1.18), (0.3, 0.18, 0.1), chair, outline=0.008, bevel=0.03)])
    arm = toon.mat("darm", "#ffffff")
    _vn.hang(_vn.tube("lightarm", (cx + 0.9, cy + 1.2, h), (cx + 0.9, cy + 1.2, 2.2), 0.03, arm),
             _vn.tube("lightarm2", (cx + 0.9, cy + 1.2, 2.2), (cx + 0.2, cy + 0.6, 1.95), 0.03, arm),
             mesh.sphere("dentallight", (cx + 0.15, cy + 0.55, 1.9), 0.18, toon.mat("dlight", "#fffbe0", emit=True),
                         scale=(1.3, 0.6, 0.5), seg=14, outline=0.008))
    _vn.group("tooltray", [_vn.tube("traypole", (cx - 0.8, cy - 0.2, 0), (cx - 0.8, cy - 0.2, 0.9), 0.03, steel)],
              [mesh.box("tray", (cx - 0.8, cy - 0.2, 0.92), (0.5, 0.35, 0.03), steel, outline=0.006)])
    for i in range(4):
        mesh.box("tool", (cx - 0.95 + i * 0.1, cy - 0.2, 0.945), (0.02, 0.25, 0.015), toon.mat("dtool", "#8a96a2"))
    _vn.group("spitbowl", [_vn.tube("bowlpole", (cx + 0.6, cy + 0.4, 0), (cx + 0.6, cy + 0.4, 0.8), 0.04, base)],
              [mesh.sphere("spitbowl", (cx + 0.6, cy + 0.4, 0.85), 0.14, toon.mat("bowl", "#ffffff"), scale=(1, 1, 0.5), seg=14, outline=0.006)])
    _vn.group("stool", [_vn.tube("stoolpole", (cx - 0.6, cy + 0.9, 0), (cx - 0.6, cy + 0.9, 0.5), 0.03, steel)],
              [_vn.tube("stoolseat", (cx - 0.6, cy + 0.9, 0.5), (cx - 0.6, cy + 0.9, 0.58), 0.2, toon.mat("stool", "#3f7fd0"), outline=0.006)])
    cab = toon.mat("dcab", "#ffffff")
    mesh.box("cabinet", (-0.5, d1 - 0.3, 0.45), (3.0, 0.55, 0.9), cab, outline=0.012, layer="bg")
    _vn.hang(mesh.box("countertop", (-0.5, d1 - 0.3, 0.92), (3.1, 0.6, 0.04), toon.mat("dtop", "#9ab8c8"), layer="bg"))
    mesh.box("sink", (-1.4, d1 - 0.3, 0.92), (0.5, 0.35, 0.05), steel, outline=0.006, layer="bg")
    _vn.tube("tap", (-1.4, d1 - 0.1, 0.94), (-1.4, d1 - 0.1, 1.15), 0.02, steel, layer="bg")
    for i in range(3):
        _vn.tube("jar", (-0.4 + i * 0.25, d1 - 0.3, 0.94), (-0.4 + i * 0.25, d1 - 0.3, 1.12), 0.06,
                  toon.mat(f"jar{i}", ["#bfe3f2", "#f4a6b8", "#b8e0a0"][i]), layer="bg")
    for i in range(3):
        _vn.hang(mesh.box("drawerline", (-0.5, d1 - 0.58, 0.25 + i * 0.25), (2.9, 0.01, 0.015), toon.mat("dline", "#c9d1d8"), layer="bg"))
    _vn.hang(mesh.box("toothposter", (1.6, d1 - 0.03, 1.75), (0.9, 0.02, 1.1), toon.mat("tposter", "#9ed0f0"), outline=0.008, layer="bg"),
             mesh.sphere("toothart", (1.6, d1 - 0.05, 1.8), 0.25, toon.mat("tooth", "#ffffff"), scale=(1, 0.1, 1.2), seg=14, layer="bg"),
             mesh.box("certificate", (-0.5, d1 - 0.03, 1.8), (0.5, 0.02, 0.38), toon.mat("cert", "#fbf3e0"), outline=0.006, layer="bg"))
    glass = toon.mat("dglass", "#c6e6f4")
    _vn.hang(mesh.box("window", (w - 0.02, -0.5, 1.7), (0.03, 1.4, 1.1), glass),
             mesh.box("winframe", (w + 0.01, -0.5, 1.7), (0.03, 1.55, 1.25), toon.mat("dframe", "#ffffff")))
    for i in range(8):
        _vn.hang(mesh.box("blind", (w - 0.05, -0.5, 1.25 + i * 0.13), (0.02, 1.4, 0.05), toon.mat("blind", "#f4f6f8")))
    _vn.tube("plantpot", (w - 0.35, d1 - 0.4, 0), (w - 0.35, d1 - 0.4, 0.4), 0.2, toon.mat("dpot", "#c86a3a"), r2=0.15)
    mesh.sphere("plant", (w - 0.35, d1 - 0.4, 0.75), 0.35, toon.mat("dplant", "#4f9a3e"), seg=12, outline=0.008)
    _vn.bench("waitbench", -w + 0.35, -1.8, 1.6, toon.mat("wbench", "#3f7fd0"), toon.mat("wleg", "#8a96a2"), axis="y")
    _vn.hang(mesh.box("clinicdoor", (-w + 0.02, 0.6, 1.05), (0.05, 0.95, 2.1), toon.mat("ddoor", "#9ab8c8"), outline=0.01))
    _vn.hang(mesh.box("ceilpanel", (0, 0, h - 0.03), (1.2, 0.6, 0.04), toon.mat("dpanel", "#fffbe8", emit=True)))
    lights.preset(k, light, energy=1.5)
    _vn.src(lights.lamp("AREA", "room", (0, 0, h - 0.1), (0, 0, 0), 220, "#f6fbff", size=3), "ceilpanel")
    _vn.src(lights.lamp("SPOT", "dentallamp", (cx + 0.15, cy + 0.55, 1.85), (35, 0, 0), 60, "#fffbe8", size=0.2), "dentallight")
    k.objects.update({"look": (0.1, 0.8, 1.0), "cam_dir": (0.3, -1.0, 0.0), "chair": (cx, cy + 0.95, 1.2), "dentist": (cx - 0.7, cy + 0.6, 0.0),
                      "floor": (-w + 0.8, w - 0.5, d0 + 0.4, d1 - 0.8), "walk": [(-w + 0.8, 0.6), (cx - 0.7, cy + 0.6)]})
    return k.objects
