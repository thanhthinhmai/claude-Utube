"""Neighbourhood park, Vietnamese (specs/047), outdoors: a grass lawn x -12..12, y -8..14 with a curved brick path, a
small lake on the right with a railing, stone benches, street lamps, a picnic mat with a basket, an ice-cream cart,
bàng and round trees, flower beds and apartment blocks far behind. k.objects["mat"] is the picnic mat centre,
"seats" the places around it. Layers: fg the nearest flower bed, mid the lawn, bg the lake and trees, far the blocks."""
import math
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 23):
    random.seed(seed)
    grass, path = toon.mat("grass", "#8cc46a"), toon.mat("brick", "#d9a27a", tex="tiles", tex_col="#c98c66")
    mesh.box("ground", (0, 3, -0.06), (40, 40, 0.1), grass)
    for i in range(12):                                                    # curved path
        t = i / 11
        x, y = -8 + 14 * t, -6 + 16 * t + 2.5 * math.sin(t * math.pi)
        mesh.box("pathtile", (x, y, -0.005), (2.0, 1.8, 0.02), path, rot=(0, 0, math.radians(35)))
    water, edge = toon.mat("lake", "#6fb8d8", spec=0.4, rough=0.2), toon.mat("lakeedge", "#c9c2b0")
    mesh.sphere("lake", (7.5, 7, -0.03), 4.2, water, scale=(1, 1, 0.008), seg=48, layer="bg")
    mesh.torus("lakeedge", (7.5, 7, 0.0), 4.25, 0.12, edge, segs=48, layer="bg")
    rail = toon.mat("prail", "#3a5a4a")
    for i in range(10):
        a = math.radians(200 + i * 14)
        mesh.box("lakerailpost", (7.5 + 4.6 * math.cos(a), 7 + 4.6 * math.sin(a), 0.45), (0.06, 0.06, 0.9), rail, layer="bg")
    mesh.box("lotus", (6.5, 6.2, 0.0), (0.5, 0.5, 0.02), toon.mat("lotusleaf", "#4f9a3e"), layer="bg")
    mesh.sphere("lotusflower", (6.5, 6.2, 0.08), 0.12, toon.mat("lotusflower", "#f4a6b8"), seg=10, layer="bg")
    stone, sleg = toon.mat("stone", "#b8b4aa"), toon.mat("stoneleg", "#9a968c")
    for bx, by in ((-6.5, 4.0), (-1.0, 9.5), (3.0, -1.5)):
        _vn.bench("stonebench", bx, by, 1.6, stone, sleg, seat_h=0.42, depth=0.45)
    pole, glow = toon.mat("lamppole", "#2f3a44"), toon.mat("lampglow", "#fff6d0", emit=True)
    for lx, ly in ((-9.0, 0.0), (-3.0, 11.5), (2.5, 3.5)):
        _vn.tube("streetlamp", (lx, ly, 0), (lx, ly, 3.2), 0.06, pole, outline=0.006)
        mesh.sphere("lampglobe", (lx, ly, 3.35), 0.2, glow, seg=12)
    # picnic mat, basket, food
    mx, my = -2.0, 2.0
    mesh.box("picnicmat", (mx, my, 0.005), (2.4, 1.8, 0.01), toon.mat("mat", "#e8556a"))
    for i in range(4):
        mesh.box("matstripe", (mx - 0.9 + i * 0.6, my, 0.012), (0.18, 1.8, 0.004), toon.mat("matw", "#fbf3e0"))
    mesh.box("basket", (mx + 0.7, my + 0.4, 0.17), (0.5, 0.35, 0.3), toon.mat("basket", "#c98a4a"), outline=0.008, bevel=0.02)
    _vn.hang(mesh.torus("baskethandle", (mx + 0.7, my + 0.4, 0.34), 0.2, 0.02, toon.mat("basket", "#c98a4a"), rot=(math.pi / 2, 0, 0)))
    mesh.box("lunchbox", (mx - 0.5, my - 0.2, 0.05), (0.35, 0.25, 0.08), toon.mat("lunchbox", "#4f86d0"), outline=0.005)
    mesh.sphere("watermelon", (mx - 0.1, my + 0.5, 0.08), 0.12, toon.mat("melon", "#3f8a3e"), scale=(1.3, 1, 0.7), seg=14)
    _vn.tube("bottle", (mx + 0.2, my - 0.4, 0.01), (mx + 0.2, my - 0.4, 0.28), 0.05, toon.mat("bottle", "#9ed0f0"))
    # ice-cream cart
    cx, cy = 4.5, 1.0
    cart = toon.mat("cart", "#5fb0c8")
    _vn.group("icecart", [_vn.tube("cartwheel", (cx - 0.5, cy - 0.4, 0.18), (cx - 0.5, cy + 0.4, 0.18), 0.18, toon.mat("tyre", "#2f3a44")),
                          mesh.box("cartleg", (cx + 0.5, cy, 0.25), (0.06, 0.06, 0.5), toon.mat("tyre", "#2f3a44"))],
              [mesh.box("cartbox", (cx, cy, 0.85), (1.3, 0.8, 0.7), cart, outline=0.012, bevel=0.03),
               _vn.tube("umbrellapole", (cx, cy, 1.2), (cx, cy, 2.3), 0.025, toon.mat("upole", "#e9edf2")),
               mesh.sphere("umbrella", (cx, cy, 2.3), 0.9, toon.mat("umbrella", "#f4a6b8"), scale=(1, 1, 0.3), seg=16, outline=0.008)])
    for i in range(3):
        _vn.hang(mesh.sphere("conescoop", (cx - 0.3 + i * 0.3, cy - 0.41, 1.0), 0.07, toon.mat(f"scoop{i}", ["#fbe0e8", "#9a6a4a", "#b8e0a0"][i]),
                    scale=(1, 0.3, 1), seg=10))
    # trees, flowers, far blocks
    for i in range(9):
        a = i / 9
        tx = -11 + 22 * a + random.uniform(-0.8, 0.8)
        ty = 12.5 + random.uniform(-1.5, 1.5) if i % 3 else -3.0 + 10 * a
        if 3 < tx < 12 and 2 < ty < 12:
            ty = 13.5
        _vn.tree(tx, ty, random.uniform(0.9, 1.3), layer="bg", kind=["bang", "round", "dark"][i % 3], seed=seed + i)
    for i in range(7):
        fx = -9 + i * 1.1
        mesh.box("flowerbed", (fx, -5.5, 0.12), (1.0, 0.6, 0.24), toon.mat("bed", "#a8754a"), outline=0.006, layer="fg")
        for j in range(3):
            mesh.sphere("flowerhead", (fx - 0.3 + j * 0.3, -5.5, 0.34), 0.1,
                        toon.mat(f"fh{(i + j) % 4}", ["#e8556a", "#f08a2a", "#fbe0e8", "#d9443a"][(i + j) % 4]), seg=8, layer="fg")
    blocks = ["#f2d8b8", "#cfe2ea", "#f4c8b0", "#e2e8c8"]
    for i in range(6):
        bx, bh = -14 + i * 5.5, random.uniform(8, 14)
        mesh.box("apartment", (bx * 1.6, 34, bh / 2), (4.5, 3.0, bh), toon.mat(f"apt{i % 4}", blocks[i % 4]), outline=0.015, layer="far")
        for r in range(int(bh // 1.6)):
            _vn.hang(mesh.box("aptwindows", (bx * 1.6, 32.48, 1.2 + r * 1.6), (3.6, 0.02, 0.5), toon.mat("aptwin", "#7fa8c0"), layer="far"))
    sun = lights.preset(k, light)
    sun["cu_source"] = "sky"
    seats = [{"at": (mx + dx, my + dy, 0.0), "face": f} for dx, dy, f in ((-0.8, -0.5, 30), (0.6, -0.6, -30), (0.0, 0.7, 180))]
    k.objects.update({"look": (0.0, 3.0, 1.0), "cam_dir": (0.15, -1.0, 0.0), "mat": (mx, my, 0.0), "seats": seats,
                      "floor": (-9.0, 9.0, -5.0, 11.0), "walk": [(-8.0, -6.0), (6.0, 10.0)]})
    return k.objects
