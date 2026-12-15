"""specs/065 US2: `remotion camcheck <film>`: check the 3D camera of a film from its probes (out/camera.json, made by
the <Id>CamData composition) and from frames (empty background at the edges). Contracts: cli.md, camera-json.md.

Rules (per shot; exceptions per shot through `qc except`, by the user only):
  cam_inside_wall  the camera outside its set's box (beyond a wall, under the floor, over the ceiling)
  cam_reverse      a position channel turns back between two keys of the path (more than 5 mm)
  cam_jump         a step between two frames more than 3x the shot's median step
  cam_orbit        the camera goes more than 30 degrees round a visible card
  cam_room_turn    a converted room turned more than 10 degrees
  card_flip        a card switches between front and back more than once
  cam_edge_empty   more than 1 % of the 24 px border band is background (the set does not reach the edge); measured on
                   frames of <Id>CamEdge, the film drawn on a key colour with no grade, grain or vignette
"""
import json
import math
import re
import subprocess
from pathlib import Path

RAD = math.pi / 180
NEAR = 0.25
W, H = 1920, 1080
ORBIT_MAX = 30.0
TURN_MAX = 10.0
WALL_M = 0.1          # meters inside the box the camera must stay
REVERSE_TOL = 0.005   # meters of motion back before it counts as a reversal
KEY_SLACK = 2         # frames: a turn this close to a path key is the key's
JUMP_K = 3.0
JUMP_MIN = 0.01       # meters: steps below this never count as a jump
JUMP_MIN_DEG = 0.3
BAND = 24             # px at 1080p
EDGE_TOL = 0.01       # colour distance, share of the largest (1 %)
EDGE_MAX = 0.01       # share of the band
FIX = {
    "cam_inside_wall": "move the key into the set (or widen the set)",
    "cam_reverse": "add a key where it turns, or make the channel keep one direction",
    "cam_jump": "smooth the path round this frame (keys too close, or a cut inside the shot)",
    "cam_orbit": "shorten the orbit or split the shot",
    "cam_room_turn": "turn less (a converted room shows its painted edges past 10 degrees)",
    "card_flip": "keep the camera on one side of the person, or split the shot",
    "cam_edge_empty": "the set does not fill the frame: keep the camera nearer home, widen the set or zoom in a little",
}


# ---------- the pinhole of kit/cam/cam3d.ts ----------
def basis(c: dict):
    cy, sy = math.cos(c["yaw"] * RAD), math.sin(c["yaw"] * RAD)
    cp, sp = math.cos(c["pitch"] * RAD), math.sin(c["pitch"] * RAD)
    return (cy, 0.0, -sy), (-sy * sp, cp, -cy * sp), (sy * cp, sp, cy * cp)


def project(c: dict, p):
    r, u, f = basis(c)
    d = [p[i] - c["pos"][i] for i in range(3)]
    q = [sum(d[i] * v[i] for i in range(3)) for v in (r, u, f)]
    if q[2] < NEAR:
        return None
    F = 960 / math.tan(c["fov"] * RAD / 2)
    return 960 + F * q[0] / q[2], 540 - F * q[1] / q[2], q[2]


def card_visible(c: dict, card: dict) -> bool:
    at, h = card["at"], card.get("h", 1.6)
    pts = [project(c, at), project(c, [at[0], at[1] + h, at[2]])]
    pts = [p for p in pts if p]
    if not pts:
        return False
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return max(xs) >= 0 and min(xs) <= W and max(ys) >= 0 and min(ys) <= H


# ---------- probe rules ----------
def _issue(rule: str, shot: str, frame: int, detail: str) -> dict:
    return {"rule": rule, "shot": shot, "frame": frame, "detail": detail, "fix": FIX[rule]}


def _key_frames(meta: dict) -> set:
    path = (meta or {}).get("path") or {}
    first, ln, t0 = meta.get("first", 0), meta.get("len", 0), path.get("t0", 0)
    return {first + round(k["t"] - t0) for k in path.get("keys") or [] if t0 <= k["t"] <= t0 + ln}


