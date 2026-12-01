"""School canteen, Vietnamese (specs/047): x -6..6, y -7 (open front) .. 7 (back wall). A serving counter along the back
wall with steel trays, rice pots and a menu board; long tables with benches in three rows (aisle at x = 0); ceiling
fans and tube lights; barred windows on the left wall onto the school yard (bàng trees). The line queues along the
counter: k.objects["queue"] is where k.crowd() puts the students in line, "seats" the bench places.
Layers: fg the nearest table, mid the room, bg the counter and back wall, far the yard."""
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 11):
    random.seed(seed)
    w, d0, d1, h = 6.0, -7.0, 7.0, 3.4
    wall, low, ceil = toon.mat("cwall", "#f3ead2"), toon.mat("cwains", "#7fb0a8"), toon.mat("cceil", "#faf6ea")
    floor = toon.mat("cfloor", "#d8d2c2", tex="tiles", tex_col="#c4bca8")
    _vn.room(w, d0, d1, h, wall, floor, ceil, left=False)
    mesh.box("backwains", (0, d1 - 0.01, 0.55), (2 * w, 0.04, 1.1), low, layer="bg")
    mesh.box("rightwains", (w - 0.01, 0, 0.55), (0.04, d1 - d0, 1.1), low)
    frame, glass = toon.mat("cframe", "#4f7f8a"), toon.mat("cglass", "#bfe3f2")
    wins = [(-5.0, -2.6), (-1.2, 1.2), (2.6, 5.0)]
    ys = [d0] + [v for a in wins for v in a] + [d1]
    for i in range(0, len(ys), 2):
        mesh.box("lwall", (-w - 0.05, (ys[i] + ys[i + 1]) / 2, h / 2), (0.1, ys[i + 1] - ys[i], h), wall)
    for y0, y1 in wins:
        cy, ly = (y0 + y1) / 2, y1 - y0
        _vn.hang(mesh.box("lwall_lo", (-w - 0.05, cy, 0.5), (0.1, ly, 1.0), low),
                 mesh.box("lwall_hi", (-w - 0.05, cy, 3.0), (0.1, ly, 0.8), wall))
        _vn.barred_window(-w - 0.02, cy, 1.8, ly - 0.1, 1.5, "y", frame, glass)
    mesh.box("yard", (-13, 0, -0.06), (14, 40, 0.1), toon.mat("yard", "#d9c9a4"), layer="far")
    for i in range(5):
        _vn.tree(-9.5 + (i % 2) * 1.5, -6 + i * 3.2, 1.0 + 0.1 * (i % 3), kind="bang", seed=seed + i)
    # serving counter (quầy cơm)
    steel, steeld = toon.mat("steel", "#c9d1d8", spec=0.4, rough=0.25), toon.mat("steeld", "#9aa4ae", spec=0.3)
    cnt = toon.mat("counter", "#5f8f86")
    cy0 = d1 - 1.0
    _vn.group("counter", [mesh.box("counterbody", (-0.3, cy0, 0.45), (8.6, 0.8, 0.9), cnt, outline=0.012, layer="bg")],
              [mesh.box("countertop", (-0.3, cy0, 0.92), (8.8, 0.9, 0.05), steel, outline=0.01, layer="bg"),
               mesh.box("sneeze", (0.5, cy0 - 0.38, 1.3), (7.0, 0.015, 0.28), toon.mat("glassguard", "#eef8fb"), layer="bg")])
    for i in range(6):                                                    # food trays in the counter
        x = -2.4 + i * 1.15
        col = ["#e9d9a8", "#7fb05a", "#c86a3a", "#f0e6c8", "#b5492f", "#8cc06a"][i]
        mesh.box("foodpan", (x, cy0 + 0.05, 0.96), (0.95, 0.5, 0.04), steeld, outline=0.006, layer="bg")
        mesh.box("food", (x, cy0 + 0.05, 0.985), (0.85, 0.42, 0.02), toon.mat(f"food{i}", col), layer="bg")
    for i, x in enumerate((-3.3, -3.85)):                                   # rice pots
        _vn.tube("ricepot", (x, cy0 + 0.1, 0.95), (x, cy0 + 0.1, 1.3), 0.24, steeld, outline=0.008, layer="bg")
        _vn.tube("potlid", (x, cy0 + 0.1, 1.3), (x, cy0 + 0.1, 1.34), 0.26, steel, outline=0.006, layer="bg")
        mesh.sphere("potknob", (x, cy0 + 0.1, 1.37), 0.04, toon.mat("knob", "#33384a"), seg=8, layer="bg")
    for i in range(10):                                                   # tray stack
        mesh.box("traystack", (-4.35, cy0 - 0.1, 0.96 + i * 0.025), (0.3, 0.36, 0.02), steel, outline=0.004, layer="bg")
    menu = mesh.box("menuboard", (0.5, d1 - 0.04, 2.35), (3.2, 0.04, 1.0), toon.mat("menu", "#2f5a48"), outline=0.012, layer="bg")
    _vn.hang(menu, mesh.box("menuframe", (0.5, d1 - 0.02, 2.35), (3.35, 0.03, 1.15), toon.mat("cwood", "#8a5a34"), layer="bg"))
    chalk = toon.mat("chalk", "#f4f1e6")
    for r in range(4):
        for c in range(3):
            _vn.hang(mesh.box("menuline", (-0.55 + c * 1.05, d1 - 0.07, 2.65 - r * 0.2), (0.7 if (r + c) % 2 else 0.5, 0.01, 0.05),
                              chalk, layer="bg"))
    _vn.banner(-3.6, d1 - 0.05, 2.5, 2.4, lines=1, layer="bg")
    _vn.hang(mesh.box("clockc", (4.4, d1 - 0.05, 2.6), (0.42, 0.04, 0.42), toon.mat("clockface", "#ffffff"), outline=0.01, layer="bg"))
    mesh.box("drinkfridge", (5.2, d1 - 0.5, 0.95), (0.9, 0.7, 1.9), toon.mat("fridge", "#d8e6ee"), outline=0.012, layer="bg")
    for i in range(4):
        _vn.hang(mesh.box("drinkrow", (5.2, d1 - 0.86, 0.5 + i * 0.4), (0.7, 0.02, 0.18),
                 toon.mat(f"drink{i}", ["#e85a4a", "#4f86d0", "#5bb07a", "#f0a040"][i]), layer="bg"))
    _vn.bench("trashbin", 5.4, 3.0, 0.45, toon.mat("bin", "#3f7f5a"), toon.mat("binleg", "#2f5f44"), seat_h=0.55, depth=0.45, axis="y")
    # tables and benches
    top, leg, seatm = toon.mat("ctable", "#e8dcc0"), toon.mat("cleg", "#4a4f5e"), toon.mat("cbench", "#4f86a8")
    seats, cups = [], toon.mat("cup", "#e85a4a")
    for ri, ty in enumerate((-4.6, -1.6, 1.4)):
        layer = "fg" if ri == 0 else "mid"
        for cx in (-3.0, 3.0):
            _vn.table("ctabletop", cx, ty, 3.4, 0.85, 0.75, top, leg, layer=layer)
            for s in (-1, 1):
                _vn.bench("cbench", cx, ty + s * 0.75, 3.2, seatm, leg, layer=layer)
                for j in range(4):
                    seats.append({"at": (cx - 1.2 + j * 0.8, ty + s * 0.75, 0.0), "face": 0 if s < 0 else 180, "row": ri})
            for j in range(3):
                if random.random() < 0.7:
                    tx = cx - 1.1 + j * 1.1 + random.uniform(-0.2, 0.2)
                    mesh.box("tray", (tx, ty + random.uniform(-0.15, 0.15), 0.79), (0.45, 0.32, 0.03), steel, outline=0.005, layer=layer)
                    mesh.sphere("ricebowl", (tx - 0.1, ty, 0.84), 0.08, toon.mat("rice", "#fbf6ea"), scale=(1, 1, 0.6), seg=12, layer=layer)
            _vn.tube("cupc", (cx + 1.4, ty, 0.775), (cx + 1.4, ty, 0.9), 0.04, cups, layer=layer)
    for i, fy in enumerate((-4.0, 0.0, 4.0)):
        for fx in (-3.0, 3.0):
            _vn.fan(fx, fy, h, seed=seed + i)
        _vn.ceiling_lamp(0, fy, h, 1.4, axis="y")
    queue = [(-2.6 + i * 0.75, cy0 - 1.0, 0.0) for i in range(8)]
    lights.preset(k, light, energy=2.0)
    _vn.src(lights.lamp("AREA", "room", (0, 0, h - 0.15), (0, 0, 0), 320, "#fff6e4", size=7), "lamptube")
    _vn.src(lights.lamp("AREA", "windowfill", (-w + 0.3, 0, 1.9), (0, -90, 0), 120, "#fff4dc", size=4), "window")
    k.objects.update({"look": (0.0, 2.0, 1.1), "cam_dir": (0.25, -1.0, 0.0), "seats": seats, "queue": queue,
                      "floor": (-w + 0.5, w - 0.5, d0 + 0.5, d1 - 1.6), "walk": [(-3.5, cy0 - 1.0), (3.5, cy0 - 1.0)]})
    return k.objects
