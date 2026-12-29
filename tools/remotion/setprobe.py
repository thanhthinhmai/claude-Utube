"""A look at the sets of the stage scenes before any scene is drawn (specs/089 US2): Blender draws each place, small and without
figures, through a few of the cameras its scenes use (blender/sets/probe.py), and these rules read the pictures.

set_sky    in a room, sky stands above the walls: no ceiling, or walls too low       blocks
set_dark   nothing can be made out; at night the limit is lower                      blocks
set_burnt  large parts are plain white                                              blocks
set_bare   one large empty surface                                                  a reminder

out/stage/probe.json  {"<place>[.<variant>]": {"key", "at", "cams": [cam looked at or left out], "views": [{"shot", "t", "cam", "picture", numbers}]}}
A set is looked at again when its script changed, or when a scene has a camera that is not near one already looked at."""
import json
import math
import re
import shutil
import time
from pathlib import Path

import stageshots as S
from blender import drawclient, safeset, views

VERSION = 1
CAMS, GRID, LONG, SAMPLES = 6, 64, 320, 8                      # cameras of a set in one run; rays across; the picture's longer side
NEAR_M, NEAR_DEG, NEAR_LENS = .6, 12, 1.25                    # cameras closer than this show the same thing
NIGHT = {"night", "evening", "late", "dusk", "dark", "midnight", "dem", "toi", "khuya"}
_TIME = re.compile(r"""\btime:\s*['"]([^'"]+)['"]""")
ROOM_AROUND = .5                                              # so much of the horizon is walls (a set often lacks the one behind us)
SKY, DARK, DARK_NIGHT, BARE = .01, 90, 50, .45                # measured 2026-12-29 on the sets of "Bánh cô Ba" (day 106–194, evening 82–118)
WHITE, BRIGHT, BRIGHT_OUT = .45, 205, 248                     # and on the same kitchens 2 and 3 stops darker, 1.5 and 2.5 stops brighter


def name_of(row: dict) -> str:
    return row["place"] + (f".{row['variant']}" if row["variant"] else "")


def is_night(rows: list) -> bool:
    """By the words of the place, its variant and the time its scenes say."""
    said = [rows[0]["place"], rows[0]["variant"] or "", *(t for r in rows for t in _TIME.findall(r["file"].read_text(encoding="utf-8"))[:1])]
    return any(NIGHT & set(re.split(r"[\W_]+", w.lower())) for w in said)


def path(doc: dict) -> Path:
    return S.out_dir(doc) / "probe.json"


def load(doc: dict) -> dict:
    try:
        x = json.loads(path(doc).read_text(encoding="utf-8"))
        return x if isinstance(x, dict) else {}
    except (OSError, ValueError):
        return {}


def key_of(row: dict, size: list) -> str:
    return S._sha(VERSION, row["set"], row["variant"], json.dumps(row["at"]["light"], sort_keys=True), size,
                  *((views.KIT / n).read_bytes() for n in (*S.BLENDER_KIT, "probe.py")))


def small(size: list) -> list:
    return [2 * round(v * LONG / max(size) / 2) for v in size]


# ---------------------------------------------------------------- which cameras
def apart(a: dict, b: dict) -> float:
    """How different two cameras are; from 1 on they show different things."""
    d = [[q - p for p, q in zip(c["pos"], c["look"])] for c in (a, b)]
    n = [math.hypot(*x) or 1 for x in d]
    turn = math.degrees(math.acos(max(-1, min(1, sum(p * q for p, q in zip(*d)) / n[0] / n[1]))))
    return math.dist(a["pos"], b["pos"]) / NEAR_M + turn / NEAR_DEG + abs(math.log(a["lens"] / b["lens"])) / math.log(NEAR_LENS)