def _inside(fr: dict):
    """None when the camera is inside its set, else what is wrong."""
    s = fr.get("set") or {}
    box = s.get("box")
    if not box:
        return None
    lo = [min(box[0][i], box[1][i]) for i in range(3)]
    hi = [max(box[0][i], box[1][i]) for i in range(3)]
    x, y, z = fr["cam"]["pos"]
    if y < 0.05:
        return f"under the floor (y {y:.2f} m)"
    if y > hi[1] - (WALL_M if s.get("kind") == "room" else 0):
        return f"over the {'ceiling' if s.get('kind') == 'room' else 'set'} (y {y:.2f} m)"
    if x < lo[0] + WALL_M or x > hi[0] - WALL_M:
        return f"beyond a side wall (x {x:.2f} m, set {lo[0]:.2f}..{hi[0]:.2f})"
    if z > hi[2] - WALL_M:
        return f"beyond the back wall (z {z:.2f} m, wall at {hi[2]:.2f})"
    if s.get("kind") != "room" and z < lo[2] + WALL_M:      # a room is open toward the camera (the fourth wall)
        return f"outside the set (z {z:.2f} m)"
    for a, b in s.get("walls") or []:
        dx, dz = b[0] - a[0], b[2] - a[2]
        L = dx * dx + dz * dz
        u = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / L)) if L else 0.0
        if math.hypot(x - (a[0] + dx * u), z - (a[2] + dz * u)) < WALL_M:
            return f"in a wall (x {x:.2f}, z {z:.2f} m)"
    return None


def _reversals(vals: list, frames: list) -> list:
    """Frames where a channel turns back by more than REVERSE_TOL (hysteresis, so rounding noise never counts)."""
    out, d, ext, ext_f = [], 0, vals[0], frames[0]
    for v, f in zip(vals[1:], frames[1:]):
        if d == 0:
            if abs(v - ext) > REVERSE_TOL:
                d = 1 if v > ext else -1
                ext, ext_f = v, f
            continue
        if (v - ext) * d > 0:
            ext, ext_f = v, f
        elif abs(v - ext) > REVERSE_TOL:
            out.append(ext_f)
            d, ext, ext_f = -d, v, f
    return out


def _median(xs: list) -> float:
    s = sorted(xs)
    n = len(s)
    return 0.0 if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


def check_probes(data: dict) -> list:
    shots = data.get("shots") or {}
    by: dict = {}
    for fr in data.get("frames") or []:
        by.setdefault(fr["shot"], []).append(fr)
    issues = []
    for sid, frs in by.items():
        frs.sort(key=lambda r: r["f"])
        meta = shots.get(sid) or {}
        f_ids = [r["f"] for r in frs]
        # inside the set
        bad = [(r["f"], w) for r in frs for w in [_inside(r)] if w]
        if bad:
            issues.append(_issue("cam_inside_wall", sid, bad[0][0], f"camera {bad[0][1]} on {len(bad)} frame(s)"))
        # reversals between keys
        keys = _key_frames(meta)
        for ch, name in enumerate("xyz"):
            for f in _reversals([r["cam"]["pos"][ch] for r in frs], f_ids):
                if not any(abs(f - k) <= KEY_SLACK for k in keys):
                    issues.append(_issue("cam_reverse", sid, f, f"the camera's {name} turns back between two keys"))
                    break
        # jumps
        steps = [math.dist(a["cam"]["pos"], b["cam"]["pos"]) for a, b in zip(frs, frs[1:]) if b["f"] == a["f"] + 1]
        turns = [max(abs(b["cam"]["yaw"] - a["cam"]["yaw"]), abs(b["cam"]["pitch"] - a["cam"]["pitch"]))
                 for a, b in zip(frs, frs[1:]) if b["f"] == a["f"] + 1]
        ms, mt = _median(steps), _median(turns)
        for i, (s, tq) in enumerate(zip(steps, turns)):
            if s > max(JUMP_K * ms, JUMP_MIN):
                issues.append(_issue("cam_jump", sid, frs[i + 1]["f"], f"moves {s * 100:.1f} cm in one frame (median {ms * 100:.1f} cm)"))
                break
            if tq > max(JUMP_K * mt, JUMP_MIN_DEG):
                issues.append(_issue("cam_jump", sid, frs[i + 1]["f"], f"turns {tq:.1f}° in one frame (median {mt:.2f}°)"))
                break
        # orbit round each visible card: the camera's own turn round it (each step holds the card where it is, so a
        # person walking past a still camera is not an orbit, a camera circling a still person is)
        cum: dict = {}
        for a, b in zip(frs, frs[1:]):
            if b["f"] != a["f"] + 1:
                continue
            for cd in b.get("cards") or []:
                if not card_visible(b["cam"], cd):
                    continue
                at = cd["at"]
                d = (math.atan2(b["cam"]["pos"][0] - at[0], b["cam"]["pos"][2] - at[2])
                     - math.atan2(a["cam"]["pos"][0] - at[0], a["cam"]["pos"][2] - at[2])) / RAD
                d = (d + 180) % 360 - 180
                acc = cum.setdefault(cd["i"], {"v": 0.0, "lo": (0.0, b["f"]), "hi": (0.0, b["f"])})
                acc["v"] += d
                if acc["v"] < acc["lo"][0]:
                    acc["lo"] = (acc["v"], b["f"])
                if acc["v"] > acc["hi"][0]:
                    acc["hi"] = (acc["v"], b["f"])
        for i, acc in cum.items():
            span = acc["hi"][0] - acc["lo"][0]
            if span > ORBIT_MAX:
                issues.append(_issue("cam_orbit", sid, max(acc["lo"][1], acc["hi"][1]), f"{span:.0f}° round card {i}"))
        # converted rooms
        tb = [(r["f"], abs((r.get("room") or {}).get("turn") or 0)) for r in frs]
        over = [x for x in tb if x[1] > TURN_MAX]
        if over:
            f, a = max(over, key=lambda x: x[1])
            issues.append(_issue("cam_room_turn", sid, f, f"the room turns {a:.1f}°"))
        # front/back switches per card
        flips: dict = {}
        last: dict = {}
        for r in frs:
            for cd in r.get("cards") or []:
                b = 1 if cd.get("back") else 0
                if cd["i"] in last and last[cd["i"]] != b:
                    flips.setdefault(cd["i"], []).append(r["f"])
                last[cd["i"]] = b
        for i, fl in flips.items():
            if len(fl) > 1:
                issues.append(_issue("card_flip", sid, fl[1], f"card {i} switches front/back {len(fl)} times"))
    return issues


