"""Top-view map of a scene and the storyboard (specs/043 US1 T006, US4 T023), drawn with Pillow.

Map: the set's floor, the line of action (red, extended), the two half floors (A blue, B orange), each person (dot,
facing arrow, name) and each shot's camera (field-of-view wedge from the lens, numbered by shot)."""
import math
from pathlib import Path

from filmcheck import blocking as bk

MAP_W, MAP_H = 1000, 800
RIG_M = {"kid": 1.3, "adult": 1.3, "toddler": 0.88}   # ball@3 at scale 1: kid and adult 1260 px (head top 100), toddler 856 px
PAD = 60
RED = (214, 39, 40)
SIDE_A = (198, 219, 239)
SIDE_B = (253, 208, 162)
FLOOR = (245, 245, 240)
INK = (40, 40, 40)
CAM = (31, 119, 180)
BAD = (214, 39, 40)


def _font(size: int):
    from PIL import ImageFont
    for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


class _Frame:
    """Floor metres → map pixels (y up on the floor is up on the map)."""

    def __init__(self, floor, pts, w=MAP_W, h=MAP_H):
        xs = [floor[0][0], floor[1][0]] + [p[0] for p in pts]
        ys = [floor[0][1], floor[1][1]] + [p[1] for p in pts]
        self.x0, self.x1, self.y0, self.y1 = min(xs), max(xs), min(ys), max(ys)
        self.k = min((w - 2 * PAD) / max(self.x1 - self.x0, 1e-6), (h - 2 * PAD) / max(self.y1 - self.y0, 1e-6))
        self.w, self.h = w, h

    def __call__(self, p):
        return (PAD + (p[0] - self.x0) * self.k, self.h - PAD - (p[1] - self.y0) * self.k)


def _half_poly(fr: _Frame, line, side: str):
    """The polygon of one half of the map on one side of the line."""
    (px, py), d = line
    big = 1000.0
    a = (px - d[0] * big, py - d[1] * big)
    b = (px + d[0] * big, py + d[1] * big)
    n = (-d[1], d[0]) if side == "A" else (d[1], -d[0])
    return [fr(a), fr(b), fr((b[0] + n[0] * big, b[1] + n[1] * big)), fr((a[0] + n[0] * big, a[1] + n[1] * big))]


def draw_map(b: bk.Blocking, scene: dict, out: Path, shots_bad=None, w=MAP_W, h=MAP_H) -> Path:
    """One PNG per scene. shots_bad: shot ids drawn in red (cuts with blocking issues)."""
    from PIL import Image, ImageDraw
    bad = set(shots_bad or [])
    st = b.sets[scene["set"]]
    first = (scene.get("shots") or [None])[0]
    cast = b.cast_at(scene, first) if first else dict(scene.get("cast") or {})
    rows = [(s, b.shot_rows.get(s) or {}) for s in scene.get("shots") or []]
    grouped = {}
    for s, r in rows:
        if r.get("view"):
            grouped.setdefault(r["view"], []).append(s)
    views = [(",".join(ss), b.view(scene, vn), ss) for vn, ss in grouped.items()]
    pts = [c["at"] for c in cast.values() if c.get("at")] + [(v.frm[0], v.frm[1]) for _, v, _ in views]
    fr = _Frame(st["floor"], pts, w, h)
    img = Image.new("RGB", (w, h), (255, 255, 255))
    dr = ImageDraw.Draw(img, "RGBA")
    f12, f16, f20 = _font(14), _font(18), _font(22)
    line = b.line(scene, first) if first else None
    if line:
        dr.polygon(_half_poly(fr, line, "A"), fill=SIDE_A + (255,))
        dr.polygon(_half_poly(fr, line, "B"), fill=SIDE_B + (255,))
    (x0, y0), (x1, y1) = st["floor"]
    a, c = fr((min(x0, x1), max(y0, y1))), fr((max(x0, x1), min(y0, y1)))
    dr.rectangle([a, c], outline=INK, width=3, fill=FLOOR + (110,))
    if line:
        (px, py), d = line
        dr.line([fr((px - d[0] * 50, py - d[1] * 50)), fr((px + d[0] * 50, py + d[1] * 50))], fill=RED, width=4)
        lp = fr((px + d[0] * 0.3, py + d[1] * 0.3))
        n = (-d[1], d[0])
        dr.text(fr((px + n[0] * 0.6, py + n[1] * 0.6)), "A", fill=INK, font=f20)
        dr.text(fr((px - n[0] * 0.6, py - n[1] * 0.6)), "B", fill=INK, font=f20)
        dr.text((lp[0] + 6, lp[1] + 6), "180°", fill=RED, font=f16)
    for s, v, ss in views:
        col = BAD if bad & set(ss) else CAM
        cx, cy = fr((v.frm[0], v.frm[1]))
        half = math.atan(18.0 / v.lens)
        fd = v.floor_dir
        ang = math.atan2(fd[1], fd[0])
        L = 1.4
        p1 = fr((v.frm[0] + math.cos(ang + half) * L, v.frm[1] + math.sin(ang + half) * L))
        p2 = fr((v.frm[0] + math.cos(ang - half) * L, v.frm[1] + math.sin(ang - half) * L))
        dr.polygon([(cx, cy), p1, p2], fill=col + (50,), outline=col + (255,))
        dr.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=col)
        dr.text((cx + 9, cy - 22), s, fill=col, font=f16)
    for who, ci in cast.items():
        if not ci.get("at"):
            continue
        x, y = fr(ci["at"])
        dr.ellipse([x - 11, y - 11, x + 11, y + 11], fill=INK)
        if ci.get("face"):
            fx, fy = bk.norm(ci["face"])
            tip = fr((ci["at"][0] + fx * 0.6, ci["at"][1] + fy * 0.6))
            dr.line([(x, y), tip], fill=INK, width=4)
            dr.ellipse([tip[0] - 4, tip[1] - 4, tip[0] + 4, tip[1] + 4], fill=INK)
        dr.text((x + 14, y + 4), who, fill=INK, font=f16)
    dr.text((PAD, 16), f"scene {scene.get('id')} · {scene['set']} · line {'–'.join(b.pair(scene, first) or []) or 'gaze'}",
            fill=INK, font=f20)
    dr.text((PAD, h - 34), "red line = line of action (180°) · blue = side A · orange = side B · wedges = cameras by shot",
            fill=INK, font=f12)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out


