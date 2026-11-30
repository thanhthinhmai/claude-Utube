"""qc angles and angles suggest (specs/043): shot angles by the cutting grammar of the reference.

check()      every cut of the film (FR-005): cut_180 (the camera jumps to the other side of the line of action),
             cut_jump (same people, same size, views < 30° apart: research R3), eyeline_flip / travel_flip (a person
             looks or walks to the other screen side: R4). Blocking rules (clarify Q1): `ae render` waits for them.
grammar()    the whole film against the style's grammar.json (FR-006): grammar_step, grammar_run, grammar_angle,
             grammar_end. Warnings only.
gate()       [] when `ae render` may run (like depthcheck.gate); films without blocking.json are never blocked.
suggest()    2–3 options per shot, chosen per scene as one sequence (R7, Viterbi over view × size): the blocking
             rules are hard constraints, the grammar is the cost; candidate views are the set's plates plus views made
             from where the people stand (R8: two, over-the-shoulder, single, wide, high for huge only).
Exceptions are per shot and by the user only (tiers.ANGLE_RULES)."""
import datetime as dt
import hashlib
import json
import math
from pathlib import Path

from filmcheck import blocking as bk
from filmcheck import stylerefs, tiers

TIER = "angles"
BLOCK_RULES = tiers.ANGLE_RULES
JUMP_DEG, JUMP_M = 30.0, 1.0          # R3
SIDE_MIN = 0.2                        # R4: |screen side| below this looks into or out of the lens
STEP_GAP = 0.15                       # SC-003: ±15 points per step group
EYE_MIN = 0.80
FIX = {
    "cut_180": "put {b}'s camera on side {side} of the line ({line}), or cut through a shot on the line",
    "cut_jump": "change the size by one step, or move {b}'s camera ≥ 30° around the subject",
    "eyeline_flip": "keep {who} looking to the {dir} of the screen: use a view on the same side of {who}'s gaze",
    "travel_flip": "keep {who} walking to the {dir} of the screen: use a view on the same side of the path",
}


class AnglesError(Exception):
    """Cannot run (exit code 2): not an AE film, bad blocking.json, no grammar for the style."""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _film(d: Path) -> dict:
    try:
        doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise AnglesError(f"film.json cannot be read: {e}")
    if doc.get("engine") != "ae":
        raise AnglesError("qc angles is for After Effects films (film.json engine \"ae\")")
    return doc


def _starts(d: Path, shots: list) -> dict:
    """Second at which each shot starts (timing.json, else even 3 s shots)."""
    try:
        t = json.loads((d / "timing.json").read_text(encoding="utf-8"))
        fps, fr = float(t.get("fps") or 30), t.get("frames") or {}
    except (OSError, ValueError):
        fps, fr = 30.0, {}
    out, acc = {}, 0.0
    for s in shots:
        out[s] = round(acc, 2)
        acc += (fr.get(s) or 90) / fps
    out["_end"] = round(acc, 2)
    return out


def load_grammar(d: Path, doc: dict, style: str = None):
    slug = style or doc.get("style") or stylerefs.slug_of(d)
    if not slug:
        return None, None
    f = stylerefs.style_dir(d, slug) / "grammar.json"
    try:
        return slug, json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return slug, None


# ---------- the cut rules ----------
def _line_name(b: bk.Blocking, sc: dict, s: str) -> str:
    pr = b.pair(sc, s)
    return "–".join(pr) if pr else "gaze"


def cut_issues(b: bk.Blocking, plan: dict, a: str, c: str, t: float) -> list:
    """The blocking-rule issues of the cut a → c (both in the same scene)."""
    sc = b.scene_of.get(a)
    if sc is None or b.scene_of.get(c) is not sc:
        return []
    ra, rc = b.shot_rows.get(a) or {}, b.shot_rows.get(c) or {}
    va, vc = b.view(sc, ra["view"]), b.view(sc, rc["view"])
    out = []
    cut = f"{a}>{c}"
    if not ra.get("line_reset"):
        pa, pc = b.pair(sc, a), b.pair(sc, c)
        la, lc = b.line(sc, a), b.line(sc, c)
        if la and lc and (pa == pc or (pa and pc and set(pa) == set(pc))):
            line = lc if pa == pc else (lc[0], lc[1])
            sa, s_c = b.side(va, la), b.side(vc, line)
            if pa != pc:                                         # same pair named the other way round: flip c's side
                s_c = {"A": "B", "B": "A"}.get(s_c, s_c)
            if {sa, s_c} == {"A", "B"}:
                out.append({"cut": cut, "shot": c, "t": t, "rule": "cut_180", "severity": "block",
                            "have": {a: sa, c: s_c}, "want": {c: sa},
                            "fix": FIX["cut_180"].format(b=c, side=sa, line=_line_name(b, sc, c))})
    fa, fc = list(ra.get("frame") or []), list(rc.get("frame") or [])
    if fa and set(fa) == set(fc):
        za, zc = b.size(a, plan), b.size(c, plan)
        ang, dist = bk.angle_between(va, vc), bk.floor_dist(va, vc)
        if za == zc and ang < JUMP_DEG and dist < JUMP_M:
            out.append({"cut": cut, "shot": c, "t": t, "rule": "cut_jump", "severity": "block",
                        "have": {"size": zc, "deg": round(ang, 1), "m": round(dist, 2)},
                        "want": {"deg": f"≥ {JUMP_DEG:.0f}", "or": "another size"}, "fix": FIX["cut_jump"].format(b=c)})
    if not any(i["rule"] == "cut_180" for i in out) and not ra.get("line_reset"):
        ca_, cc_ = b.cast_at(sc, a), b.cast_at(sc, c)
        for who in [w for w in fa if w in fc]:
            turned = who in ((rc.get("cast") or {}))
            for rule, vec_a, vec_c in (("eyeline_flip", (ca_.get(who) or {}).get("face"), (cc_.get(who) or {}).get("face")),
                                       ("travel_flip", _path_vec(ra, who), _path_vec(rc, who))):
                if not vec_a or not vec_c or (rule == "eyeline_flip" and turned):
                    continue
                xa, xc = va.screen_side(vec_a), vc.screen_side(vec_c)
                if abs(xa) >= SIDE_MIN and abs(xc) >= SIDE_MIN and (xa > 0) != (xc > 0):
                    d = "right" if xa > 0 else "left"
                    out.append({"cut": cut, "shot": c, "t": t, "rule": rule, "severity": "block",
                                "have": {a: round(xa, 2), c: round(xc, 2), "who": who}, "want": {c: d},
                                "fix": FIX[rule].format(who=who, dir=d)})
    return out


