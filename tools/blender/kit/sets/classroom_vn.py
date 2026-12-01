"""Vietnamese classroom (specs/047): x -5..5, y -7 (open back of the room, camera side) .. 6 (front wall with the board).
A green board with a teacher's platform and desk; long two-seat desks with benches in four rows, aisle at x = 0;
barred windows on the left wall onto a corridor railing and bàng trees; ceiling fans and tube lights; a slogan
banner above the board, a timetable, a small bookcase and a flower pot.
k.objects["seats"]: where k.crowd() puts seated classmates; "teacher": where the teacher stands.
Layers: fg the nearest row, mid the room, bg the front wall, far the yard."""
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 7):
    random.seed(seed)
    w, d0, d1, h = 5.0, -7.0, 6.0, 3.5
    wall, low, ceil = toon.mat("vwall", "#f4e7b8"), toon.mat("vwains", "#6f9fc0"), toon.mat("vceil", "#fbf6e6")
    floor = toon.mat("vfloor", "#c9b48f", tex="tiles", tex_col="#b9a27c")
    _vn.room(w, d0, d1, h, wall, floor, ceil, left=False)
    mesh.box("frontwains", (0, d1 - 0.01, 0.5), (2 * w, 0.04, 1.0), low, layer="bg")
    mesh.box("rightwains", (w - 0.01, 0, 0.5), (0.04, d1 - d0, 1.0), low)
    frame, glass = toon.mat("vframe", "#3f6f8a"), toon.mat("vglass", "#c6e6f4")
    wins = [(-5.5, -3.3), (-2.0, 0.2), (1.5, 3.7)]
    ys = [d0] + [v for a in wins for v in a] + [d1]
    for i in range(0, len(ys), 2):
        mesh.box("lwall", (-w - 0.05, (ys[i] + ys[i + 1]) / 2, h / 2), (0.1, ys[i + 1] - ys[i], h), wall)
    for y0, y1 in wins:
        cy, ly = (y0 + y1) / 2, y1 - y0
        _vn.hang(mesh.box("lwall_lo", (-w - 0.05, cy, 0.5), (0.1, ly, 1.0), low),
                 mesh.box("lwall_hi", (-w - 0.05, cy, 3.05), (0.1, ly, 0.9), wall))
        _vn.barred_window(-w - 0.02, cy, 1.8, ly - 0.1, 1.5, "y", frame, glass)
    rail = toon.mat("rail", "#2f6f6a")
    mesh.box("corridor", (-6.5, 0, -0.04), (3.0, 20, 0.1), toon.mat("corfloor", "#d9cbb0"), layer="far")
    for i in range(14):
        _vn.hang(mesh.box("railpost", (-7.6, -6.5 + i, 0.5), (0.05, 0.05, 1.0), rail, layer="far"))
    _vn.hang(mesh.box("railtop", (-7.6, 0, 1.0), (0.08, 14, 0.06), rail, layer="far"))
    for i in range(4):
        _vn.tree(-10.5, -6 + i * 3.6, 1.1, kind="bang", seed=seed + i)
    # front wall: board, platform, teacher's desk
    board = mesh.box("greenboard", (0.6, d1 - 0.05, 1.75), (4.2, 0.05, 1.3), toon.mat("gboard", "#2f6a4f"), outline=0.012, layer="bg")
    _vn.hang(board, mesh.box("boardframe", (0.6, d1 - 0.03, 1.75), (4.4, 0.03, 1.5), toon.mat("bframe", "#7a5434"), layer="bg"),
             mesh.box("chalkledge", (0.6, d1 - 0.12, 1.07), (4.2, 0.12, 0.04), toon.mat("bframe", "#7a5434"), layer="bg"))
    chalk = toon.mat("chalk", "#f4f1e6")
    for r in range(3):
        _vn.hang(mesh.box("chalkline", (-0.6 + r * 0.3, d1 - 0.085, 2.1 - r * 0.28), (1.4 - r * 0.3, 0.01, 0.05), chalk, layer="bg"))
    _vn.hang(mesh.box("chalkdate", (2.0, d1 - 0.085, 2.2), (0.9, 0.01, 0.06), chalk, layer="bg"))
    plat = toon.mat("platform", "#a8754a")
    mesh.box("platform", (0.6, d1 - 0.9, 0.1), (5.4, 1.6, 0.2), plat, outline=0.01, layer="bg")
    _vn.table("teacherdesk", -1.2, d1 - 1.1, 1.4, 0.7, 0.95, toon.mat("tdesk", "#8a5a34"), toon.mat("tleg", "#5a3a24"), layer="bg")
    mesh.box("teacherbooks", (-1.4, d1 - 1.1, 1.01), (0.35, 0.25, 0.08), toon.mat("tbook", "#d9443a"), outline=0.005, layer="bg")
    _vn.tube("vase", (-0.75, d1 - 1.05, 0.975), (-0.75, d1 - 1.05, 1.2), 0.07, toon.mat("vase", "#e9edf2"), layer="bg")
    for i in range(3):
        mesh.sphere("flower", (-0.75 + (i - 1) * 0.06, d1 - 1.05, 1.25 + 0.02 * (i % 2)), 0.05,
                    toon.mat(f"flower{i}", ["#e8556a", "#f08a2a", "#d9443a"][i]), seg=10, layer="bg")
    _vn.banner(0.6, d1 - 0.06, 2.95, 4.6, lines=1, layer="bg")
    _vn.hang(mesh.box("timetable", (-3.6, d1 - 0.05, 1.9), (1.1, 0.03, 0.8), toon.mat("ttable", "#fbf6ea"), outline=0.01, layer="bg"))
    for r in range(4):
        _vn.hang(mesh.box("ttrow", (-3.6, d1 - 0.07, 2.15 - r * 0.17), (0.9, 0.01, 0.04), toon.mat("ttink", "#5a6470"), layer="bg"))
    mesh.box("bookcase", (4.1, d1 - 0.3, 0.7), (1.2, 0.45, 1.4), toon.mat("bcase", "#a8754a"), outline=0.012, layer="bg")
    for i in range(8):
        mesh.box("caseb", (3.62 + i * 0.13, d1 - 0.35, 1.55), (0.1, 0.3, 0.3),
                 toon.mat(f"cb{i % 4}", ["#d9443a", "#2f6fd0", "#5bb07a", "#8a7ad8"][i % 4]), outline=0.005, layer="bg")
    _vn.tube("broom", (4.8, d1 - 0.15, 0), (4.75, d1 - 0.12, 1.2), 0.02, toon.mat("broom", "#c9a24a"), layer="bg")
    _vn.tube("bin", (-4.5, d1 - 0.4, 0), (-4.5, d1 - 0.4, 0.45), 0.18, toon.mat("vbin", "#3f7fd0"), outline=0.008, layer="bg")
    # two-seat desks with benches
    desk, leg, seatm = toon.mat("vdesk", "#d9a35c"), toon.mat("vleg", "#4a4f5e"), toon.mat("vbench", "#b9824a")
    books = ["#d9443a", "#2f6fd0", "#5bb07a", "#8a7ad8", "#e8923a", "#3fa0a0"]
    seats = []
    for ri, ry in enumerate((2.2, 0.2, -1.8, -3.8)):
        layer = "fg" if ri == 3 else "mid"
        for cx in (-2.4, 2.4):
            _vn.table("vdesktop", cx, ry, 2.2, 0.55, 0.75, desk, leg, layer=layer)
            _vn.hang(mesh.box("vdeskfront", (cx, ry + 0.26, 0.5), (2.1, 0.03, 0.4), desk, layer=layer))
            _vn.bench("vbenchseat", cx, ry - 0.55, 2.1, seatm, leg, layer=layer)
            for j, sx in enumerate((-0.55, 0.55)):
                seats.append({"at": (cx + sx, ry - 0.55, 0.0), "face": 0, "row": ri, "col": j})
                if random.random() < 0.7:
                    mesh.box("notebook", (cx + sx + random.uniform(-0.1, 0.1), ry - 0.05, 0.79), (0.32, 0.24, 0.02),
                             toon.mat(f"nb{(ri + j) % 6}", books[(ri + j) % 6]), outline=0.005, layer=layer)
            if random.random() < 0.6:
                _vn.tube("pencilcase", (cx - 0.1, ry + 0.1, 0.8), (cx + 0.15, ry + 0.1, 0.8), 0.03,
                          toon.mat("pcase", "#e8556a"), layer=layer)
    for i, fy in enumerate((-3.5, 1.0)):
        for fx in (-2.4, 2.4):
            _vn.fan(fx, fy, h, seed=seed + 3 * i + int(fx))
    for fy in (-5.0, -1.2, 2.8):
        for fx in (-2.4, 2.4):
            _vn.ceiling_lamp(fx, fy, h, 1.2)
    lights.preset(k, light, energy=2.2)
    _vn.src(lights.lamp("AREA", "room", (0, 0, h - 0.15), (0, 0, 0), 300, "#fff6e4", size=6), "lamptube")
    _vn.src(lights.lamp("AREA", "windowfill", (-w + 0.3, 0, 1.9), (0, -90, 0), 120, "#fff4dc", size=4), "window")
    k.objects.update({"look": (0.4, 1.5, 1.2), "cam_dir": (0.1, -1.0, 0.0), "seats": seats, "teacher": (0.6, d1 - 0.9, 0.2),
                      "floor": (-w + 0.5, w - 0.5, d0 + 0.5, d1 - 1.8), "walk": [(0.0, d0 + 1.0), (0.0, d1 - 2.0)]})
    return k.objects
