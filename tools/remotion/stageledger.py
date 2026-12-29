"""What a cut must keep (specs/086 FR-004): the state at the first and the last frame of every stage scene, taken from the
solved frames, and the faults between two scenes that follow each other. What changes on purpose is said once in
episode/stage/ledger.json, by cut, with a reason:

  {"S3>S4": {"why": "an hour later", "time": true, "move": ["gran"], "prop": ["jar"], "hold": ["lead"], "heading": ["lead"], "side": true}}

time: another hour (it also frees where people are and what they hold) · move: this person has gone somewhere else ·
prop: this thing was put away, came or changed · hold: took or let go between the scenes · heading: turned back · side: the
camera crosses the line on purpose. A thing keeps its state until a scene says another one."""
import json
import math
from pathlib import Path

from filmcheck import blocking as bk

KEYS = {"why": str, "time": bool, "move": list, "prop": list, "hold": list, "heading": list, "side": bool}
NEAR = .3                                                    # metres somebody may stand elsewhere after a cut
JUMP_DEG, JUMP_SIZE = 30.0, 1.25
FIX = {
    "cut_hold": "let {who} hold {x} on both sides of the cut, or say in episode/stage/ledger.json: \"{cut}\": {{\"hold\": [\"{who}\"], \"why\": …}}",
    "cut_place": "start {who} where the scene before ends, let them walk over the cut, or ledger.json: \"{cut}\": {{\"move\": [\"{who}\"], \"why\": …}}",
    "cut_time": "give both scenes the same time and variant, or ledger.json: \"{cut}\": {{\"time\": true, \"why\": …}}",
    "cut_twice": "nobody is in two places: show them leave, or ledger.json: \"{cut}\": {{\"move\": [\"{who}\"], \"why\": …}}",
    "cut_heading": "let {who} go the same way over the picture, or ledger.json: \"{cut}\": {{\"heading\": [\"{who}\"], \"why\": …}}",
    "cut_prop": "keep {x} as it was, or ledger.json: \"{cut}\": {{\"prop\": [\"{x}\"], \"why\": …}}",
    "cut_180": "keep the camera on the same side of the line between {who}, or ledger.json: \"{cut}\": {{\"side\": true, \"why\": …}}",
    "cut_jump": "move the camera 30° round, or change the size by a quarter and more",
}


class LedgerError(Exception):
    pass


def load(d: Path) -> dict:
    p = Path(d) / "episode" / "stage" / "ledger.json"
    if not p.is_file():
        return {}
    try:
        x = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise LedgerError(f"episode/stage/ledger.json is not JSON: {e}") from None
    for cut, v in x.items() if isinstance(x, dict) else [("the file", None)]:
        if not isinstance(v, dict) or cut.count(">") != 1:
            raise LedgerError(f"episode/stage/ledger.json: {cut}: write \"S3>S4\": {{\"why\": …, …}}")
        for k, y in v.items():
            if k not in KEYS or not isinstance(y, KEYS[k]):
                raise LedgerError(f"episode/stage/ledger.json: {cut}: “{k}” is not one of {', '.join(f'{a} ({t.__name__})' for a, t in KEYS.items())}")
        if not str(v.get("why", "")).strip():
            raise LedgerError(f"episode/stage/ledger.json: {cut}: say why")
    return x


def _speed(rows, n, end, fps) -> tuple:
    """Metres a second of somebody at the start (end 0) or the end (end −1) of a scene, as a floor vector."""
    k = rows[-12:] if end else rows[:12]
    k = [r["figs"][n]["pos"] for r in k if n in r["figs"]]
    if len(k) < 2:
        return 0.0, 0.0
    t = (len(k) - 1) / fps
    return (k[-1][0] - k[0][0]) / t, (k[-1][1] - k[0][1]) / t


def state(sc: dict, first: int, end: int) -> dict:
    """One end of a scene: end 0 = its first frame in the film, −1 = its last."""
    rows = [r for r in sc["rows"] if r["i"] >= first]
    r = rows[end]
    c = r["cam"]
    v = bk.View("cam", c["pos"], c["look"], c["lens"])
    seen, who = {}, {}
    for n, f in r["figs"].items():
        p = [v.project(q) for q in (f["world"]["head"], f["world"]["hip"])]
        seen[n] = any(q and 0 < q[0] < 1920 and 0 < q[1] < 1080 for q in p) and v.depth(f["world"]["head"]) > .2
        sp = _speed(rows, n, end, sc["fps"])
        who[n] = {"pos": f["pos"], "speed": sp, "go": math.hypot(*sp) > .35, "way": v.screen_side(sp) if math.hypot(*sp) > .35 else 0,
                  "heading": f["heading"], "yaw": f["yaw"], "holds": sorted({h["prop"] for h in f["holds"].values()} | {x for x, p in r["props"].items() if p.get("by") == n}),
                  "size": bk.View.person(v, f["pos"], 1.7 * f["sc"])}
    return {"place": sc["place"], "variant": sc["variant"], "time": sc["time"], "who": who, "seen": seen, "view": v,
            "props": {x: {k: p.get(k) for k in ("at", "state", "by", "on")} for x, p in r["props"].items()}}


def _in_sight(st: dict, at, box=.08) -> bool:
    q = st["view"].project((at[0], at[1], at[2] + box))
    return bool(q) and 60 < q[0] < 1860 and 60 < q[1] < 1020 and st["view"].depth(at) > .2