def _path_vec(row: dict, who: str):
    p = row.get("path")
    if not p or len(p) < 2:
        return None
    if row.get("walker") and row["walker"] != who:
        return None
    if not row.get("walker") and (row.get("frame") or [None])[0] != who:
        return None
    return (p[-1][0] - p[0][0], p[-1][1] - p[0][1])


# ---------- the grammar ----------
def size_seq(b, doc: dict) -> list:
    plan = doc.get("shot_plan") or {}
    out = []
    for s in doc.get("shots") or []:
        if b is not None:
            out.append(b.size(s, plan))
        else:
            out.append((plan.get(s) or {}).get("size") or ((plan.get(s) or {}).get("angle") or {}).get("size"))
    return out


def height_seq(b, doc: dict) -> list:
    plan = doc.get("shot_plan") or {}
    out = []
    for s in doc.get("shots") or []:
        h = ((plan.get(s) or {}).get("angle") or {}).get("height") or (plan.get(s) or {}).get("cam_height")
        if not h and b is not None and b.scene_of.get(s):
            h = b.view(b.scene_of[s], b.shot_rows[s]["view"]).height
        out.append(h)
    return out


def step_shares(sizes: list) -> dict:
    n = {"0": 0, "1": 0, "2": 0, "3+": 0}
    for x, y in zip(sizes, sizes[1:]):
        st = bk.size_step(x, y)
        if st is None:
            continue
        k = str(abs(st)) if abs(st) < 3 else "3+"
        n[k] += 1
    tot = sum(n.values())
    return {k: (v / tot if tot else 0.0) for k, v in n.items()}, tot


def longest_run(sizes: list) -> tuple:
    best, cur, start, at = 0, 0, 0, 0
    for i, s in enumerate(sizes):
        if i and s == sizes[i - 1] and s in bk.SIZES:
            cur += 1
        else:
            cur, start = 1, i
        if cur > best:
            best, at = cur, start
    return best, at


