"""Inside a school shuttle bus (specs/047): the aisle runs along +y (x -1.2..1.2, y -5 rear .. 5 front). Pairs of seats
on both sides of the aisle, windows with a street passing outside (houses, trees), grab rails, the driver's seat with
the wheel, dashboard and windscreen at the front. The camera usually looks from the back toward the driver.
k.objects["driver"] is the driver's seat, "seats" the passenger places. Layers: fg the nearest seats, mid the cabin,
bg the front, far the street."""
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 47):
    random.seed(seed)
    w, d0, d1, h = 1.2, -5.0, 5.0, 2.2
    shell, floor = toon.mat("bshell", "#f4f1e6"), toon.mat("bfloor", "#5a6470")
    mesh.box("floor", (0, 0, -0.05), (2 * w, d1 - d0, 0.1), floor)
    mesh.box("ceiling", (0, 0, h + 0.05), (2 * w + 0.2, d1 - d0, 0.1), shell)
    for s in (-1, 1):
        mesh.box("sidewall", (s * (w + 0.05), 0, 0.45), (0.1, d1 - d0, 0.9), toon.mat("bside", "#3f7fd0"))
        _vn.hang(mesh.box("sideupper", (s * (w + 0.05), 0, h - 0.15), (0.1, d1 - d0, 0.3), shell))
        for i in range(6):
            y = d0 + 0.85 + i * 1.6
            _vn.hang(mesh.box("window", (s * (w + 0.06), y, 1.4), (0.03, 1.35, 0.9), toon.mat("bglass", "#cfeaf6")),
                     mesh.box("pillar", (s * (w + 0.04), y + 0.78, 1.4), (0.08, 0.12, 1.0), shell))
    mesh.box("rearwall", (0, d0 - 0.05, h / 2), (2 * w, 0.1, h), shell)
    seat, frame = toon.mat("bseat", "#c8423a"), toon.mat("bseatframe", "#8a96a2", spec=0.3)
    seats = []
    for i in range(5):
        y = d0 + 1.0 + i * 1.5
        layer = "fg" if i == 0 else "mid"
        for s in (-1, 1):
            x = s * (w - 0.45)
            _vn.group(f"seat{i}{s}", [mesh.box("seatleg", (x, y, 0.2), (0.7, 0.05, 0.4), frame, layer=layer)],
                      [mesh.box("seatcushion", (x, y, 0.45), (0.78, 0.48, 0.12), seat, outline=0.01, bevel=0.03, layer=layer),
                       mesh.box("seatback", (x, y - 0.24, 0.85), (0.78, 0.1, 0.7), seat, outline=0.01, bevel=0.03, layer=layer),
                       _vn.tube("seathandle", (x - 0.35, y - 0.3, 1.22), (x + 0.35, y - 0.3, 1.22), 0.02, frame, layer=layer)])
            seats += [{"at": (x - 0.18, y, 0.0), "face": 0}, {"at": (x + 0.18, y, 0.0), "face": 0}]
    for s in (-1, 1):
        _vn.hang(_vn.tube("grabrail", (s * 0.45, d0 + 0.3, h - 0.15), (s * 0.45, d1 - 1.2, h - 0.15), 0.02, frame))
    # front: driver, wheel, dashboard, windscreen
    fy = d1 - 0.6
    mesh.box("dashboard", (0, fy + 0.4, 0.45), (2 * w, 0.5, 0.9), toon.mat("dash", "#33384a"), outline=0.01, layer="bg")
    _vn.group("driverseat", [mesh.box("dseatbase", (-0.55, fy - 0.4, 0.22), (0.45, 0.45, 0.44), frame, layer="bg")],
              [mesh.box("dseat", (-0.55, fy - 0.4, 0.5), (0.55, 0.5, 0.12), toon.mat("dseat", "#33384a"), outline=0.01, layer="bg"),
               mesh.box("dseatback", (-0.55, fy - 0.68, 0.9), (0.55, 0.1, 0.7), toon.mat("dseat", "#33384a"), outline=0.01, layer="bg")])
    _vn.hang(mesh.torus("wheel", (-0.55, fy + 0.05, 1.0), 0.22, 0.025, toon.mat("wheel", "#1d1b2e"), rot=(1.1, 0, 0), outline=0.004, layer="bg"),
             _vn.tube("column", (-0.55, fy + 0.3, 0.85), (-0.55, fy + 0.08, 0.98), 0.03, toon.mat("wheel", "#1d1b2e"), layer="bg"),
             mesh.box("windscreen", (0, d1 + 0.02, 1.45), (2 * w, 0.03, 1.1), toon.mat("bwind", "#cfeaf6"), layer="bg"),
             mesh.box("mirror", (0, d1 - 0.05, 2.05), (0.5, 0.05, 0.12), toon.mat("mirror", "#9ab8c8", spec=0.5), outline=0.006, layer="bg"),
             mesh.box("routesign", (0.6, d1 - 0.05, 2.05), (0.6, 0.03, 0.15), toon.mat("route", "#f08a2a", emit=True), layer="bg"))
    mesh.sphere("dashtoy", (0.5, fy + 0.35, 0.96), 0.06, toon.mat("dashtoy", "#5bb07a"), seg=10, layer="bg")
    for i in range(3):
        _vn.ceiling_lamp(0, d0 + 1.5 + i * 3.0, h, 0.9, axis="y")
    # the street outside
    road = toon.mat("road", "#7a7f88")
    mesh.box("road", (0, 0, -0.6), (40, 60, 0.1), road, layer="far")
    houses = ["#f2d8b8", "#cfe2ea", "#f4c8b0", "#e2e8c8", "#f7e08a"]
    for s in (-1, 1):
        for i in range(8):
            y = -14 + i * 4
            mesh.box("shophouse", (s * 7.5, y, 2.5), (3.0, 3.6, 6.0), toon.mat(f"house{i % 5}", houses[(i + (s > 0)) % 5]),
                     outline=0.015, layer="far")
            _vn.hang(mesh.box("awning", (s * 5.9, y, 2.3), (0.3, 3.2, 0.15), toon.mat("awning", ["#c8423a", "#3fa0a0"][i % 2]), layer="far"))
            if i % 2:
                _vn.tree(s * 4.2, y + 2, 0.9, layer="far", kind="round", seed=seed + i + (s > 0) * 9)
    sun = lights.preset(k, light, energy=2.5)
    sun["cu_source"] = "window"
    _vn.src(lights.lamp("AREA", "cabin", (0, 0, h - 0.1), (0, 0, 0), 120, "#fff6e4", size=3), "lamptube")
    k.objects.update({"look": (0.0, 2.5, 1.1), "cam_dir": (0.0, -1.0, 0.0), "driver": (-0.55, fy - 0.4, 0.0), "seats": seats,
                      "floor": (-0.3, 0.3, d0 + 0.3, d1 - 1.2), "walk": [(0.0, d0 + 0.5), (0.0, d1 - 1.3)]})
    return k.objects