def cut(a: dict, b: dict, ok: dict, was: dict) -> list:
    """[(rule, what, who, thing)] between two ends. was: the state every thing had when last said."""
    out, say = [], lambda rule, what, who="", x="": out.append((rule, what, who, x))
    later, same = bool(ok.get("time")), a["place"] == b["place"]
    if not later and ((a["time"] and b["time"] and a["time"] != b["time"]) or (same and a["variant"] != b["variant"])):
        h = lambda s: s["time"] or s["variant"] or "?"  # noqa: E731
        say("cut_time", f"it is {h(a)} before the cut and {h(b)} after it" if h(a) != h(b) else f"the light of {a['place']} changes over the cut")
        later = True                                          # one fault, not ten that follow from it
    both = [n for n in a["who"] if n in b["who"]]
    for n in both:
        p, q = a["who"][n], b["who"][n]
        gone = n in ok.get("move", ()) or later
        if p["holds"] != q["holds"] and not gone and n not in ok.get("hold", ()):
            lost, new = [x for x in p["holds"] if x not in q["holds"]], [x for x in q["holds"] if x not in p["holds"]]
            for x in lost + new:
                if x in ok.get("prop", ()):
                    continue
                say("cut_hold", f"{n} holds {x} before the cut and not after it" if x in lost else f"{n} holds {x} after the cut and not before it", n, x)
        if not same and not gone and not p["go"]:
            say("cut_twice", f"{n} is in {a['place']} and at once in {b['place']}", n)
        if same and not gone and math.dist(p["pos"][:2], q["pos"][:2]) > (1.2 if p["go"] and q["go"] else NEAR):
            say("cut_place", f"{n} stands {math.dist(p['pos'][:2], q['pos'][:2]):.1f} m from where the scene before left them", n)
        if p["go"] and q["go"] and a["seen"][n] and p["way"] * q["way"] < 0 and min(abs(p["way"]), abs(q["way"])) > .35 and not later and n not in ok.get("heading", ()):
            say("cut_heading", f"{n} goes to the {'right' if p['way'] > 0 else 'left'} before the cut and to the {'right' if q['way'] > 0 else 'left'} after it", n)
    for x, q in b["props"].items():
        if x in ok.get("prop", ()):
            continue
        p, before = a["props"].get(x), (a["props"].get(x) or {}).get("state") or was.get(x)
        if q["state"] and before and q["state"] != before and not later:
            say("cut_prop", f"{x} is “{before}” before the cut and “{q['state']}” after it", x=x)
        elif not p and same and not later and not q["by"] and _in_sight(a, q["at"]):
            say("cut_prop", f"{x} is there after the cut, but not before it", x=x)
        elif p and same and not later and not (p["by"] or q["by"]) and math.dist(p["at"], q["at"]) > .1:
            say("cut_prop", f"{x} stands {math.dist(p['at'], q['at']) * 100:.0f} cm from where it was", x=x)
    for x, p in a["props"].items():
        if x not in b["props"] and x not in ok.get("prop", ()) and same and not later and not p["by"] and _in_sight(b, p["at"]):
            say("cut_prop", f"{x} is gone after the cut", x=x)
    if same and not later:
        va, vb = a["view"], b["view"]
        pair = sorted(n for n in both if a["seen"][n] and b["seen"][n])
        if len(pair) >= 2 and not ok.get("side"):
            m, n = pair[:2]
            side = lambda s: bk.cross2(bk.sub(s["who"][n]["pos"][:2], s["who"][m]["pos"][:2]), bk.sub(s["view"].frm[:2], s["who"][m]["pos"][:2])) / max(.3, math.dist(s["who"][n]["pos"][:2], s["who"][m]["pos"][:2]))  # noqa: E731
            p, q = side(a), side(b)
            if p * q < 0 and min(abs(p), abs(q)) > .15:
                say("cut_180", f"the camera jumps over the line between {m} and {n}: left and right change", f"{m} and {n}")
        see = lambda s: {n for n in s["who"] if s["seen"][n]}  # noqa: E731
        if see(a) and see(a) == see(b):
            n = max(see(a), key=lambda k: (a["who"][k]["size"] or {}).get("px", 0))
            p, q = [(s["who"][n]["size"] or {}).get("px", 0) for s in (a, b)]
            if p and q and max(p, q) / min(p, q) < JUMP_SIZE and bk.angle_between(va, vb) < JUMP_DEG and abs(va.pitch - vb.pitch) < 20:
                say("cut_jump", f"{bk.angle_between(va, vb):.0f}° and nearly the same size: the picture jumps", n)
    return out


def film(doc: dict, rs: list, got: dict) -> list:
    import film as F
    import stagecheck
    try:
        book = load(doc["dir"])
    except LedgerError as e:
        raise F.RmError("bad", str(e)) from None
    first = {r["shot"]: r["first"] for r in rs}
    seq, out, was = [], [], {}
    for s in doc["timeline"]["segments"]:
        if not seq or seq[-1] != s["shot"]:
            seq.append(s["shot"])
    cuts = {f"{a}>{b}" for a, b in zip(seq, seq[1:])}
    if not (set(seq) - set(got)):
        for c in book:
            if c not in cuts:
                raise F.RmError("bad", f"episode/stage/ledger.json: there is no cut {c} (there: {', '.join(sorted(cuts)[:12])})")
    for a, b in zip([None] + seq, seq):
        if b not in got:
            continue
        B = state(got[b], first[b], 0)
        if a in got:
            for rule, what, who, x in cut(state(got[a], first[a], -1), B, book.get(f"{a}>{b}", {}), was):
                out.append(stagecheck.fault(rule, b, first[b] / doc["fps"], [first[b], first[b]], f"{a} → {b}: {what}",
                                            fix=FIX[rule].format(who=who, x=x, cut=f"{a}>{b}")))
        for st in (B, state(got[b], first[b], -1)):
            was.update({x: p["state"] for x, p in st["props"].items() if p["state"]})
    return out