def place(b: bk.Blocking, shot: str, scale: float = 1.0) -> dict:
    """contracts/blocking.md: {who: {x, y, scale, flip, off_frame?}} for the 2D rigs of one shot."""
    sc = b.scene_of.get(shot)
    if not sc:
        return {}
    r = b.shot_rows.get(shot) or {}
    v = b.view(sc, r["view"])
    out = {}
    for who, c in b.cast_at(sc, shot).items():
        p = v.person(c["at"], c.get("h", bk.KID_M)) if c.get("at") else None
        if not p:
            continue
        rig = p["px"] / bk.KID_PX * (bk.KID_M / RIG_M.get(c.get("age", "kid"), bk.KID_M))
        e = {"x": round(p["foot"][0], 1), "y": round(p["foot"][1], 1), "px": round(p["px"], 1),
             "scale": round(rig, 4), "flip": (-1 if c.get("face") and v.screen_side(c["face"]) < 0 else 1),
             "in_frame": who in (r.get("frame") or [])}
        if c.get("face") and bk.dot(bk.norm(c["face"]), v.floor_dir) > 0.5:
            e["view"] = "back"                         # faces away from the camera: the back of the head (a dirty shoulder)
        if not -0.1 * bk.W <= p["foot"][0] <= 1.1 * bk.W:
            e["off_frame"] = True
        out[who] = e
    return out


def draw_board(b: bk.Blocking, scene: dict, cells: list, out: Path, map_png: Path) -> Path:
    """R10: map on the left, the shots in order on the right (still or grey box), size/height under each, red mark at
    the cuts with issues. cells: [{shot, still (path or None), label, bad_cut (bool: the cut INTO this shot)}]."""
    from PIL import Image, ImageDraw
    cols = 4
    tw, th = 360, 203
    rows = max(1, math.ceil(len(cells) / cols))
    mw, mh = 600, 480
    W_ = mw + 40 + cols * (tw + 16) + 20
    H_ = max(mh + 80, 70 + rows * (th + 56))
    img = Image.new("RGB", (W_, H_), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    f16, f20 = _font(18), _font(24)
    dr.text((20, 18), f"Storyboard · scene {scene.get('id')} · {scene['set']}", fill=INK, font=f20)
    try:
        m = Image.open(map_png).convert("RGB")
        m.thumbnail((mw, mh))
        img.paste(m, (20, 60))
    except OSError:
        pass
    for i, c in enumerate(cells):
        x = mw + 40 + (i % cols) * (tw + 16)
        y = 60 + (i // cols) * (th + 56)
        box = None
        if c.get("still"):
            try:
                box = Image.open(c["still"]).convert("RGB")
                box = box.resize((tw, th))
            except OSError:
                box = None
        if box is None:
            dr.rectangle([x, y, x + tw, y + th], fill=(225, 225, 225), outline=INK)
        else:
            img.paste(box, (x, y))
        if c.get("bad_cut"):
            dr.rectangle([x - 6, y, x - 2, y + th], fill=BAD)
        dr.text((x, y + th + 6), f"{c['shot']} · {c.get('label', '')}", fill=BAD if c.get("bad_cut") else INK, font=f16)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, quality=88)
    return out