def cams(row: dict, sc: dict) -> list:
    """The first, middle and last camera of a scene, with what stands where then."""
    a, b, out = row["first"], row["last"], []
    for i in sorted({a, (a + b) // 2, b}):
        r = sc["rows"][i]
        out.append({"shot": row["shot"], "pos": r["cam"]["pos"], "look": r["cam"]["look"], "lens": r["cam"]["lens"], "t": r["t"],
                    "props": [[k, *p["at"], p["tip"], p["turn"]] for k, p in r["props"].items() if p]})
    return out


def pick(all_: list, n: int = CAMS) -> list:
    """At most n of them, each time the one most unlike those taken."""
    out = all_[:1]
    while len(out) < n:
        far, c = max(((min(apart(c, o) for o in out), -i) for i, c in enumerate(all_)), default=(0, 0))
        if far < 1:
            break
        out.append(all_[-c])
    return out


# ---------------------------------------------------------------- Blender
def draw(s: dict, film: str, root: Path, items: list, size: list, say=print, progress=None, on_wait=None) -> None:
    """items: [{"id", "key", "place", "variant", "light", "script", "cams"}] → <root>/out/<key>/0.png … and rays.json."""
    run = root / "run"

    def part(tick):
        views.room(s, 1)
        shutil.rmtree(run, ignore_errors=True)
        (run / "sets").mkdir(parents=True)
        (run / "scripts").mkdir()
        for k in (*S.BLENDER_KIT, "probe.py"):
            shutil.copyfile(views.KIT / k, run / "sets" / k)
        for x in items:
            safeset.guard(x["script"], x["place"], film)
            (run / "scripts" / f"{x['place']}.py").write_text(x["script"], encoding="utf-8")
            shutil.rmtree(root / "out" / x["key"], ignore_errors=True)
        w, h = size
        (run / "request.json").write_text(json.dumps({"root": "..", "size": size, "samples": SAMPLES, "grid": [round(GRID * v / max(w, h)) for v in size], "probes": [
            {"id": x["id"], "key": x["key"], "set": x["place"], "variant": x["variant"], "light": {k: v for k, v in x["light"].items() if k != "tint"}, "cams": x["cams"]}
            for x in items]}), encoding="utf-8")

        def step(p):
            if progress:
                progress(p)
            tick()
        views.launch(s, run, "probe.py", [{"id": x["id"], "frames": len(x["cams"])} for x in items], progress=step)
    views.turns(film, lambda tick: views.once_more(lambda again: part(tick), say), say, on_wait)


# ---------------------------------------------------------------- the numbers
def measure(png: Path, ray: dict) -> dict:
    """What one picture and its rays say, as shares of the picture and light from 0 to 255."""
    import cv2
    import numpy as np
    im = cv2.imread(str(png), cv2.IMREAD_COLOR)
    if im is None:
        raise S.F.RmError("check", f"Blender did not write {png.name} of a set")
    h, w = im.shape[:2]
    sky = np.array([[c == "1" for c in r] for r in ray["sky"]], np.uint8)
    n, lab = cv2.connectedComponents(sky, connectivity=4)
    top = np.isin(lab, [v for v in set(lab[0].tolist()) if v]) if n > 1 else np.zeros_like(lab, bool)
    big = cv2.resize(sky, (w, h), interpolation=cv2.INTER_NEAREST) > 0
    y = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    own = y[~big] if (~big).any() else y.ravel()               # the set itself, without the sky
    white = (im.min(axis=2) >= 252) & ~big
    f = cv2.GaussianBlur(y, (0, 0), 1.2).astype(np.float32)
    edge = np.hypot(cv2.Sobel(f, cv2.CV_32F, 1, 0), cv2.Sobel(f, cv2.CV_32F, 0, 1))
    _, _, st, _ = cv2.connectedComponentsWithStats(((edge < 6) & ~big).astype(np.uint8), connectivity=4)
    around = ray["around"]
    r = lambda v: round(float(v), 4)  # noqa: E731
    return {"room": r(sum(v is not None for v in around) / len(around)), "roof": ray["up"], "sky": r(sky.mean()), "sky_top": r(top.mean()),
            "light": r(np.median(own)), "high": r(np.percentile(own, 95)), "white": r(white.mean()), "bare": r(st[1:, 4].max() / y.size if len(st) > 1 else 0)}


def faults(v: dict, night: bool, room: bool) -> list:
    """[(rule, severity, what, fix)] of one view. room: a place lit by a lamp (LIGHT kind), not by the sun."""
    out, pc = [], lambda x: f"{100 * x:.0f} %"
    if room and v["room"] >= ROOM_AROUND and v["sky_top"] >= SKY:
        out.append(("set_sky", "block", f"sky shows above the walls ({pc(v['sky_top'])} of the picture)", "raise the walls or put a ceiling over the room"))
    if v["light"] < (DARK_NIGHT if night else DARK):
        out.append(("set_dark", "block", f"too dark, half of it is under {v['light']:.0f} of 255", "add a lamp or raise k.exposure"))
    if v["white"] >= WHITE or v["light"] >= (BRIGHT if room else BRIGHT_OUT):
        out.append(("set_burnt", "block", f"washed out, half of it is over {v['light']:.0f} of 255 and {pc(v['white'])} is plain white", "turn the lamps down or lower k.exposure"))
    if room and v["bare"] >= BARE:
        out.append(("set_bare", "warn", f"one empty surface fills {pc(v['bare'])} of the picture", "hang or stand something there"))
    return out


# ---------------------------------------------------------------- the film's sets
def look(doc: dict, rs: list, s, work: Path, say=print) -> list:
    """Look at the sets of these scenes (rows of stageshots, solved into out/stage), only where nothing was looked at yet. s None:
    a job of the app, its core draws. Returns the faults as stagecheck does; "ref" is the place."""
    from filmcheck import tiers
    size, was, groups = small(views.frame_size(doc)), load(doc), {}
    for r in rs:
        groups.setdefault(name_of(r), []).append(r)
    todo, now = [], {}
    for name, g in groups.items():
        key = key_of(g[0], size)
        x = was.get(name) if (was.get(name) or {}).get("key") == key else {"key": key, "cams": [], "views": []}
        now[name], x["want"] = x, [c for r in g for c in cams(r, S.scene(S.out_dir(doc), r["shot"]))]
        x["said"] = lambda v, a=(is_night(g), g[0]["at"]["light"].get("kind", "SUN") != "SUN"): faults(v, *a)
        x["bad"] = [v["cam"] for v in x["views"] if any(f[1] == "block" for f in x["said"](v))]
        # a camera moved a little to get away from a fault is looked at again, one near a good view is not
        new = [c for c in x["want"] if not any(apart(c, o) < (.05 if o in x["bad"] else 1) for o in x["cams"])]
        if new:
            todo.append({"id": f"{name}/probe", "name": name, "key": key, "place": g[0]["place"], "variant": g[0]["variant"], "light": g[0]["at"]["light"],
                         "script": g[0]["at"]["script"], "cams": pick(new), "new": new})
    if todo:
        t0 = time.time()
        say(f"  looking at {len(todo)} sets before anything is drawn: {', '.join(x['name'] for x in todo)}")
        _draw(doc, s, work, todo, size, say, now)
        path(doc).parent.mkdir(parents=True, exist_ok=True)
        views._write_json(path(doc), {**was, **{n: {k: x[k] for k in ("key", "at", "cams", "views") if k in x} for n, x in now.items()}})
        say(f"  looked at them in {time.time() - t0:.0f} s, pictures in {(S.out_dir(doc) / 'probe').relative_to(doc['dir'])}/")
    issues = []
    for name, x in now.items():
        found = {}
        for v in x["views"]:
            shots = list(dict.fromkeys(c["shot"] for c in x["want"] if apart(c, v["cam"]) < (.05 if v["cam"] in x["bad"] else 1) or c["shot"] == v["shot"] and apart(c, v["cam"]) < .05))
            for rule, sev, what, fix in x["said"](v) if shots else []:
                found.setdefault(rule, []).append((shots, v, sev, what, fix))
        for rule, f in found.items():
            shots = list(dict.fromkeys(q for x_ in f for q in x_[0]))
            _, v, sev, what, fix = f[0]
            issues.append({"rule": rule, "severity": sev, "ref": groups[name][0]["place"], "t": v["t"], "frames": [0, 0],
                           "what": f"{name}: {what}, seen in {', '.join(shots[:8])}{' …' if len(shots) > 8 else ''} ({v['picture']})", "fix": fix})
    return tiers.apply_exceptions(issues, tiers.load_exceptions(doc["dir"]))


def _draw(doc, s, work, todo, size, say, now) -> None:
    if s is None:
        rid, root = drawclient.draw(doc, "probe", [{"id": x["id"], "place": x["place"], "variant": x["variant"], "key": x["key"], "frames": len(x["cams"]),
                                                    "data": {"cams": [{k: v for k, v in c.items() if k != "shot"} for c in x["cams"]]}} for x in todo], size, "full", say)
    else:
        rid, root = None, work / "probe"
        draw(s, doc["dir"].name, root, todo, size, say)
    pics = S.out_dir(doc) / "probe"
    pics.mkdir(parents=True, exist_ok=True)
    for x in todo:
        rec, out = now[x["name"]], root / "out" / x["key"]
        rays = json.loads((out / "rays.json").read_text(encoding="utf-8"))
        if not rec["views"]:
            for p in pics.glob(f"{x['name']}-*.png"):
                p.unlink()
        for n, (c, ray) in enumerate(zip(x["cams"], rays)):
            to = pics / f"{x['name']}-{len(rec['views']) + 1}.png"
            shutil.copyfile(out / f"{n}.png", to)
            rec["views"].append({"shot": c["shot"], "t": c["t"], "cam": {k: c[k] for k in ("pos", "look", "lens")}, "picture": to.name, **measure(to, ray)})
        rec["cams"] += [{k: c[k] for k in ("pos", "look", "lens")} for c in x["new"]]
        rec["at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        shutil.rmtree(out, ignore_errors=True)
    if rid:
        drawclient.taken(rid)


def report(issues: list, say) -> None:
    for i in issues:
        mark = "·" if i.get("excepted") else "!" if i["severity"] == "warn" else "✗"
        say(f"  {mark} {i['ref']} {i['rule']}: {i['what']}" + (f"  (excepted: {i['excepted']['reason']})" if i.get("excepted") else f". {i['fix'][:1].upper() + i['fix'][1:]}"))


def blocking(issues: list) -> list:
    return [i for i in issues if i["severity"] == "block" and not i.get("excepted")]