def grammar(doc: dict, b, g: dict, starts: dict) -> list:
    """FR-006 warnings: have/want with the reference numbers."""
    if not g:
        return []
    shots = doc.get("shots") or []
    sizes = size_seq(b, doc)
    out = []
    sh, tot = step_shares(sizes)
    want = g.get("step_share") or {}
    if tot >= 4:
        off = {k: round(sh[k], 3) for k in sh if k in want and abs(sh[k] - want[k]) > STEP_GAP}
        if off:
            out.append({"rule": "grammar_step", "have": {k: round(v, 3) for k, v in sh.items()},
                        "want": {k: round(want.get(k, 0), 3) for k in sh}, "off": sorted(off),
                        "fix": "change sizes at cuts: mostly one step, about a third held, few jumps of 2+"})
    run, at = longest_run(sizes)
    p95 = g.get("run_p95") or 3
    if run > p95:
        out.append({"rule": "grammar_run", "shot": shots[at] if shots else None, "t": starts.get(shots[at]) if shots else None,
                    "have": {"run": run, "size": sizes[at]}, "want": {"run_p95": p95},
                    "fix": f"break the run of {run} {sizes[at]} shots with a size one step tighter or looser"})
    hs = [h for h in height_seq(b, doc) if h]
    if hs:
        eye = sum(1 for h in hs if h == "eye") / len(hs)
        if eye < EYE_MIN:
            out.append({"rule": "grammar_angle", "have": {"eye": round(eye, 3)}, "want": {"eye": f"≥ {EYE_MIN}"},
                        "fix": "use eye-level cameras; high only for huge shots"})
        hs_all = height_seq(b, doc)
        high_not_huge = [shots[i] for i, h in enumerate(hs_all) if h in ("high", "top") and sizes[i] != "huge"]
        allowed = (g.get("high_by_size") or {}).get("wide", 0.02) * 2
        if high_not_huge and len(high_not_huge) / len(hs) > max(allowed, 0.05):
            out.append({"rule": "grammar_angle", "have": {"high_not_huge": high_not_huge}, "want": {"high": "huge shots"},
                        "fix": "bring these cameras to eye level, or make the shot huge"})
    end = g.get("end") or {}
    if shots and end:
        last = shots[-1]
        try:
            t = json.loads((Path(doc.get("_dir", ".")) / "timing.json").read_text(encoding="utf-8"))
            fr = t.get("frames") or {}
            durs = sorted(fr.get(s, 0) for s in shots)
            med = durs[len(durs) // 2] or 1
            ratio = fr.get(last, 0) / med
        except (OSError, ValueError):
            ratio = None
        mv = (((doc.get("shot_plan") or {}).get(last) or {}).get("camera") or {}).get("move")
        bad = []
        if ratio is not None and ratio < 1.0:
            bad.append(f"length {ratio:.2f}× the median")
        if (end.get("pull_share") or 0) >= 0.3 and mv and mv != "pull":
            bad.append(f"camera {mv}")
        if bad:
            out.append({"rule": "grammar_end", "shot": last, "t": starts.get(last),
                        "have": {"end": ", ".join(bad)},
                        "want": {"dur_over_median": end.get("dur_over_median"), "pull_share": end.get("pull_share")},
                        "fix": "make the last shot longer than the median and pull out"})
    return out


# ---------- run, gate ----------
def fingerprint(d: Path) -> str:
    h = hashlib.sha256()
    for name in ("blocking.json", "timing.json"):
        p = d / name
        h.update(p.read_bytes() if p.is_file() else b"-")
    try:
        doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    h.update(json.dumps([doc.get("shots"), doc.get("shot_plan"), doc.get("style")], sort_keys=True).encode())
    return h.hexdigest()[:16]


def _apply_exceptions(d: Path, issues: list) -> list:
    exc = {(e.get("shot"), e.get("rule")): e for e in tiers.load_exceptions(d)}
    for i in issues:
        e = exc.get((i["shot"], i["rule"]))
        if e:
            i["excepted"] = {"reason": e.get("reason"), "by": e.get("by", "user")}
    return issues


def check(d: Path, style: str = None) -> dict:
    """The angles tier (not saved)."""
    d = Path(d)
    doc = _film(d)
    shots = doc.get("shots") or []
    try:
        b = bk.load(d, shots)
    except bk.BlockingError as e:
        raise AnglesError(str(e))
    starts = _starts(d, shots)
    plan = doc.get("shot_plan") or {}
    issues = []
    if b is not None:
        for a, c in zip(shots, shots[1:]):
            issues += cut_issues(b, plan, a, c, starts.get(c))
    slug, g = load_grammar(d, doc, style)
    doc["_dir"] = str(d)
    warns = grammar(doc, b, g, starts)
    if g is None:
        warns.append({"rule": "grammar_missing", "have": {"style": slug}, "want": {"grammar.json": "learn grammar"},
                      "fix": f"sh bin/studio learn grammar <set> --write {slug or '<style>'}"})
    _apply_exceptions(d, issues)
    blk = [i for i in issues if i["severity"] == "block" and not i.get("excepted")]
    sizes = size_seq(b, doc)
    sh, _ = step_shares(sizes)
    return {"pass": not blk, "issues": issues, "warnings": warns, "map_missing": b is None,
            "measures": {"style": slug, "sizes": dict(zip(shots, sizes)), "step_share": sh,
                         "run": longest_run(sizes)[0], "cuts": max(0, len(shots) - 1)},
            "fingerprint": fingerprint(d), "checked_at": now()}


def run(d: Path, style: str = None) -> dict:
    r = check(d, style)
    tiers.save_tier(Path(d), TIER, r)
    return r


def recompute(d: Path) -> dict:
    r = tiers.load_tier(Path(d), TIER)
    if not r:
        return {}
    for i in r["issues"]:
        i.pop("excepted", None)
    _apply_exceptions(Path(d), r["issues"])
    r["pass"] = not [i for i in r["issues"] if i["severity"] == "block" and not i.get("excepted")]
    tiers.save_tier(Path(d), TIER, r)
    return r


def gate(film_dir) -> list:
    """[] when `ae render` may run; else one reason per blocked cut (clarify Q1)."""
    d = Path(film_dir)
    if not bk.path(d).is_file():
        return []
    r = tiers.load_tier(d, TIER)
    if not r:
        return [f"qc angles has not run: sh bin/studio qc angles {d.name}"]
    if r.get("fingerprint") != fingerprint(d):
        return [f"the film changed since qc angles: sh bin/studio qc angles {d.name}"]
    return [f"{i['cut']} {i['rule']}: have {json.dumps(i['have'])} — {i['fix']}"
            for i in r["issues"] if i["severity"] == "block" and not i.get("excepted")]


def issue_line(i: dict) -> str:
    mark = "·" if i.get("excepted") else ("!" if i.get("severity") == "warn" else "✗")
    t = f" @{i['t']:.1f}s" if isinstance(i.get("t"), (int, float)) else ""
    tail = f" (excepted: {i['excepted']['reason']})" if i.get("excepted") else f" — {i['fix']}"
    return f"  {mark} {i.get('cut') or i.get('shot') or ''} {i['rule']}{t}: have {json.dumps(i['have'], ensure_ascii=False)}{tail}"


# ---------- suggest (US3) ----------
SCALE_MAX = 1.6                       # start zoom of a 1920 plate before it softens
NEW_PLATE_COST = 0.3                  # clarify Q2: a new plate is fine in the test phase when the set can render
HIGH_COST = 3.0                       # camera-042: high cameras are almost only huge shots
OPEN_COST = {"huge": 0.3, "wide": 0.0, "med": 1.2, "cu": 2.0, "ecu": 3.0}       # a scene opens wide
END_COST = {"huge": 0.0, "wide": 0.0, "med": 3.0, "cu": 5.0, "ecu": 6.0}        # the film ends wide, pulling out (outweighs run and pair costs)
OTS_BONUS = 0.25                      # camera-042 §2: dirty singles / over-the-shoulder in dialogue
OTS_BACK = 1.15                       # metres behind the near person: the shoulder fills about a third, not half
PAIR_W = 0.25                         # the (size, height, framing) pair table is sparse for ots (4 % of shots)
HINT_BONUS = 1.0                      # the writer's size wish for a shot (blocking.json shots.<S>.size)
RUN_COST = 2.0                        # each shot past the style's run_p95 of one size (camera-042 §3)
REPEAT_VIEW_COST = 0.6                # same camera across a cut (a punch-in) is allowed but not the habit
MERGE_M, MERGE_DEG = 0.5, 10.0        # R8: a made view this close to a plate uses the plate


def _rot(v, deg):
    r = math.radians(deg)
    return (v[0] * math.cos(r) - v[1] * math.sin(r), v[0] * math.sin(r) + v[1] * math.cos(r))


def _lens_for(dist: float, h: float, size: str) -> float:
    """The lens (mm) that shows a person of height h at `dist` at the middle of a size band (R5)."""
    f = bk.SIZE_MID[size] * bk.H * dist / max(h, 0.3)
    return max(18.0, min(100.0, f / bk.W * bk.FILM_MM))


def made_views(b: bk.Blocking, scene: dict, shot: str) -> list:
    """R8: (name, View, kind, people) made from where the people stand at this shot."""
    cast = b.cast_at(scene, shot)
    out = []
    sid = scene["set"]
    pr = b.pair(scene, shot)
    if pr and all(p in cast and cast[p].get("at") for p in pr):
        A, B = pr
        a, c = cast[A], cast[B]
        pa, pb = tuple(a["at"]), tuple(c["at"])
        dvec = (pb[0] - pa[0], pb[1] - pa[1])
        dist = math.hypot(*dvec)
        u = bk.norm(dvec)
        mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
        hz = 0.8 * (a.get("h", 1.3) + c.get("h", 1.3)) / 2 + 0.05
        for side, n in (("A", (-u[1], u[0])), ("B", (u[1], -u[0]))):
            for tag, k in (("two", max(1.4 * dist, 1.8)), ("wide", max(3.2, 2.4 * dist))):
                frm = (mid[0] + n[0] * k, mid[1] + n[1] * k, hz)
                out.append((f"{sid}_{tag}_{side}", bk.View(f"{sid}_{tag}_{side}", frm, (mid[0], mid[1], hz - 0.25),
                                                            28 if tag == "two" else 24), tag, [A, B]))
            frm = (mid[0] + n[0] * 5.0, mid[1] + n[1] * 5.0, 3.8)
            out.append((f"{sid}_high_{side}", bk.View(f"{sid}_high_{side}", frm, (mid[0], mid[1], 0.5), 22), "high", [A, B]))
            for X, Y, px, py in ((A, B, pa, pb), (B, A, pb, pa)):
                hy = cast[Y].get("h", 1.3)
                ux = bk.norm((py[0] - px[0], py[1] - px[1]))
                frm = (px[0] - ux[0] * OTS_BACK + n[0] * 0.45, px[1] - ux[1] * OTS_BACK + n[1] * 0.45, 0.82 * cast[X].get("h", 1.3) + 0.05)
                look = (py[0], py[1], 0.75 * hy)
                for size in ("med", "cu"):
                    dd = math.dist(frm[:2], py)
                    nm = f"{sid}_ots_{X}_{side}_{size}"
                    out.append((nm, bk.View(nm, frm, look, _lens_for(dd, hy, size)), "ots", [Y, X]))
                hx = cast[X].get("h", 1.3)
                dirc = max((_rot(ux, 35), _rot(ux, -35)), key=lambda q: q[0] * n[0] + q[1] * n[1])   # toward this side
                for size in ("med", "cu"):
                    frm = (px[0] + dirc[0] * 2.0, px[1] + dirc[1] * 2.0, 0.82 * hx + 0.05)
                    nm = f"{sid}_single_{X}_{side}_{size}"
                    out.append((nm, bk.View(nm, frm, (px[0], px[1], 0.75 * hx), _lens_for(2.0, hx, size)), "single", [X]))
    else:
        people = (b.shot_rows.get(shot) or {}).get("frame") or list(cast.keys())
        for X in people[:1]:
            c = cast.get(X) or {}
            if not c.get("at") or not c.get("face"):
                continue
            p, f, hx = tuple(c["at"]), bk.norm(c["face"]), c.get("h", 1.3)
            for side, sgn in (("A", 1), ("B", -1)):
                for tag, deg, dd in (("front", 40, 2.2), ("side", 90, 2.4)):
                    dirc = _rot(f, sgn * deg)
                    for size in ("wide", "med", "cu"):
                        frm = (p[0] + dirc[0] * dd, p[1] + dirc[1] * dd, 0.82 * hx + 0.05)
                        nm = f"{sid}_{tag}_{X}_{side}_{size}"
                        out.append((nm, bk.View(nm, frm, (p[0], p[1], 0.75 * hx), _lens_for(dd, hx, size)), "single", [X]))
                n = _rot(f, sgn * 90)
                frm = (p[0] - f[0] * 1.6 + n[0] * 0.5, p[1] - f[1] * 1.6 + n[1] * 0.5, 0.82 * hx + 0.1)
                nm = f"{sid}_back_{X}_{side}"
                out.append((nm, bk.View(nm, frm, (p[0] + f[0] * 3, p[1] + f[1] * 3, 0.7 * hx), 28), "back", [X]))
    return out


def _visible(b, scene, shot, v: bk.View) -> list:
    """People whose feet fall in the frame, the subject first: the person nearest the point the camera looks at
    (ties within 0.3 m: the larger one), then the others largest first (a dirty shoulder comes after)."""
    out = []
    for who, c in b.cast_at(scene, shot).items():
        p = v.person(c["at"], c.get("h", bk.KID_M)) if c.get("at") else None
        if p and -0.05 * bk.W <= p["foot"][0] <= 1.05 * bk.W and p["head"][1] < bk.H:
            out.append((math.dist(c["at"], v.look[:2]), p["px"], who))
    if not out:
        return []
    near = min(o[0] for o in out)
    subj = max((o for o in out if o[0] <= near + 0.3), key=lambda o: o[1])
    rest = sorted((o for o in out if o is not subj), key=lambda o: -o[1])
    return [subj[2]] + [o[2] for o in rest]


def _framing(kind: str, people: list) -> str:
    if kind == "ots":
        return "ots"
    return {0: "none", 1: "single", 2: "two"}.get(len(people), "group")


def candidates(b: bk.Blocking, scene: dict, shot: str, can_render: bool) -> list:
    """States of one shot: {view, kind, people, size, scale, needs_plate}."""
    want = list((b.shot_rows.get(shot) or {}).get("intent") or (b.shot_rows.get(shot) or {}).get("frame") or [])
    have = b.views(scene["set"])
    pool = [(k, v, "plate", None) for k, v in have.items()]
    fl = b.sets[scene["set"]].get("floor")
    for nm, v, kind, ppl in made_views(b, scene, shot):
        if fl and not (min(fl[0][0], fl[1][0]) + 0.15 <= v.frm[0] <= max(fl[0][0], fl[1][0]) - 0.15
                       and min(fl[0][1], fl[1][1]) + 0.15 <= v.frm[1] <= max(fl[0][1], fl[1][1]) - 0.15):
            continue                                   # R8: a made camera stands inside the room
        near = [k for k, hv in have.items() if bk.floor_dist(hv, v) < MERGE_M and bk.angle_between(hv, v) < MERGE_DEG
                and abs(hv.lens - v.lens) / v.lens < 0.25]
        if not near:
            pool.append((nm, v, kind, ppl))
    out = []
    for nm, v, kind, ppl in pool:
        vis = _visible(b, scene, shot, v)
        people = ppl if ppl else vis
        if kind is not None and ppl and not all(p in vis for p in ppl[:1]):
            continue
        if want:
            main = people[0] if people else None
            if main not in want or not all(w in vis for w in want):
                continue
            if kind == "plate" and len(set(vis) - set(want)) > 1:
                continue
        c = b.cast_at(scene, shot).get(people[0]) if people else None
        if not c:
            continue
        pp = v.person(c["at"], c.get("h", bk.KID_M))
        if not pp:
            continue
        r = pp["px"] / bk.H
        needs = kind not in (None, "plate")
        if needs and not can_render:
            continue
        k_ = kind if kind not in (None,) else "plate"
        if k_ == "plate":
            k_ = "ots" if len(vis) >= 2 and _depth_order_ots(b, scene, shot, v, vis) else "plate"
        for s in (1.0, SCALE_MAX):
            size = bk.size_of_ratio(r * s)
            if s > 1.0 and size == bk.size_of_ratio(r):
                continue
            scale = 1.0
            if s > 1.0:
                edge = dict(bk.SIZE_EDGES)[size]
                scale = round(min(SCALE_MAX, max(1.0, edge / r * 1.05)), 3)
            if v.height in ("high", "top") and size != "huge":
                continue
            out.append({"view": nm, "v": v, "kind": k_, "people": people, "size": size, "scale": scale,
                        "needs_plate": needs, "height": v.height, "framing": _framing(k_, people if k_ != "plate" else vis)})
    return out


def _depth_order_ots(b, scene, shot, v, vis) -> bool:
    """A plate is over-the-shoulder when the nearest visible person is cut by the frame edge (dirty foreground)."""
    cast = b.cast_at(scene, shot)
    for who in vis[1:]:
        c = cast.get(who) or {}
        p = v.person(c["at"], c.get("h", bk.KID_M)) if c.get("at") else None
        if p and (p["head"][1] < 0 or p["foot"][0] < 0.15 * bk.W or p["foot"][0] > 0.85 * bk.W) and p["px"] > 1.5 * bk.H:
            return True
    return False


def _trans_ok(b, scene, a, sa, c, sc_):
    """The blocking rules between two states (same code as qc angles, on temporary rows)."""
    rows = b.shot_rows
    keep = {a: rows.get(a), c: rows.get(c)}
    views = b.sets[scene["set"]].setdefault("views", {})
    added = []
    for st in (sa, sc_):
        if st["view"] not in views:
            views[st["view"]] = st["v"].as_dict()
            added.append(st["view"])
    try:
        for s, st in ((a, sa), (c, sc_)):
            r = dict(rows.get(s) or {})
            r.update({"view": st["view"], "frame": st["people"] if st["kind"] != "plate" else (r.get("frame") or st["people"])})
            rows[s] = r
        plan = {a: {"size": sa["size"]}, c: {"size": sc_["size"]}}
        return not cut_issues(b, plan, a, c, 0.0)
    finally:
        for s, r in keep.items():
            if r is None:
                rows.pop(s, None)
            else:
                rows[s] = r
        for k in added:
            views.pop(k, None)


def _pair_key(s):
    return f"{s['size']}|{s['height']}|{s['framing']}"


def _cost_step(g, sa, sc_):
    st = bk.size_step(sa["size"], sc_["size"])
    share = g.get("step_share") or {}
    k = None if st is None else (str(abs(st)) if abs(st) < 3 else "3+")
    p = share.get(k, 0.05) if k else 0.2
    cost = -math.log(p + 0.01)
    pairs = g.get("pairs") or {}
    if pairs:
        e = pairs.get(f"{_pair_key(sa)}>{_pair_key(sc_)}")
        cost += PAIR_W * -math.log((e or {}).get("p", 0.0) + 0.01)
    if sa["view"] == sc_["view"]:
        cost += REPEAT_VIEW_COST          # camera-042 §2: cuts in one set change the angle (reverse, side, behind)
    return cost


def _cost_state(g, s, first: bool, last: bool, dialogue: bool):
    c = 0.0
    if s["needs_plate"]:
        c += NEW_PLATE_COST
    if s["scale"] > 1.0:
        c += 0.2
    if s["height"] in ("high", "top") and s["size"] != "huge":
        c += HIGH_COST
    if s["height"] == "low":
        c += 1.5
    if first:
        op = g.get("open_share") or {}
        c += 0.8 * -math.log(op.get(s["size"], 0.0) + 0.03) if op else OPEN_COST.get(s["size"], 1.0)
    if last:
        c += END_COST.get(s["size"], 1.0)
    if dialogue and s["framing"] == "ots":
        c -= OTS_BONUS
    fs = g.get("framing_share") or {}
    if fs and s["framing"] in fs:
        c += 0.3 * -math.log(fs[s["framing"]] + 0.02)
    return c


def _viterbi(b, scene, shots, states, g, last_shot, fixed):
    """Best sequence over (state, same-size run length): a run longer than the style's run_p95 costs RUN_COST per
    extra shot (R7). Returns the path of state indexes and per-shot min costs through each state (fwd, bwd)."""
    n = len(shots)
    R = int(g.get("run_p95") or 3) + 1
    dialogue = bool(b.pair(scene, shots[0]))
    unary = [[_cost_state(g, s, i == 0, shots[i] == last_shot, dialogue) for s in states[i]] for i in range(n)]
    for i, s in enumerate(shots):
        hint = (b.shot_rows.get(s) or {}).get("size")
        if hint:
            unary[i] = [u - HINT_BONUS if st["size"] == hint else u for u, st in zip(unary[i], states[i])]
        if s in fixed:
            unary[i] = [u if (st["view"], st["size"]) == fixed[s] else math.inf for u, st in zip(unary[i], states[i])]
    trans = []
    for i in range(1, n):
        m = [[math.inf] * len(states[i]) for _ in states[i - 1]]
        for x, sa in enumerate(states[i - 1]):
            for y, sc_ in enumerate(states[i]):
                if _trans_ok(b, scene, shots[i - 1], sa, shots[i], sc_):
                    m[x][y] = _cost_step(g, sa, sc_)
        trans.append(m)

    def step(i, x, r, y):
        """(cost, new run) of going from (x, r) at shot i-1 to y at shot i."""
        same = states[i - 1][x]["size"] == states[i][y]["size"]
        r2 = min(R, r + 1) if same else 1
        extra = RUN_COST if same and r + 1 >= R else 0.0
        return trans[i - 1][x][y] + extra, r2

    INF = math.inf
    f = [[[INF] * (R + 1) for _ in states[i]] for i in range(n)]
    bp = [[[None] * (R + 1) for _ in states[i]] for i in range(n)]
    for y in range(len(states[0])):
        f[0][y][1] = unary[0][y]
    for i in range(1, n):
        for x in range(len(states[i - 1])):
            for r in range(1, R + 1):
                base = f[i - 1][x][r]
                if base == INF:
                    continue
                for y in range(len(states[i])):
                    c, r2 = step(i, x, r, y)
                    v = base + c + unary[i][y]
                    if v < f[i][y][r2]:
                        f[i][y][r2], bp[i][y][r2] = v, (x, r)
    g_ = [[[INF] * (R + 1) for _ in states[i]] for i in range(n)]
    for y in range(len(states[-1])):
        g_[-1][y] = [0.0] * (R + 1)
    for i in range(n - 1, 0, -1):
        for x in range(len(states[i - 1])):
            for r in range(1, R + 1):
                best = INF
                for y in range(len(states[i])):
                    c, r2 = step(i, x, r, y)
                    v = c + unary[i][y] + g_[i][y][r2]
                    if v < best:
                        best = v
                g_[i - 1][x][r] = best
    fwd = [[min(f[i][y][1:]) for y in range(len(states[i]))] for i in range(n)]
    bwd = [[min((g_[i][y][r] for r in range(1, R + 1) if f[i][y][r] < INF), default=INF) for y in range(len(states[i]))]
           for i in range(n)]
    best, end = INF, None
    for y in range(len(states[-1])):
        for r in range(1, R + 1):
            if f[-1][y][r] < best:
                best, end = f[-1][y][r], (y, r)
    if end is None:
        return None, fwd, bwd
    path, cur = [end[0]], end
    for i in range(n - 1, 0, -1):
        cur = bp[i][cur[0]][cur[1]]
        path.append(cur[0])
    path.reverse()
    return path, fwd, bwd


def _evidence(d: Path, slug: str, g: dict, prev, s) -> dict:
    ev = None
    if prev is not None:
        e = (g.get("pairs") or {}).get(f"{_pair_key(prev)}>{_pair_key(s)}")
        if e and e.get("evidence"):
            ev = e["evidence"][0]
        if not ev:
            st = bk.size_step(prev["size"], s["size"])
            k = None if st is None else (str(abs(st)) if abs(st) < 3 else "3+")
            ev = ((g.get("step_evidence") or {}).get(k) or [None])[0]
    else:
        ev = ((g.get("open_evidence") or {}).get(s["size"]) or [None])[0]
    frames = []
    if ev and slug:
        cam = stylerefs.style_dir(d, slug) / "camera"
        for part in ev.split(">"):
            vid, _, sid = part.partition(":")
            for tag in ("a", "b"):
                f = cam / f"{vid}-{sid}-{tag}.jpg"
                if f.is_file():
                    frames.append(f"camera/{f.name}")
                    break
    return {"ref": ev, "frames": frames}


def _why(g, prev, s, side) -> str:
    bits = []
    if prev is not None:
        st = bk.size_step(prev["size"], s["size"])
        if st is None:
            bits.append(f"{prev['size']}→{s['size']}")
        else:
            k = str(abs(st)) if abs(st) < 3 else "3+"
            share = (g.get("step_share") or {}).get(k)
            word = "same size" if st == 0 else f"{abs(st)} step {'tighter' if st < 0 else 'looser'}"
            bits.append(f"{prev['size']}→{s['size']}, {word}" + (f" ({share * 100:.0f} % of reference cuts)" if share else ""))
    else:
        bits.append(f"opens {s['size']}")
    bits.append(s["framing"])
    if side in ("A", "B"):
        bits.append(f"side {side} of the line")
    if s["needs_plate"]:
        bits.append("new plate")
    return ", ".join(bits)


def suggest(d: Path, style: str = None, scenes=None, keep_chosen: bool = True) -> dict:
    d = Path(d)
    doc = _film(d)
    shots = doc.get("shots") or []
    try:
        b = bk.load(d, shots)
    except bk.BlockingError as e:
        raise AnglesError(str(e))
    if b is None:
        raise AnglesError(f"no blocking.json: write the top view of each set first (specs/043 contracts/blocking.md)")
    slug, g = load_grammar(d, doc, style)
    if not g:
        raise AnglesError(f"my-styles/{slug or '<style>'} has no grammar.json: "
                          f"sh bin/studio learn grammar <set> --write {slug or '<style>'}")
    plan = doc.get("shot_plan") or {}
    out = {"version": 1, "made_at": now(), "style": slug, "shots": {}, "scenes": {}}
    old = {}
    try:
        old = json.loads((d / "angles" / "options.json").read_text(encoding="utf-8")).get("shots") or {}
    except (OSError, ValueError):
        pass
    for sc in b.scenes:
        if scenes and sc.get("id") not in scenes:
            continue
        ss = list(sc.get("shots") or [])
        if not ss:
            continue
        can = bool(b.sets[sc["set"]].get("can_render"))
        states = [candidates(b, sc, s, can) for s in ss]
        empty = [s for s, st in zip(ss, states) if not st]
        if empty:
            raise AnglesError(f"no camera shows who {', '.join(empty)} must frame: check frame/intent and the cast in blocking.json")
        fixed = {}
        for s in ss:
            a = (plan.get(s) or {}).get("angle") or {}
            if keep_chosen and a.get("by") == "owner" and a.get("view"):
                fixed[s] = (a["view"], a.get("size"))
        path, fwd, bwd = _viterbi(b, sc, ss, states, g, shots[-1] if shots else None, fixed)
        if path is None:
            raise AnglesError(f"scene {sc.get('id')}: no sequence passes the cut rules with these cameras "
                              "(add plates, or let the set render new ones: can_render)")
        for i, s in enumerate(ss):
            star = states[i][path[i]]
            prev = states[i - 1][path[i - 1]] if i else None
            ranked = sorted(range(len(states[i])), key=lambda y: fwd[i][y] + bwd[i][y])
            picks = [path[i]]
            for y in ranked:
                if len(picks) >= 3 or fwd[i][y] + bwd[i][y] == math.inf:
                    break
                o = states[i][y]
                if all(o["size"] != states[i][p]["size"] or bk.angle_between(o["v"], states[i][p]["v"]) >= JUMP_DEG
                       for p in picks):
                    picks.append(y)
            opts = []
            line = b.line(sc, s)
            for n_, y in enumerate(picks, 1):
                o = states[i][y]
                side = b.side(o["v"], line)
                opts.append({"n": n_, "star": n_ == 1, "view": o["view"], "size": o["size"], "height": o["height"],
                             "framing": o["framing"], "people": o["people"], "start_scale": o["scale"],
                             "needs_plate": o["needs_plate"] and not (b.views(sc["set"]).get(o["view"]) or bk.View("x", (0, 0, 1), (0, 1, 1), 30)).plate,
                             "side": side, **o["v"].as_dict(),
                             "evidence": _evidence(d, slug, g, prev if n_ == 1 else None, o) if n_ == 1 or prev is None
                             else _evidence(d, slug, g, prev, o),
                             "why": _why(g, prev, o, side), "cost": round(fwd[i][y] + bwd[i][y], 3)})
                opts[-1].pop("plate", None)
            row = {"scene": sc.get("id"), "options": opts}
            prev_choice = (old.get(s) or {})
            if prev_choice.get("chosen") and s in fixed:
                row["chosen"], row["by"] = prev_choice["chosen"], prev_choice.get("by")
            out["shots"][s] = row
        out["scenes"][sc.get("id")] = {"set": sc["set"], "shots": ss}
    (d / "angles").mkdir(exist_ok=True)
    tmp = d / "angles" / "options.json.tmp"
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(d / "angles" / "options.json")
    return out


def choose(d: Path, shot: str, n: int, by: str = "claude") -> dict:
    """FR-012: write the option into shot_plan.<S>.angle (+ size) and its view and frame into blocking.json."""
    import os
    d = Path(d)
    if by == "owner" and os.environ.get("STUDIO_JOB"):
        raise AnglesError("inside a job only --by claude (the owner chooses on the Camera page)")
    try:
        opts = json.loads((d / "angles" / "options.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise AnglesError(f"no angles/options.json: sh bin/studio angles suggest {d.name}")
    row = (opts.get("shots") or {}).get(shot)
    if not row:
        raise AnglesError(f"{shot} has no options (not in a scene of blocking.json)")
    o = next((x for x in row["options"] if x["n"] == n), None)
    if not o:
        raise AnglesError(f"{shot} has no option {n}")
    fp = d / "film.json"
    doc = json.loads(fp.read_text(encoding="utf-8"))
    pl = doc.setdefault("shot_plan", {}).setdefault(shot, {})
    pl["angle"] = {"view": o["view"], "size": o["size"], "height": o["height"], "framing": o["framing"], "option": n,
                   "start_scale": o.get("start_scale", 1.0), "by": by}
    pl["size"] = o["size"]
    pl["cam_height"] = o["height"]
    fp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    bp = bk.path(d)
    blk = json.loads(bp.read_text(encoding="utf-8"))
    sc = next(s for s in blk["scenes"] if shot in (s.get("shots") or []))
    views = blk["sets"][sc["set"]].setdefault("views", {})
    if o["view"] not in views:
        views[o["view"]] = {"frm": o["frm"], "look": o["look"], "lens": o["lens"]}
    r = blk.setdefault("shots", {}).setdefault(shot, {})
    if "intent" not in r and r.get("frame"):
        r["intent"] = r["frame"]
    r["view"], r["frame"] = o["view"], o["people"]
    bp.write_text(json.dumps(blk, ensure_ascii=False, indent=1), encoding="utf-8")
    row["chosen"], row["by"] = n, by
    (d / "angles" / "options.json").write_text(json.dumps(opts, ensure_ascii=False, indent=1), encoding="utf-8")
    return pl["angle"]
