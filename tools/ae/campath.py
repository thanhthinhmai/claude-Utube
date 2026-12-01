"""The camera moves learned from the Remotion films (specs/045 US2, contracts/camera-block.md), in Python.

The same arithmetic lives in ES3 in tools/ae/kit/lib.jsx (CU.camNew, CU.camPathFrames); tests/ae/test_camlayers.py
runs both and checks they give the same numbers for every frame. Python uses it to check a block and to see whether a
move leaves the drawn background before anything is built; After Effects uses it to bake the keys.

New fields of a camera block (an old block has none of them and keeps the specs/039 path, unchanged):
- move "run-in": the push already moves on the first frame (u = 1 − (1 − s)^p, speed at frame 0 = p × the mean,
  p = runin_p, default 1.6) and settles at the end.
- move "follow": path [{t, cx, cy, scale}] (≥ 3 points, Catmull-Rom), lag seconds (0–0.5), path_len = the shot length
  the path was written for (the times stretch with the shot).
- float {amp: % of the width, seed}: hand-held drift, a sum of three sines, deterministic from the seed.
- hits [{cue, kind: shake|flash, amp, decay, t}]: t (seconds in the shot) is filled at bundle time from the sound
  plan; a shake decays as amp·e^(−t/decay)·sin(2π·18·t), a flash is a white layer 60 % → 0 over 4 frames.
The Blender camera always stands still: the 2D move happens in After Effects on a plate drawn with overscan."""
import hashlib
import math

NEW_MOVES = ("run-in", "follow")
RUNIN_P = (0.8, 3.0)
RUNIN_DEFAULT = 1.6
LAG_MAX = 0.5
FLOAT_MAX = 1.0
FLOAT_DEFAULT = 0.25
SHAKE_HZ = 18.0
FLASH_FRAMES = 4
FLASH_OPACITY = 60.0
# three sines per axis: (relative weight, cycles per second); y is a little smaller than x
FLOAT_X = ((0.55, 0.13), (0.30, 0.31), (0.15, 0.71))
FLOAT_Y = ((0.55, 0.17), (0.30, 0.37), (0.15, 0.83))
FLOAT_Y_SCALE = 0.6


def is_new(c: dict) -> bool:
    """A block that uses any of the new fields (otherwise CU.planCam keeps the specs/039 path)."""
    return bool(c and (c.get("float") or c.get("hits") or c.get("path") or c.get("move") in NEW_MOVES))


def seed_of(film: str, shot: str) -> int:
    return int(hashlib.sha256(f"{film}:{shot}".encode()).hexdigest()[:6], 16)


def phases(seed: int) -> list:
    """Six phases in [0, 2π) from the seed (a small LCG that ES3 repeats exactly with integers below 2^31)."""
    out, x = [], int(seed) % 2147483647 or 1
    for _ in range(6):
        x = (x * 48271) % 2147483647
        out.append(x / 2147483647 * 2 * math.pi)
    return out


def ease(c: dict, s: float) -> float:
    s = min(1.0, max(0.0, s))
    if c.get("move") == "run-in":
        return 1 - (1 - s) ** float(c.get("runin_p") or RUNIN_DEFAULT)
    if c.get("move") == "static":
        return 0.0
    if c.get("ease_ae"):
        return s * s * (3 - 2 * s)
    return s


def _cr(p0, p1, p2, p3, u):
    return 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u * u * u)


def follow_at(c: dict, t: float, dur: float) -> tuple:
    """(cx %, cy %, scale) of a follow path at time t (lag and the stretch to the shot length applied)."""
    pts = c["path"]
    k = dur / float(c["path_len"]) if c.get("path_len") else 1.0
    t = max(0.0, t - float(c.get("lag") or 0)) / k
    if t <= pts[0]["t"]:
        return pts[0]["cx"], pts[0]["cy"], pts[0]["scale"]
    if t >= pts[-1]["t"]:
        return pts[-1]["cx"], pts[-1]["cy"], pts[-1]["scale"]
    i = 1
    while pts[i]["t"] < t:
        i += 1
    a, b = pts[i - 1], pts[i]
    p0, p3 = pts[max(0, i - 2)], pts[min(len(pts) - 1, i + 1)]
    u = (t - a["t"]) / (b["t"] - a["t"])
    return tuple(_cr(p0[q], a[q], b[q], p3[q], u) for q in ("cx", "cy", "scale"))


