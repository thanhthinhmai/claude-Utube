"""specs/042 US5: palette and lighting key per shot, colour script per video, set palette and colour by part.

Per shot (from its strip frames, 80×45 each): 5 colours by k-means in OKLab (perceptual), each [L, a, b, share];
key = OKLab lightness p5/p50/p95, contrast (p95 − p5), warm (mean b + 0.5·mean a: > 0 warm, < 0 cool), chroma (mean).
Per video: profile/<v>/color-script.jpg, one swatch per shot (width by length; top to bottom the shot's colours by
share). Set: profile/color.json {palette, by_part, evidence}; parts are the beats of profile/beats.json when they
exist, else five equal fifths of each video. Only numbers and small swatches: no frame of the channel leaves
`references/`."""
from pathlib import Path

import numpy as np
from PIL import Image

from . import refset
from .shots import _videos_with_shots, shots_file
from .strips import GAP, H, W

K = 5
SMALL = (80, 45)
SCRIPT_W, SCRIPT_H = 1600, 120


# ---------- colour space ----------
def srgb_to_oklab(rgb: np.ndarray) -> np.ndarray:
    """rgb: (..., 3) floats 0–1 → OKLab (..., 3)."""
    c = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(c @ m1.T)
    return lms @ m2.T


def oklab_to_srgb(lab: np.ndarray) -> np.ndarray:
    m2i = np.array([[1.0, 0.3963377774, 0.2158037573],
                    [1.0, -0.1055613458, -0.0638541728],
                    [1.0, -0.0894841775, -1.2914855480]])
    m1i = np.array([[4.0767416621, -3.3077115913, 0.2309699292],
                    [-1.2684380046, 2.6097574011, -0.3413193965],
                    [-0.0041960863, -0.7034186147, 1.7076147010]])
    lin = np.clip((lab @ m2i.T) ** 3 @ m1i.T, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def kmeans(x: np.ndarray, k: int = K, iters: int = 12, seed: int = 42, w: np.ndarray = None) -> tuple:
    """Plain k-means (k-means++ start, fixed seed). Returns (centres, shares) sorted by share."""
    rng = np.random.default_rng(seed)
    w = np.ones(len(x)) if w is None else w
    k = min(k, len(np.unique(x.round(3), axis=0)))
    c = [x[rng.choice(len(x), p=w / w.sum())]]
    for _ in range(1, k):
        d = np.min(((x[:, None] - np.array(c)[None]) ** 2).sum(-1), 1) * w
        if d.sum() <= 0:
            break
        c.append(x[rng.choice(len(x), p=d / d.sum())])
    c = np.array(c)
    for _ in range(iters):
        lab = np.argmin(((x[:, None] - c[None]) ** 2).sum(-1), 1)
        for j in range(len(c)):
            if (lab == j).any():
                c[j] = np.average(x[lab == j], axis=0, weights=w[lab == j])
    lab = np.argmin(((x[:, None] - c[None]) ** 2).sum(-1), 1)
    share = np.array([w[lab == j].sum() for j in range(len(c))]) / w.sum()
    o = np.argsort(-share)
    return c[o], share[o]


# ---------- per shot ----------
def frames_of(path: Path) -> list:
    im = Image.open(path).convert("RGB")
    k = (im.width + GAP) // (W + GAP)
    return [im.crop((i * (W + GAP), 0, i * (W + GAP) + W, H)) for i in range(k)]


def shot_colour(frames: list) -> dict:
    px = np.concatenate([np.asarray(f.resize(SMALL), np.float32).reshape(-1, 3) / 255.0 for f in frames])
    lab = srgb_to_oklab(px)
    c, s = kmeans(lab)
    L = lab[:, 0]
    p5, p50, p95 = (float(np.percentile(L, q)) for q in (5, 50, 95))
    return {"palette": [[round(float(a), 3) for a in cc] + [round(float(ss), 3)] for cc, ss in zip(c, s)],
            "key": {"p5": round(p5, 3), "p50": round(p50, 3), "p95": round(p95, 3), "contrast": round(p95 - p5, 3),
                    "warm": round(float(lab[:, 2].mean() + 0.5 * lab[:, 1].mean()), 3),
                    "chroma": round(float(np.hypot(lab[:, 1], lab[:, 2]).mean()), 3)}}


def colour_script(rows: list, out: Path) -> None:
    rows = [r for r in rows if r.get("palette")]
    if not rows:
        return
    total = sum(r["t1"] - r["t0"] for r in rows) or 1
    im = np.zeros((SCRIPT_H, SCRIPT_W, 3), np.uint8)
    x = 0.0
    for r in rows:
        x1 = x + SCRIPT_W * (r["t1"] - r["t0"]) / total
        y = 0.0
        for L, a, b, s in r["palette"]:
            y1 = y + SCRIPT_H * s
            rgb = (oklab_to_srgb(np.array([L, a, b])) * 255).astype(np.uint8)
            im[int(y):max(int(y) + 1, int(y1)), int(x):max(int(x) + 1, int(x1))] = rgb
            y = y1
        x = x1
    Image.fromarray(im).save(out, quality=90)


def palette_video(name: str, v: dict, log=print) -> int:
    f = shots_file(name, v["id"])
    d = refset.read_json(f)
    prof = refset.profile_dir(name, v["id"])
    n = 0
    for r in d["shots"]:
        if r.get("strip") and (prof / r["strip"]).exists() and not r.get("palette"):
            r.update(shot_colour(frames_of(prof / r["strip"])))
            n += 1
    refset.write_json(f, d)
    colour_script(d["shots"], prof / "color-script.jpg")
    log(f"✓ {v['id']}: palette on {sum(1 for r in d['shots'] if r.get('palette'))} shot(s), color-script.jpg")
    return n


# ---------- set ----------
def _parts(name: str, vid: str, dur: float) -> list:
    """[(part, t0, t1)] from profile/beats.json (learn beats) or five fifths."""
    try:
        items = refset.read_json(refset.set_dir(name) / "profile" / "beats.json")
        got = [(b[0], float(b[1]), float(b[2])) for x in items if x.get("video") == vid for b in x.get("beats", [])]
        if got:
            return got
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return [(f"fifth{k + 1}", dur * k / 5, dur * (k + 1) / 5) for k in range(5)]


def set_colour(name: str) -> dict:
    pts, wts, parts, ev = [], [], {}, []
    for v in _videos_with_shots(name):
        rows = [r for r in refset.read_json(shots_file(name, v["id"]))["shots"] if r.get("palette")]
        if not rows:
            continue
        dur = max(r["t1"] for r in rows)
        pp = _parts(name, v["id"], dur)
        for r in rows:
            ln = r["t1"] - r["t0"]
            for L, a, b, s in r["palette"]:
                pts.append([L, a, b])
                wts.append(s * ln)
            mid = (r["t0"] + r["t1"]) / 2
            part = next((p for p, a, b in pp if a <= mid < b), pp[-1][0])
            parts.setdefault(part, []).append((ln, r["key"]))
        ev.append(f"{v['id']}/color-script.jpg")
    if not pts:
        return {}
    c, s = kmeans(np.array(pts), k=8, w=np.array(wts))
    by_part = []
    for part, xs in parts.items():
        w = np.array([x[0] for x in xs])
        avg = {k: round(float(np.average([x[1][k] for x in xs], weights=w)), 3) for k in ("p50", "contrast", "warm", "chroma")}
        by_part.append({"part": part, "shots": len(xs), **avg})
    order = ["hook", "promise", "escalation", "turn", "payoff", "ending"] + [f"fifth{k}" for k in range(1, 6)]
    by_part.sort(key=lambda x: order.index(x["part"]) if x["part"] in order else 99)
    return {"version": 1, "space": "oklab",
            "palette": [[round(float(a), 3) for a in cc] + [round(float(ss), 3)] + ["#%02x%02x%02x" % tuple(
                (oklab_to_srgb(np.array(cc)) * 255).astype(int))] for cc, ss in zip(c, s)],
            "by_part": by_part, "evidence": ev}


def palette_set(name: str, only=None, log=print) -> dict:
    for v in _videos_with_shots(name):
        if not only or v["id"] in only:
            palette_video(name, v, log)
    col = set_colour(name)
    if col:
        refset.write_json(refset.set_dir(name) / "profile" / "color.json", col)
        log(f"✓ set palette: {', '.join(p[-1] for p in col['palette'])}")
    return col
