"""Deterministic curves of the still-camera plate effects (specs/045 US3, T044). Plain Python (no bpy), so the tests
check them without Blender and two builds with the same seed give the same frames.

flicker(seed, n, fps)   light energy factor per frame: mostly 1, short dips (a tired bulb), depth 0.35
dust(seed, count, n, fps, box)  positions per frame of motes drifting slowly in a light beam (box = x0,x1,y0,y1,z0,z1),
                        each on its own slow loop with a little turbulence; they never leave the box
weather(seed, count, n, fps, box, kind)  snow (slow, swaying) or rain (fast, straight) falling behind a window,
                        wrapping from the bottom of the box back to its top"""
import math
import random


def flicker(seed: int, n: int, fps: float, depth: float = 0.35, per_s: float = 0.6) -> list:
    rnd = random.Random(seed)
    out = [1.0] * n
    f = 0
    while f < n:
        f += max(1, int(rnd.expovariate(per_s) * fps))
        if f >= n:
            break
        ln = rnd.randint(2, 6)                       # a dip of 2–6 frames, sometimes stuttering
        for j in range(ln):
            if f + j < n:
                out[f + j] = round(1 - depth * (rnd.uniform(0.5, 1.0) if j % 2 == 0 else rnd.uniform(0.0, 0.4)), 4)
        f += ln
    return out


def dust(seed: int, count: int, n: int, fps: float, box) -> list:
    """[[ (x, y, z) per mote ] per frame]."""
    rnd = random.Random(seed)
    x0, x1, y0, y1, z0, z1 = box
    motes = []
    for _ in range(count):
        motes.append(([rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(z0, z1)],
                      [rnd.uniform(0.03, 0.09) for _ in range(3)],          # cycles per second
                      [rnd.uniform(0, 2 * math.pi) for _ in range(3)],
                      [(x1 - x0) * 0.08, (y1 - y0) * 0.08, (z1 - z0) * 0.12]))
    frames = []
    for f in range(n):
        t = f / fps
        row = []
        for p, hz, ph, amp in motes:
            q = []
            for a, (lo, hi) in enumerate(((x0, x1), (y0, y1), (z0, z1))):
                v = p[a] + amp[a] * math.sin(2 * math.pi * hz[a] * t + ph[a]) + amp[a] * 0.25 * math.sin(
                    2 * math.pi * hz[a] * 5.3 * t + ph[a] * 2)
                q.append(round(min(hi, max(lo, v)), 5))
            row.append(tuple(q))
        frames.append(row)
    return frames


def weather(seed: int, count: int, n: int, fps: float, box, kind: str = "snow") -> list:
    rnd = random.Random(seed)
    x0, x1, y0, y1, z0, z1 = box
    h = z1 - z0
    speed = (0.5, 0.9) if kind == "snow" else (6.0, 8.0)
    flakes = [(rnd.uniform(x0, x1), rnd.uniform(y0, y1), rnd.uniform(0, h), rnd.uniform(*speed),
               rnd.uniform(0, 2 * math.pi)) for _ in range(count)]
    frames = []
    for f in range(n):
        t = f / fps
        row = []
        for x, y, z, v, ph in flakes:
            zz = z0 + (z - v * t) % h
            sway = 0.08 * math.sin(1.3 * t + ph) if kind == "snow" else 0.0
            row.append((round(min(x1, max(x0, x + sway)), 5), y, round(zz, 5)))
        frames.append(row)
    return frames
