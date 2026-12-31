"""The checks of the stage scenes (specs/086, contracts/stage.md, FR-005), on the solved frames (scene.json): no picture is
needed. A person is seen as capsules (head, body, legs, arms) on the card they are drawn on; a thing as points on its body.
Across the cuts: stageledger.py. A fault: {"rule", "severity", "ref", "t", "frames", "what", "fix", "excepted"}."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from filmcheck import blocking as bk  # noqa: E402

W, H = 1920, 1080
U = 1.7 / 290
PALM = .05        # metres: the middle of a hand that lies on a table is this far above it, else the table hides its fingers
HEAD, BODY, LEG, ARM, HAND = 50, 38, 12, 13, 12              # radii of what is drawn, in the card's units
FINGER = 12                                                  # specs/092 SC-003: the most the end of a finger goes in a frame
BONE, STRETCH = 48, 62                                       # kit/stage/arms.ts
FIX = {
    "hand_off": "send a hand to it ({who}: carry('{x}'), or L/R: {{ to: {{ prop: '{x}', grip }} }}), or w.inHand; or say by: the one who holds it",
    "reach": "bring {who} nearer to {x}, or let them lean toward it",
    "elbows": "hold it a little lower or closer, or turn the elbow of {who} out (bend: -1 or 1 on the hand)",
    "floating": "put it on a surface (w.put), in somebody's hand (by), or say fly: true while it falls",
    "sink": "raise it: use w.put('{x}', …) or a point on top of the surface",
    "card_cut": "let them stand apart, or draw them as one group: touch: [{{ who, from, to, order }}]",
    "order": "move one of them before or behind the other for the whole scene, or put the thing into the order of the touch group",
    "pop": "lead into the pose over at least 5 frames (spring, hands, faces)",
    "fingers": "give the hand time to turn: let ang and kind change over at least 5 frames (hands, spring), never from one frame to the next",
    "slide": "move people with walk(); its steps follow the way gone",
    "face_cut": "move the camera so that the face is wholly in the picture, or wholly out",
    "face_hidden": "move the camera or the one in front: a face may be covered for half a second at most, never at the end",
    "edge_on": "a card is flat: look down less steeply (under 50°), or show the scene without people from above",
    "speaker": "say who speaks: voice: 'name' or [[from, to, 'name']] in the scene",
}
JOINTS = ("head", "handL", "handR", "elbowL", "elbowR", "hip")


# ---------------------------------------------------------------- geometry
def _seg(p, a, b) -> float:
    vx, vy, wx, wy = b[0] - a[0], b[1] - a[1], p[0] - a[0], p[1] - a[1]
    n = vx * vx + vy * vy
    k = max(0.0, min(1.0, (wx * vx + wy * vy) / n)) if n else 0
    return math.hypot(wx - k * vx, wy - k * vy)


class Fig:
    """One person in one frame: their card as a plane that faces the lens, and what is drawn on it."""

    def __init__(self, name, f, cam, cards):
        self.name, self.f, self.sc = name, f, f["sc"]
        self.pos, self.cam = f["pos"], cam
        ax, ay = cam[0] - self.pos[0], cam[1] - self.pos[1]
        self.D = math.hypot(ax, ay) or 1e-6
        self.n = (ax / self.D, ay / self.D)
        j, s = f["joints"], self.sc
        near = {c["name"]: c["push"] for c in cards}
        q = {x.split(":")[0]: x.split(":")[1] for x in f["layers"]}
        push = lambda l: {"mid": near.get(f"{name}-m", 0), "front": near.get(f"{name}-a", 0), "L": near.get(f"{name}-aL", 0), "R": near.get(f"{name}-aR", 0)}.get(q.get(l), 0)  # noqa: E731
        chest = [j["head"][0] * .5 + j["hip"][0] * .5, j["head"][1] + 74 * s]
        self.parts = [("head", j["head"], j["head"], HEAD * s, 0), ("body", chest, j["hip"], BODY * s, 0),
                      ("legs", j["hip"], j["footL"], LEG * s, 0), ("legs", j["hip"], j["footR"], LEG * s, 0)]
        for k in "LR":
            self.parts += [("arm", j[f"shoulder{k}"], j[f"elbow{k}"], ARM * s, push(f"arm{k}")), ("arm", j[f"elbow{k}"], j[f"hand{k}"], ARM * s, push(f"arm{k}")),
                           ("hand", j[f"hand{k}"], j[f"hand{k}"], HAND * s, push(f"hand{k}"))]

    def at(self, p, push=0.0):
        """A point of the card as a point of the set."""
        x, y = p
        w = (self.pos[0] - self.n[1] * x * U, self.pos[1] + self.n[0] * x * U, self.pos[2] - y * U)
        k = 1 - push / self.D
        return tuple(self.cam[i] + (w[i] - self.cam[i]) * k for i in range(3))

    def ray(self, p):
        """Where the ray lens → p meets the card: (x, y in units, k) with k = 1 when p is on the card, < 1 when the card is nearer."""
        d = [p[i] - self.cam[i] for i in range(3)]
        den = -(d[0] * self.n[0] + d[1] * self.n[1])
        if den < 1e-6:
            return None
        k = self.D / den
        q = [self.cam[i] + k * d[i] for i in range(3)]
        return ((q[0] - self.pos[0]) * -self.n[1] + (q[1] - self.pos[1]) * self.n[0]) / U, -(q[2] - self.pos[2]) / U, k

    def cover(self, p, own=False, only=None):
        """The nearest part of this person on the ray to p: (part, k), None when the ray misses them."""
        r = self.ray(p)
        if not r:
            return None
        best = None
        for name, a, b, rad, push in self.parts:
            if (only and name not in only) or _seg(r, a, b) > rad * .92:
                continue
            k = r[2] * (1 - push / self.D)
            if best is None or k < best[1]:
                best = (name, k)
        return best

    def sample(self):
        """[(part, the point of the set)]: enough points to see who covers whom."""
        out = []
        for name, a, b, rad, push in self.parts:
            n = max(1, round(math.dist(a, b) / 22))
            for i in range(n + 1):
                c = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                for dx, dy in ((0, 0), (.7, 0), (-.7, 0), (0, .7), (0, -.7)) if rad > 20 else ((0, 0),):
                    out.append((name, self.at((c[0] + dx * rad, c[1] + dy * rad), push)))
        return out

    def face(self):
        h, s = self.f["joints"]["head"], self.sc
        x = 18 * math.sin(math.radians(max(-90, min(90, self.f["yaw"]))))
        return [self.at((h[0] + s * (x + r * math.cos(a)), h[1] + s * (6 + r * math.sin(a)))) for r in (8, 28) for a in (i * math.pi / 4 for i in range(8))]


def view(row) -> bk.View:
    c = row["cam"]
    return bk.View("cam", c["pos"], c["look"], c["lens"])


def inside(p, m=0) -> bool:
    return p is not None and m <= p[0] <= W - m and m <= p[1] <= H - m


def body(spec: dict, p: dict) -> list:
    """Points on a thing of the set, from its size in PROPS (r and h, or size), else its grips."""
    r, h = spec.get("r"), spec.get("h")
    if r or spec.get("size"):
        x, y, z = spec["size"] if spec.get("size") else (2 * r, 2 * r, h or 2 * r)
        pts = [(a * x * .42, b * y * .42, z * c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (.08, .5, .92)]
    else:
        pts = [(g["at"] if isinstance(g, dict) else g) for g in (spec.get("grips") or {}).values()] + [(0, 0, .03)]
    b, a, o = p["tip"], p["turn"], p["at"]
    out = []
    for x, y, z in pts:
        x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
        out.append((o[0] + x * math.cos(a) - y * math.sin(a), o[1] + x * math.sin(a) + y * math.cos(a), o[2] + z))
    return out


# ---------------------------------------------------------------- one scene
class Seen:
    """What was seen in which frames; told once per run of frames."""

    def __init__(self, shot, fps, first):
        self.shot, self.fps, self.first, self.d = shot, fps, first, {}

    def add(self, rule, i, what, need=1, sev="block", **k):
        self.d.setdefault((rule, what, need, sev, tuple(sorted(k.items()))), []).append(i)

    def issues(self, last) -> list:
        out = []
        for (rule, what, need, sev, k), fr in self.d.items():
            runs = []
            for i in fr:
                if runs and i <= runs[-1][1] + 2:
                    runs[-1][1] = i
                else:
                    runs.append([i, i])
            for a, b in runs:
                if b - a + 1 >= need or (b == last and rule in ("face_hidden",)):
                    out.append(fault(rule, self.shot, a / self.fps, [a, b], what, sev, **dict(k)))
        return out


def fault(rule, shot, t, frames, what, sev="block", **k) -> dict:
    fix = k.pop("fix", None) or FIX[rule].format(**{"who": "them", "x": "it", **k})
    return {"rule": rule, "severity": sev, "ref": shot, "t": round(t, 2), "frames": frames, "what": what,
            "fix": fix, "excepted": None}


def scene(sc: dict, place: dict, first: int = 0) -> list:
    """The faults of one solved scene, from its first frame that the film shows."""
    rows, fps, seen = sc["rows"], sc["fps"], Seen(sc["id"], sc["fps"], first)
    props, surf = place["props"], place["surfaces"]
    use = [r for r in rows if r["i"] >= first]
    prev, side, layer, moves, quiet = None, {}, {}, {}, []
    for row in use:
        i, cam, v = row["i"], row["cam"]["pos"], view(row)
        figs = {n: Fig(n, f, cam, row["cards"]) for n, f in row["figs"].items()}
        group = {n: g["anchor"] for g in row["groups"] for n in g["who"]}
        on = {n: g.pos and v.depth((*g.pos[:2], g.pos[2] + 1)) > .15 and any(inside(v.project(p)) for _, p in g.sample()[::3]) for n, g in figs.items()}
        _hands(row, figs, props, surf, seen, fps)
        _things(row, props, surf, seen)
        _cards(row, figs, group, on, props, seen, side, layer, v, cam, surf)
        _faces(row, figs, group, on, seen, v, use[-1]["i"], props)
        _speak(row, sc, seen, on)
        if prev:
            _moves(prev, row, seen, moves, fps)
            _fingers(prev, row, seen)
        _life(prev, row, on, quiet)
        prev = row
    _together(use, seen)
    _pops(moves, seen)
    _still(use, quiet, seen, fps)
    return seen.issues(use[-1]["i"] if use else 0)


def _hands(row, figs, props, surf, seen, fps):
    i = row["i"]
    held = {}
    for n, f in row["figs"].items():
        for s, h in f["holds"].items():
            held.setdefault(h["prop"], set()).add(n)
        for s in "LR":
            if f["bone"][s] > STRETCH:
                x = f["holds"].get(s, {}).get("prop", "")
                seen.add("reach", i, f"the {'left' if s == 'L' else 'right'} arm of {n} is stretched" + (f" to {x}" if x else ""), 3, who=n, x=x or "it")
            hw = f["holds"][s]["pt"] if s in f["holds"] else f["reach"].get(s) or f["world"][f"hand{s}"]
            for q, z in surf.items():
                if q != "floor" and z["x"][0] < hw[0] < z["x"][1] and z["y"][0] < hw[1] < z["y"][1] and z["z"] - .25 < hw[2] < z["z"] + (-.015 if s in f["holds"] else PALM):
                    seen.add("sink", i, f"a hand of {n} is inside the {q}", 3, x=q)
    for n, f in row["figs"].items():
        j, u = f["joints"], f["sc"]
        wide = j["shoulderR"][0] - j["shoulderL"][0] > 40 * u           # seen from the side the elbows are one behind the other (specs/092)
        if wide and j["elbowR"][0] - j["elbowL"][0] < 34 * u and j["handL"][0] < j["elbowL"][0] - 10 * u and j["handR"][0] > j["elbowR"][0] + 10 * u:
            seen.add("elbows", i, f"the elbows of {n} knock together in front of the body while the hands are apart", 3, who=n)
    for x, p in row["props"].items():
        by = p.get("by")
        if not by:
            continue
        if by not in row["figs"]:
            seen.add("hand_off", i, f"{x} is held by {by}, who is not in the scene", 1, who=by, x=x)
        elif by not in held.get(x, ()) and not p.get("hand"):
            seen.add("hand_off", i, f"{x} moves with {by}, but no hand of {by} is on it", max(3, round(.35 * fps)), who=by, x=x)


def _things(row, props, surf, seen):
    i = row["i"]
    for x, p in row["props"].items():
        x0, y0, z0 = p["at"]
        under = [(n, s) for n, s in surf.items() if n != x and s["x"][0] - .02 <= x0 <= s["x"][1] + .02 and s["y"][0] - .02 <= y0 <= s["y"][1] + .02]
        for n, s in under:
            if n != "floor" and s["z"] - .25 < z0 < s["z"] - .015 or (n == "floor" and z0 < s["z"] - .015):
                seen.add("sink", i, f"{x} is inside the {n}", 2, x=n)
        if p.get("by") or p.get("fly"):
            continue
        if p.get("on") and p["on"] not in surf:
            seen.add("floating", i, f"{x} stands on “{p['on']}”, which the place does not have", 1)
        elif not any(abs(z0 - s["z"]) <= .02 for n, s in under if not p.get("on") or p["on"] == n):
            seen.add("floating", i, f"{x} is in the air and nobody holds it", 2)


def _cards(row, figs, group, on, props, seen, side, layer, v, cam, surf):
    i, names = row["i"], [n for n in figs if on[n]]
    for a in range(len(names)):
        for b in names[a + 1:]:
            A, B = names[a], b
            if A in group and group.get(A) == group.get(B):
                continue
            # points of each on the other: who is in front, and does it change within the overlap
            fr = [0, 0]
            for p, q, s in ((figs[A], figs[B], 0), (figs[B], figs[A], 1)):
                for part, pt in p.sample():
                    if not inside(v.project(pt)):
                        continue
                    got = q.cover(pt)
                    if got and abs(got[1] - 1) * q.D > .004:
                        near = got[1] < 1                                    # q is nearer than this point of p
                        fr[s ^ near] += 1
            n = sum(fr)
            if n >= 4 and min(fr) >= max(2, .12 * n):
                seen.add("card_cut", i, f"the drawings of {A} and {B} pass through each other", 2)
        n0 = names[a]
        f = figs[n0]
        for q, z in surf.items():                                            # somebody who stands in the middle of a table
            if not (z["z"] > .2 and f.pos[2] < z["z"] - .1):
                continue
            if z["x"][0] < f.pos[0] < z["x"][1] and z["y"][0] < f.pos[1] < z["y"][1]:
                seen.add("card_cut", i, f"{n0} stands inside the {q}", 2)
            elif f.f["joints"]["head"][1] < -(z["z"] - f.pos[2]) / U:            # the drawing turns to the lens: its edge may reach into a seat beside it
                edge = [f.at((sx * BODY * f.sc, -(z["z"] - .02 - f.pos[2]) / U)) for sx in (-1, 1)]
                if any(z["x"][0] + .02 < e[0] < z["x"][1] - .02 and z["y"][0] + .02 < e[1] < z["y"][1] - .02 for e in edge):
                    seen.add("card_cut", i, f"the {q} cuts through the clothes of {n0}: move them away from its edge", 2)
    for x, p in row["props"].items():
        pts = [q for q in body(props.get(x, {}), p) if inside(v.project(q))]
        if len(pts) < 4:
            continue
        holders = {n for n, f in row["figs"].items() if any(h["prop"] == x for h in f["holds"].values())} | ({p["by"]} if p.get("by") else set())
        for n in names:
            got = [figs[n].cover(q) for q in pts]
            hid = sum(1 for g in got if g and g[1] < .998)
            if hid > (.85 if n in holders else 1.1) * len(pts):
                seen.add("order", i, f"{x} is hidden behind {n}, who holds it", 6)
            if n in holders:
                side.pop((x, n), None)
                continue
            body_ = [g for g in (figs[n].cover(q, only=("body", "legs", "head")) for q in pts) if g]
            if len(body_) >= .3 * len(pts):
                now = sum(1 if g[1] < 1 else -1 for g in body_)
                was = side.get((x, n))
                if was and now and (was[0] > 0) != (now > 0) and i - was[1] <= 3:
                    seen.add("order", i, f"{x} jumps from {'behind' if was[0] > 0 else 'before'} {n} to the other side while they overlap", 1)
                if now:
                    side[(x, n)] = (now, i)
        for g in row["groups"]:                                              # a solid thing between two who are one drawing
            who = [n for n in g["who"] if on[n]]
            d = [figs[n].D for n in who]
            c = math.dist(cam[:2], p["at"][:2])
            if len(who) > 1 and min(d) < c < max(d) and any(figs[n].cover(q) for n in who for q in pts):
                seen.add("order", i, f"{x} stands between {' and '.join(who)} while they are one drawing", 2)


def _faces(row, figs, group, on, seen, v, last, props):
    i = row["i"]
    for n, f in figs.items():
        r = row["figs"][n]
        if not on[n] or r["view"] == "back" or abs(r["yaw"]) > 100:
            continue
        top = f.at(r["joints"]["head"])
        d = bk.sub(top, v.frm)
        pitch = math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1])))
        if abs(pitch) > 50:
            seen.add("edge_on", i, f"{n} is seen from {'above' if pitch > 0 else 'below'} at {abs(pitch) // 5 * 5:.0f}°: the flat card shows", 2)
        P = f.face()
        see = [p for p in P if inside(v.project(p))]
        share = len(see) / len(P)
        if .12 < share < .8 and not r["go"]:
            seen.add("face_cut", i, f"the edge of the picture cuts the face of {n}", 10)
        if len(see) < 8:
            continue
        for m, g in figs.items():
            if m == n or (n in group and group.get(m) == group[n]) or not on[m]:
                continue
            if sum(1 for p in see if (c := g.cover(p)) and c[1] < .998) > .4 * len(see):
                seen.add("face_hidden", i, f"{m} covers the face of {n}", 16)
    for m, g in ((m, g) for m, g in figs.items() if row["figs"][m]["view"] == "back"):
        d = bk.sub(g.at(row["figs"][m]["joints"]["head"]), v.frm)
        if on[m] and abs(math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1])))) > 50:
            seen.add("edge_on", i, f"{m} is seen from above at a steep angle: the flat card shows", 2)
    for x, p in row["props"].items():                                        # a thing before a face, not one they hold themselves
        pts = [q for q in body(props.get(x, {}), p)]
        near = [q for q in map(v.project, pts) if q]
        if len(near) < 4 or p.get("by"):
            continue
        lo, hi = [min(q[k] for q in near) for k in (0, 1)], [max(q[k] for q in near) for k in (0, 1)]
        dp = v.depth(p["at"])
        for n, f in figs.items():
            if on[n] and row["figs"][n]["view"] != "back" and dp < v.depth(f.at(row["figs"][n]["joints"]["head"])):
                P = [q for q in map(v.project, f.face()) if inside(q)]
                if len(P) >= 8 and sum(1 for q in P if lo[0] < q[0] < hi[0] and lo[1] < q[1] < hi[1]) > .4 * len(P):
                    seen.add("face_hidden", i, f"{x} covers the face of {n}", 16)


def _speak(row, sc, seen, on):
    i, sp = row["i"], row["speaker"]
    for n, f in row["figs"].items():
        if str(f["mk"]).startswith("talk") and n != sp:
            seen.add("speaker", i, f"the mouth of {n} moves, but {sp + ' speaks' if sp else 'nobody speaks'}", 2)
    if sp and sp not in row["figs"]:
        seen.add("speaker", i, f"{sp} speaks here but is not in the scene", 1)


def _moves(a, b, seen, moves, fps):
    i = b["i"]
    for n, f in b["figs"].items():
        e = a["figs"].get(n)
        if not e:
            continue
        for j in JOINTS:
            moves.setdefault((n, j), {})[i] = math.dist(e["joints"][j], f["joints"][j]) / f["sc"]
        d = [f["pos"][k] - e["pos"][k] for k in range(3)]
        if math.hypot(*d) > .3:
            seen.add("pop", i, f"{n} jumps {math.hypot(*d):.1f} m in one frame", 1)
        turn = abs((f["heading"] - e["heading"] + 180) % 360 - 180)
        if turn > 60:
            seen.add("pop", i, f"{n} turns {turn // 10 * 10:.0f}° in one frame", 1)
        floor = abs(d[2]) < .002
        if not f["sit"] and floor and f["view"] == e["view"]:
            c = b["cam"]["pos"]
            ax, ay = c[0] - f["pos"][0], c[1] - f["pos"][1]
            m = math.hypot(ax, ay) or 1
            r, away = (-ay / m, ax / m), (ax / m, ay / m)
            lat, dep = d[0] * r[0] + d[1] * r[1], d[0] * away[0] + d[1] * away[1]
            foot = [abs(lat + (f["feet"][k][0] - e["feet"][k][0]) * U) for k in (0, 1) if f["planted"][k] and e["planted"][k]]
            if foot and min(foot) > .008 and abs(lat) > .004 or (not f["go"] and abs(dep) > .012):
                seen.add("slide", i, f"the feet of {n} slide over the floor", 5)
    for x, p in b["props"].items():
        q = a["props"].get(x)
        if q and not p.get("fly"):
            moves.setdefault((x, None), {})[i] = math.dist(p["at"], q["at"])
        if q and (p.get("state") != q.get("state")) and p.get("state") is None:
            seen.add("pop", i, f"{x} loses its state “{q['state']}”", 1)


def _fingers(a, b, seen):
    """specs/092: the ends of the fingers, from the palm, in the units of the card. Only the cast of engine/stage2 has them."""
    for n, f in b["figs"].items():
        e = a["figs"].get(n)
        if not e or not f.get("fingers") or not e.get("fingers") or f["view"] != e["view"]:
            continue
        for s in "LR":
            far = max(math.dist(p, q) for p, q in zip(e["fingers"][s], f["fingers"][s]))
            if far > FINGER:
                seen.add("fingers", b["i"], f"the fingers of {n} jump {far:.0f} units in one frame", 1)


def _together(use, seen):
    """A hand opens and closes finger by finger: all four on the move from the same frame, out of rest, is a stamp."""
    for a, b, c in zip(use, use[1:], use[2:]):
        for n, f in c["figs"].items():
            if not all(r["figs"].get(n, {}).get("fingers") for r in (a, b, c)):
                continue
            for s in "LR":
                bend = [[math.hypot(*p) for p in r["figs"][n]["fingers"][s]] for r in (a, b, c)]     # how far out: turning the hand changes nothing
                if all(abs(y - x) < .15 for x, y in zip(bend[0], bend[1])) and all(abs(z - y) > 1.5 for y, z in zip(bend[1], bend[2])):
                    seen.add("fingers", c["i"], f"all fingers of {n} change in the same frame", 1)


def _pops(moves, seen):
    """A pop stands alone; a quick gesture speeds up and slows down."""
    for (n, j), m in moves.items():
        for i, d in m.items():
            nb = max(m.get(i - 1, 0), m.get(i + 1, 0))
            if j is None:
                if d > .3 or (d > .09 and d > 2.2 * nb):
                    seen.add("pop", i, f"{n} jumps {d * 100:.0f} cm in one frame", 1)
            elif d > 75 or (d > 30 and d > 2 * nb):
                what = {"hand": "a hand", "elbo": "an elbow", "head": "the head", "hip": "the hip"}[j[:4]]
                seen.add("pop", i, f"{what} of {n} jumps {d:.0f} units in one frame", 1)


def _life(a, b, on, quiet):
    """How much a frame differs from the one before: joints and mouths of everybody in sight, things, the camera."""
    if not a:
        return
    m = math.dist(a["cam"]["pos"], b["cam"]["pos"]) * 60 + math.dist(a["cam"]["look"], b["cam"]["look"]) * 60 + abs(a["cam"]["lens"] - b["cam"]["lens"])
    for n, f in b["figs"].items():
        e = a["figs"].get(n)
        if e and on.get(n):
            m += max(math.dist(e["joints"][j], f["joints"][j]) for j in JOINTS) + (2 if e["mk"] != f["mk"] or abs(e["ma"] - f["ma"]) > .08 else 0) \
                + 3 * abs(e["lid"] - f["lid"]) + math.dist(e["pos"], f["pos"]) * 100 + abs(e["yaw"] - f["yaw"]) * .4
    for x, p in b["props"].items():
        if x in a["props"]:
            m += math.dist(p["at"], a["props"][x]["at"]) * 100 + abs(p["tip"] - a["props"][x]["tip"]) * 20
    quiet.append((b["i"], m))


def _still(use, quiet, seen, fps):
    if not any(r["figs"] for r in use):
        return
    run = []
    for i, m in quiet + [(None, 9)]:
        if m < .45:
            run.append(i)
            continue
        if len(run) > 1.6 * fps:
            seen.d[("stiff", f"nothing acts for {len(run) / fps:.1f} s: only breathing", 1, "warn",
                    (("fix", "give somebody a small act (nod, look, gesture) or a slow push of the camera"),))] = list(run)
        run = []
    for n in {n for r in use for n in r["figs"]}:                            # a scarf that blows on somebody who stands still
        rs = [r for r in use if n in r["figs"]]
        fr = [b["i"] for a, b in zip(rs, rs[1:]) if a["figs"][n]["wear"] != b["figs"][n]["wear"] and not b["figs"][n]["go"]
              and math.dist(a["figs"][n]["pos"], b["figs"][n]["pos"]) < .003]
        if len(fr) >= fps * .5:
            for i in fr:
                seen.add("stiff", i, f"what {n} wears keeps blowing while {n} stands still", round(fps * .4),
                         fix="move cloth only with the body (the kit's scarf hangs), or give the scene a wind that moves all of it")


# ---------------------------------------------------------------- the film
RULES = ("hand_off", "reach", "elbows", "floating", "sink", "card_cut", "order", "pop", "fingers", "slide", "face_cut", "face_hidden", "edge_on", "speaker", "stiff",
         "cut_hold", "cut_place", "cut_time", "cut_twice", "cut_heading", "cut_prop", "cut_180", "cut_jump")


def film(doc: dict, rs: list, out: Path) -> list:
    """rs: rows of stageshots with their place ("at"); every scene has <out>/<shot>/scene.json. The faults, in film order."""
    import stageledger
    import stageshots
    from filmcheck import tiers
    from concurrent.futures import ProcessPoolExecutor
    got = {r["shot"]: stageshots.scene(out, r["shot"]) for r in rs}
    if len(rs) > 6:
        with ProcessPoolExecutor(6) as ex:
            found = list(ex.map(scene, [got[r["shot"]] for r in rs], [_plain(r["at"]) for r in rs], [r["first"] for r in rs]))
    else:
        found = [scene(got[r["shot"]], r["at"], r["first"]) for r in rs]
    issues = [i for x in found for i in x] + stageledger.film(doc, rs, got)
    order = {s["shot"]: n for n, s in reversed(list(enumerate(doc["timeline"]["segments"])))}
    issues.sort(key=lambda i: (order.get(i["ref"], 0), i["t"]))
    return tiers.apply_exceptions(issues, tiers.load_exceptions(doc["dir"]))


def _plain(at: dict) -> dict:
    return {k: at[k] for k in ("id", "props", "surfaces", "spots")}


def report(issues: list, say) -> None:
    for i in issues:
        mark = "·" if i.get("excepted") else "!" if i["severity"] == "warn" else "✗"
        a, b = i["frames"]
        say(f"  {mark} {i['ref']} {i['rule']} {i['t']:.2f} s (frame {a}{f'–{b}' if b > a else ''}): {i['what']}"
            + (f"  (excepted: {i['excepted']['reason']})" if i.get("excepted") else f". {i['fix'][:1].upper() + i['fix'][1:]}" if i["fix"] else ""))
