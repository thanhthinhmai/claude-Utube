"""Vietnamese school corridor (specs/047): an open-air corridor running along +y (x -1.6..1.6, y -6..16). Classroom
doors and barred windows on the right wall with class signs; a railing with posts on the left, open onto the school
yard with bàng trees, a flag pole and the next building; square columns hold the roof slab; potted plants and a
water fountain. Layers: fg the nearest column, mid the corridor, bg the far end, far the yard."""
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 31):
    random.seed(seed)
    w, d0, d1, h = 1.6, -6.0, 16.0, 3.3
    wall, low = toon.mat("hwall", "#f4e7b8"), toon.mat("hwains", "#6f9fc0")
    floor = toon.mat("hfloor", "#d4c4a4", tex="tiles", tex_col="#c2b08c")
    mesh.box("floor", (0, (d0 + d1) / 2, -0.05), (2 * w, d1 - d0, 0.1), floor)
    mesh.box("ceiling", (0, (d0 + d1) / 2, h + 0.1), (2 * w + 0.4, d1 - d0, 0.2), toon.mat("hceil", "#fbf6e6"))
    mesh.box("rightwall", (w + 0.05, (d0 + d1) / 2, h / 2), (0.1, d1 - d0, h), wall)
    mesh.box("rightwains", (w - 0.01, (d0 + d1) / 2, 0.5), (0.04, d1 - d0, 1.0), low)
    mesh.box("endwall", (0, d1 + 0.05, h / 2), (2 * w, 0.1, h), wall, layer="bg")
    door, frame, glass = toon.mat("hdoor", "#3f7fa8"), toon.mat("hframe", "#3f6f8a"), toon.mat("hglass", "#c6e6f4")
    sign = toon.mat("hsign", "#fbf6ea")
    for i, y in enumerate((-2.0, 6.0, 14.0)):
        _vn.hang(mesh.box("classdoor", (w - 0.04, y, 1.05), (0.06, 1.0, 2.1), door, outline=0.01),
                 mesh.box("doorframe", (w - 0.02, y, 1.1), (0.04, 1.15, 2.25), frame),
                 mesh.box("classsign", (w - 0.06, y, 2.45), (0.03, 0.7, 0.25), sign, outline=0.006),
                 mesh.box("signtext", (w - 0.08, y, 2.45), (0.01, 0.45, 0.07), toon.mat("hsignink", "#c8423a")))
        _vn.barred_window(w - 0.02, y + 2.2, 1.75, 2.4, 1.3, "y", frame, glass, bars=8)
    rail, col = toon.mat("hrail", "#2f6f6a"), toon.mat("hcol", "#efe0b0")
    for i in range(int(d1 - d0) * 2):
        y = d0 + 0.25 + i * 0.5
        mesh.box("railbar", (-w + 0.05, y, 0.5), (0.04, 0.04, 1.0), rail)
    _vn.hang(mesh.box("railtop", (-w + 0.05, (d0 + d1) / 2, 1.02), (0.1, d1 - d0, 0.07), rail))
    mesh.box("ledge", (-w + 0.05, (d0 + d1) / 2, 0.05), (0.2, d1 - d0, 0.1), toon.mat("hledge", "#c2b08c"))
    for i, y in enumerate(range(int(d0) + 1, int(d1), 4)):
        mesh.box("column", (-w + 0.12, y, h / 2), (0.3, 0.3, h), col, outline=0.012, layer="fg" if i == 0 else "mid")
    pot, plant = toon.mat("hpot", "#c86a3a"), toon.mat("hplant", "#4f9a3e")
    for y in (0.5, 8.5):
        _vn.group(f"plant{y}", [_vn.tube("plantpot", (w - 0.35, y, 0), (w - 0.35, y, 0.45), 0.22, pot, outline=0.008, r2=0.17)],
                  [mesh.sphere("plantleaves", (w - 0.35, y, 0.75), 0.35, plant, scale=(1, 1, 1.1), seg=14, outline=0.008)])
    mesh.box("fountain", (w - 0.3, 3.8, 0.5), (0.4, 0.5, 1.0), toon.mat("hfount", "#c9d1d8", spec=0.3), outline=0.01)
    _vn.hang(mesh.box("noticeboard", (w - 0.04, 10.0, 1.6), (0.03, 1.4, 0.9), toon.mat("hcork", "#c79a63"), outline=0.008))
    for j in range(4):
        _vn.hang(mesh.box("notice", (w - 0.06, 9.6 + (j % 2) * 0.6, 1.45 + (j // 2) * 0.35), (0.01, 0.4, 0.28),
                          toon.mat(f"hnote{j}", ["#ffffff", "#f7e08a", "#9ed0f0", "#f4a6b8"][j])))
    _vn.hang(*[mesh.box("noticeframe", (w - 0.03, 10.0, 1.6), (0.02, 1.5, 1.0), toon.mat("hframe", "#3f6f8a"))])
    for i in range(5):
        _vn.ceiling_lamp(0, d0 + 2 + i * 4, h, 1.0, axis="y")
    mesh.box("yard", (-12, 5, -0.25), (20, 40, 0.1), toon.mat("hyard", "#d9c9a4"), layer="far")
    for i in range(6):
        _vn.tree(-6.0 - (i % 2) * 3, -4 + i * 3.5, 1.2, kind="bang", seed=seed + i)
    _vn.tube("flagpole", (-11, 8, -0.2), (-11, 8, 8), 0.06, toon.mat("hpole", "#d6dde6"), layer="far")
    mesh.box("otherblock", (-18, 6, 4), (3, 26, 8.5), toon.mat("hblock", "#f4e0a8"), outline=0.015, layer="far")
    for r in range(3):
        _vn.hang(mesh.box("blockwindows", (-16.48, 6, 1.5 + r * 2.6), (0.02, 22, 0.8), toon.mat("hbwin", "#7fa8c0"), layer="far"))
    sun = lights.preset(k, light)
    sun["cu_source"] = "sky"
    _vn.src(lights.lamp("AREA", "corridor", (0, 5, h - 0.1), (0, 0, 0), 260, "#fff6e4", size=8), "lamptube")
    k.objects.update({"look": (0.2, 6.0, 1.3), "cam_dir": (0.1, -1.0, 0.0),
                      "floor": (-w + 0.4, w - 0.4, d0 + 0.5, d1 - 0.5), "walk": [(0.0, d0 + 1.0), (0.0, d1 - 1.0)]})
    return k.objects