# ---------- the edge rule on frames ----------
def hex_rgb(s: str):
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def band_share(rgb: bytes, w: int, h: int, bg) -> float:
    """Share of the border band (24 px at 1080p) whose colour is within 1 % of bg (an RGB distance)."""
    b = max(1, round(BAND * h / H))
    tol2 = (EDGE_TOL * math.sqrt(3) * 255) ** 2
    hit = n = 0

    def px(x, y):
        i = (y * w + x) * 3
        return rgb[i], rgb[i + 1], rgb[i + 2]

    for y in range(h):
        xs = range(w) if (y < b or y >= h - b) else list(range(b)) + list(range(w - b, w))
        for x in xs:
            r, g, bl = px(x, y)
            n += 1
            if (r - bg[0]) ** 2 + (g - bg[1]) ** 2 + (bl - bg[2]) ** 2 <= tol2:
                hit += 1
    return hit / n if n else 0.0


def read_rgb(path: Path, w: int = 960, h: int = 540, at: float = None) -> bytes:
    """A picture (or a video frame at `at` seconds) as raw RGB at w x h."""
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", f"{at:.4f}"] if at is not None else []) + ["-i", str(path), "-frames:v", "1",
           "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return subprocess.run(cmd, capture_output=True, check=True).stdout


def check_edges(frames: list, bg, shot_of) -> tuple:
    """frames: [(frame, rgb bytes 960x540)]. Returns (issues, {shot: worst share in %})."""
    issues, worst = [], {}
    flagged = set()
    for f, rgb in frames:
        sh = shot_of(f)
        share = band_share(rgb, 960, 540, bg)
        worst[sh] = round(max(worst.get(sh, 0.0), share * 100), 2)
        if share > EDGE_MAX and sh not in flagged:
            flagged.add(sh)
            issues.append(_issue("cam_edge_empty", sh, f, f"{share * 100:.1f} % of the frame's edge is background"))
    return issues, worst


EDGE_KEY = (255, 0, 255)   # kit/cam/data.tsx EDGE_KEY


def has_cam(film_dir: Path) -> bool:
    src = (film_dir / "episode" / "index.tsx").read_text(encoding="utf-8") if (film_dir / "episode" / "index.tsx").is_file() else ""
    return bool(re.search(r"^\s*withCam\(", src, re.M))


def edge_frames(data: dict, wanted=None) -> list:
    """The frames the edge rule looks at: first, middle and last of each probed shot."""
    out = []
    for sid, m in (data.get("shots") or {}).items():
        if not m.get("probe") or (wanted and sid not in wanted):
            continue
        a, n = m["first"], m.get("n") or m["len"]
        out += sorted({a, a + n // 2, a + n - 1})
    return out
