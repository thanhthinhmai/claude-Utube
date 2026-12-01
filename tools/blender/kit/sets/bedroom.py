"""Kid's bedroom, Vietnamese home (specs/047): x -2.5..2.5, y -3 (open front) .. 2.5 (back wall). A single bed with a
pillow and a thin blanket on the right, a study desk with a lamp, books and a pen pot under a barred window on the
back wall, a wardrobe on the left, a shelf with toys, a wall fan, a calendar and a poster.
k.objects["bed"] is the pillow end of the bed, "desk" the desk chair. Layers: fg the bed foot, mid the room, bg the
back wall, far the street outside."""
import random

from kit import light as lights
from kit import mesh, toon
from kit.sets import _vn


def build(k, light: str = "day", seed: int = 41):
    random.seed(seed)
    w, d0, d1, h = 2.5, -3.0, 2.5, 3.0
    wall, floor = toon.mat("bwall", "#cfe2ea"), toon.mat("bfloor", "#c89a6a", tex="planks")
    _vn.room(w, d0, d1, h, wall, floor, toon.mat("bceil", "#f6f8f8"))
    mesh.box("skirting", (0, d1 - 0.01, 0.06), (2 * w, 0.03, 0.12), toon.mat("bskirt", "#ffffff"), layer="bg")
    frame, glass = toon.mat("bframe", "#ffffff"), toon.mat("bglass", "#b8dff0")
    _vn.barred_window(-0.6, d1 - 0.03, 1.75, 1.4, 1.1, "x", frame, glass, bars=6, layer="bg")
    _vn.hang(mesh.box("curtainl", (-1.45, d1 - 0.08, 1.75), (0.3, 0.04, 1.4), toon.mat("curtain", "#f4a6b8"), layer="bg"),
             mesh.box("curtainr", (0.25, d1 - 0.08, 1.75), (0.3, 0.04, 1.4), toon.mat("curtain", "#f4a6b8"), layer="bg"))
    mesh.box("street", (0, 8, 0.4), (14, 0.1, 6), toon.mat("bhouse", "#f2d8b8"), layer="far")
    # bed
    bed, sheet = toon.mat("bedwood", "#a8754a"), toon.mat("bsheet", "#9ed0f0")
    bx, by = 1.6, 0.2
    _vn.group("bed", [mesh.box("bedbase", (bx, by, 0.2), (1.1, 2.1, 0.4), bed, outline=0.012)],
              [mesh.box("mattress", (bx, by, 0.48), (1.0, 2.0, 0.16), sheet, outline=0.01, bevel=0.03),
               mesh.box("headboard", (bx, by + 1.08, 0.7), (1.1, 0.06, 0.9), bed, outline=0.012),
               mesh.box("blanket", (bx, by - 0.35, 0.58), (1.04, 1.2, 0.06), toon.mat("blanket", "#e8923a"), outline=0.008, bevel=0.02),
               mesh.box("pillow", (bx, by + 0.75, 0.62), (0.6, 0.35, 0.14), toon.mat("pillow", "#ffffff"), outline=0.008, bevel=0.05)])
    # desk under the window
    desk, leg = toon.mat("bdesk", "#d9a35c"), toon.mat("bleg", "#6b4a32")
    _vn.table("studydesk", -0.6, d1 - 0.4, 1.3, 0.6, 0.75, desk, leg, layer="bg")
    _vn.group("deskchair", [mesh.box("chairleg", (-0.6, d1 - 1.0, 0.22), (0.4, 0.4, 0.44), toon.mat("bchair", "#4f86d0"))],
              [mesh.box("chairback", (-0.6, d1 - 1.2, 0.75), (0.42, 0.05, 0.5), toon.mat("bchair", "#4f86d0"), outline=0.008)])
    _vn.group("desklamp", [_vn.tube("lampbase", (-1.05, d1 - 0.3, 0.775), (-1.05, d1 - 0.3, 1.1), 0.02, toon.mat("blampb", "#33384a"), layer="bg")],
              [mesh.sphere("lampshade", (-1.0, d1 - 0.35, 1.12), 0.12, toon.mat("blamp", "#fff2b0", emit=True), scale=(1, 1, 0.6), seg=12, layer="bg")])
    for i in range(4):
        mesh.box("deskbook", (-0.35 + i * 0.07, d1 - 0.25, 0.915), (0.05, 0.22, 0.28),
                 toon.mat(f"db{i}", ["#d9443a", "#2f6fd0", "#5bb07a", "#8a7ad8"][i]), outline=0.004, layer="bg")
    _vn.tube("penpot", (-0.05, d1 - 0.5, 0.775), (-0.05, d1 - 0.5, 0.88), 0.04, toon.mat("penpot", "#e8556a"), layer="bg")
    mesh.box("notebookopen", (-0.6, d1 - 0.5, 0.785), (0.4, 0.28, 0.01), toon.mat("paper", "#fbf6ea"), layer="bg")
    # wardrobe, shelf, fan, calendar, poster
    mesh.box("wardrobe", (-w + 0.35, -0.6, 1.0), (0.6, 1.3, 2.0), toon.mat("wardrobe", "#e9d9b8"), outline=0.014)
    _vn.hang(mesh.box("wardrobeline", (-w + 0.66, -0.6, 1.0), (0.01, 0.02, 1.9), toon.mat("wline", "#a8754a")))
    _vn.hang(mesh.box("toyshelf", (1.2, d1 - 0.15, 1.9), (1.2, 0.25, 0.04), toon.mat("shelf", "#a8754a"), outline=0.008, layer="bg"))
    mesh.sphere("toyball", (0.8, d1 - 0.15, 2.02), 0.08, toon.mat("toyball", "#d9443a"), seg=12, layer="bg")
    mesh.box("toyrobot", (1.2, d1 - 0.15, 2.05), (0.12, 0.1, 0.22), toon.mat("robot", "#8a7ad8"), outline=0.005, layer="bg")
    mesh.box("toycar", (1.55, d1 - 0.15, 1.96), (0.2, 0.1, 0.08), toon.mat("toycar", "#3fa0a0"), outline=0.005, layer="bg")
    _vn.hang(mesh.sphere("wallfan", (w - 0.08, -1.6, 2.3), 0.28, toon.mat("wfan", "#e9edf2"), scale=(0.3, 1, 1), seg=16, outline=0.008))
    _vn.hang(mesh.box("calendar", (2.0, d1 - 0.03, 1.3), (0.35, 0.02, 0.5), toon.mat("calendar", "#ffffff"), outline=0.006, layer="bg"),
             mesh.box("calendarhead", (2.0, d1 - 0.04, 1.5), (0.35, 0.02, 0.1), toon.mat("calhead", "#c8423a"), layer="bg"),
             mesh.box("poster", (-w + 0.02, 1.3, 1.8), (0.02, 0.8, 1.0), toon.mat("bposter", "#3f7fd0"), outline=0.008),
             mesh.box("posterstar", (-w + 0.04, 1.3, 1.85), (0.02, 0.4, 0.4), toon.mat("bstar", "#fbf6ea")))
    mesh.box("rug", (0.3, -0.9, 0.005), (1.6, 1.0, 0.01), toon.mat("rug", "#b8e0a0"))
    mesh.box("schoolbag", (0.6, d1 - 0.9, 0.2), (0.35, 0.2, 0.4), toon.mat("bag", "#d9443a"), outline=0.008, bevel=0.04)
    _vn.hang(mesh.box("ceilinglight", (0, 0, h - 0.04), (0.5, 0.5, 0.05), toon.mat("bceill", "#fffbe8", emit=True)))
    lights.preset(k, light, energy=1.5)
    _vn.src(lights.lamp("AREA", "window", (-0.6, d1 - 0.4, 1.8), (-90, 0, 0), 90, "#fff4dc", size=1.6), "window")
    _vn.src(lights.lamp("AREA", "room", (0, 0, h - 0.1), (0, 0, 0), 120, "#fff6e4", size=2.5), "ceilinglight")
    k.objects.update({"look": (0.3, 0.8, 1.0), "cam_dir": (-0.25, -1.0, 0.0), "bed": (bx, by + 0.75, 0.6), "desk": (-0.6, d1 - 1.0, 0.0),
                      "floor": (-w + 0.8, w - 1.2, d0 + 0.4, d1 - 1.1), "walk": [(-0.4, d0 + 0.6), (0.3, 0.6)]})
    return k.objects