def offsets(c: dict, t: float, W: float, ph: list) -> tuple:
    """Screen offset (px) of the float and the shakes at time t."""
    ox = oy = 0.0
    f = c.get("float")
    if f:
        A = float(f.get("amp", FLOAT_DEFAULT)) / 100 * W
        ox += A * sum(w * math.sin(2 * math.pi * hz * t + ph[j]) for j, (w, hz) in enumerate(FLOAT_X))
        oy += A * FLOAT_Y_SCALE * sum(w * math.sin(2 * math.pi * hz * t + ph[3 + j]) for j, (w, hz) in enumerate(FLOAT_Y))
    for h in c.get("hits") or []:
        if h.get("kind") != "shake" or h.get("t") is None or t < h["t"]:
            continue
        dt = t - h["t"]
        k = float(h.get("amp", 0.6)) / 100 * W * math.exp(-dt / float(h.get("decay", 0.25))) * math.sin(2 * math.pi * SHAKE_HZ * dt)
        ox += k
        oy += k * FLOAT_Y_SCALE
    return ox, oy


def frames(c: dict, W: float, H: float, dur: float, fps: float) -> list:
    """[[t, fx, fy, z]] one per frame: fx, fy the scene point at the frame centre (comp px), z the zoom."""
    st = c["start"]
    z0 = float(st["scale"])
    z1 = z0 * (1 + float(c.get("zoom_pct") or 0) * float(c.get("fit_k") or 1) / 100)
    f0 = (st["cx"] / 100 * W, st["cy"] / 100 * H)
    d = c.get("drift_px") or [0, 0]
    f1 = (f0[0] + d[0] / z1, f0[1] + d[1] / z1)
    ph = phases(c.get("seed") or 1)
    n = max(2, int(math.floor(dur * fps + 0.5)) + 1)
    out = []
    for i in range(n):
        t = min(dur, i / fps)
        if c.get("path"):
            cx, cy, z = follow_at(c, t, dur)
            fx, fy = cx / 100 * W, cy / 100 * H
        else:
            u = ease(c, t / dur if dur else 1)
            fx, fy, z = f0[0] + (f1[0] - f0[0]) * u, f0[1] + (f1[1] - f0[1]) * u, z0 + (z1 - z0) * u
        ox, oy = offsets(c, t, W, ph)
        out.append([math.floor(t * 1e6 + 0.5) / 1e6, fx + ox / z, fy + oy / z, z])
    return out


def flash(c: dict, fps: float) -> list:
    """[[t, opacity %]] keys of the white flash layer (empty without flash hits)."""
    out = []
    for h in c.get("hits") or []:
        if h.get("kind") == "flash" and h.get("t") is not None:
            out += [[max(0.0, h["t"] - 1 / fps), 0.0], [h["t"], FLASH_OPACITY], [h["t"] + FLASH_FRAMES / fps, 0.0]]
    return out


def exposed(fr: list, W: float, H: float, bounds=None) -> list:
    """Frame indexes where the view leaves the drawn area (bounds [x0, y0, x1, y1], default the comp) — CU.camInside."""
    b = bounds or (0, 0, W, H)
    bad = []
    for i, (t, fx, fy, z) in enumerate(fr):
        hw, hh = W / 2 / z, H / 2 / z
        if fx - hw < b[0] - 1 or fx + hw > b[2] + 1 or fy - hh < b[1] - 1 or fy + hh > b[3] + 1:
            bad.append(i)
    return bad


def margin_scale(c: dict) -> float:
    """The smallest zoom that keeps the float and the shakes inside a comp-sized background, plus 2 % (R8 overscan)."""
    amp = float((c.get("float") or {}).get("amp", 0) or 0) if c.get("float") else 0.0
    hit = max([float(h.get("amp", 0.6)) for h in c.get("hits") or [] if h.get("kind") == "shake"] or [0.0])
    return round((1 + 2 * (amp + hit * 1.0) / 100) * 1.02, 4)


def overscan(c: dict, fr: list, W: float, H: float) -> float:
    """How much wider than the frame a still plate must be drawn so this move never shows its edge (R8): the larger of
    what the path needs (its widest view against the comp) and the float + shake margin, plus 2 %."""
    need = 1.0
    for t, fx, fy, z in fr:
        hw, hh = W / 2 / z, H / 2 / z
        need = max(need, (W / 2 + max(0.0, abs(fx - W / 2) + hw - W / 2)) / (W / 2),
                   (H / 2 + max(0.0, abs(fy - H / 2) + hh - H / 2)) / (H / 2))
    return round(max(need * 1.02, margin_scale(c)), 4)


def check(c: dict, dur: float = None) -> list:
    """Problems of the new fields (contracts/camera-block.md); [] when fine or when the block has none."""
    why = []
    mv = c.get("move")
    if mv == "run-in":
        p = c.get("runin_p", RUNIN_DEFAULT)
        if not (isinstance(p, (int, float)) and RUNIN_P[0] <= p <= RUNIN_P[1]):
            why.append(f"runin_p must be from {RUNIN_P[0]} to {RUNIN_P[1]} (the speed on frame 0 is at least 80 % of the mean)")
    if mv == "follow" or c.get("path") is not None:
        pts = c.get("path")
        if not (isinstance(pts, list) and len(pts) >= 3 and all(isinstance(x, dict) and all(
                isinstance(x.get(k), (int, float)) for k in ("t", "cx", "cy", "scale")) for x in pts)):
            why.append("follow needs a path of at least 3 points {t, cx, cy, scale}")
        else:
            ts = [x["t"] for x in pts]
            if any(b <= a for a, b in zip(ts, ts[1:])) or ts[0] < 0:
                why.append("the path's times must rise from 0")
            ln = c.get("path_len") or dur
            if ln and ts[-1] > float(ln) + 1e-6:
                why.append(f"the path ends at {ts[-1]} s, after the shot ({ln} s)")
            if any(not 0.5 <= x["scale"] <= 4 for x in pts):
                why.append("path scales must be from 0.5 to 4")
        lag = c.get("lag", 0)
        if not (isinstance(lag, (int, float)) and 0 <= lag <= LAG_MAX):
            why.append(f"lag must be from 0 to {LAG_MAX} s")
    f = c.get("float")
    if f not in (None, False):
        if not (isinstance(f, dict) and isinstance(f.get("amp"), (int, float)) and 0 <= f["amp"] <= FLOAT_MAX):
            why.append(f"float must be {{amp: 0–{FLOAT_MAX}}} (% of the width) or false")
    hits = c.get("hits")
    if hits is not None:
        if not isinstance(hits, list):
            why.append("hits must be a list")
        else:
            for h in hits:
                if not (isinstance(h, dict) and isinstance(h.get("cue"), str) and h.get("kind") in ("shake", "flash")):
                    why.append("each hit needs {cue, kind: shake|flash}")
                elif not (0 < float(h.get("amp", 0.6)) <= 2 and 0.05 <= float(h.get("decay", 0.25)) <= 2):
                    why.append(f"hit {h['cue']}: amp 0–2 (% of the width) and decay 0.05–2 s")
    src = c.get("source")
    if src is not None and src not in ("evidence", "user-rule", "owner"):
        why.append("source must be evidence, user-rule or owner")
    if src == "evidence" and not c.get("evidence"):
        why.append("source evidence needs the evidence frames")
    return why
