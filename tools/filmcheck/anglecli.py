"""sh bin/studio angles … (specs/043 contracts/cli.md): top-view map, placement, suggest, choose, show, plates, board.

Exit codes: 0 done · 1 not done (issues) · 2 bad input (no blocking.json, no grammar, not an AE film) · 3 no Blender."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _out(a, data, lines):
    if getattr(a, "json", False):
        print(json.dumps(data, ensure_ascii=False))
    else:
        print("\n".join(lines))


def add_parser(sub) -> None:
    an = sub.add_parser("angles", help="shot angles by the reference cutting grammar (specs/043)").add_subparsers(
        dest="cmd", required=True)
    s = an.add_parser("map", help="check blocking.json and draw the top view of each scene")
    s.add_argument("film"); s.add_argument("--scene"); s.add_argument("--json", action="store_true")
    s = an.add_parser("place", help="feet x, y and rig scale of each person in a shot (for the jsx)")
    s.add_argument("film"); s.add_argument("shot", nargs="?"); s.add_argument("--write", action="store_true",
                                                                            help="write ae/data/place.json for every shot")
    s.add_argument("--json", action="store_true")
    s = an.add_parser("suggest", help="size + angle + camera per shot, chosen per scene as a sequence")
    s.add_argument("film"); s.add_argument("--style"); s.add_argument("--scenes")
    s.add_argument("--no-keep-chosen", action="store_true"); s.add_argument("--json", action="store_true")
    s = an.add_parser("choose", help="write an option into shot_plan.<S>.angle and blocking.json")
    s.add_argument("film"); s.add_argument("shot", nargs="?"); s.add_argument("n", type=int, nargs="?")
    s.add_argument("--all-star", action="store_true"); s.add_argument("--by", choices=["owner", "claude"], default="claude")
    s.add_argument("--json", action="store_true")
    s = an.add_parser("show", help="the shots: scene, camera, side, size, height, framing, issues")
    s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = an.add_parser("plates", help="render the plates of chosen cameras that have none (Blender)")
    s.add_argument("film"); s.add_argument("--views", help="only these views, comma separated")
    s.add_argument("--json", action="store_true")
    s = an.add_parser("board", help="storyboard per scene: map and the shots in order")
    s.add_argument("film"); s.add_argument("--scene"); s.add_argument("--json", action="store_true")


def _list(text):
    return [x.strip() for x in text.split(",") if x.strip()] if text else None


def _load(d: Path):
    from filmcheck import angles, blocking as bk
    doc = angles._film(d)
    b = bk.load(d, doc.get("shots") or [])
    if b is None:
        raise angles.AnglesError(f"no blocking.json in films/{d.name} (specs/043 contracts/blocking.md)")
    return doc, b


def maps(d: Path, scene=None) -> list:
    """Draw angles/map-<scene>.png for each scene; red cameras are shots with blocking issues at their cut."""
    from filmcheck import anglemap, angles
    doc, b = _load(d)
    try:
        r = angles.check(d)
        bad = {i["shot"] for i in r["issues"] if i["severity"] == "block" and not i.get("excepted")}
    except angles.AnglesError:
        bad = set()
    out = []
    for sc in b.scenes:
        if scene and sc.get("id") != scene:
            continue
        out.append(anglemap.draw_map(b, sc, d / "angles" / f"map-{sc.get('id')}.png", bad))
    return out


def rows(d: Path) -> list:
    """One row per shot: scene, view, side, size, height, framing, issues at the cut into it."""
    from filmcheck import angles, blocking as bk
    doc, b = _load(d)
    plan = doc.get("shot_plan") or {}
    try:
        issues = angles.check(d)["issues"]
    except angles.AnglesError:
        issues = []
    by = {}
    for i in issues:
        by.setdefault(i["shot"], []).append(i)
    out = []
    for s in doc.get("shots") or []:
        sc = b.scene_of.get(s)
        r = b.shot_rows.get(s) or {}
        if not sc or not r.get("view"):
            out.append({"shot": s, "scene": None})
            continue
        v = b.view(sc, r["view"])
        ang = (plan.get(s) or {}).get("angle") or {}
        out.append({"shot": s, "scene": sc.get("id"), "set": sc["set"], "view": r["view"],
                    "side": b.side(v, b.line(sc, s)), "size": b.size(s, plan), "height": v.height,
                    "framing": ang.get("framing") or ("two" if len(r.get("frame") or []) == 2 else
                                                      "single" if len(r.get("frame") or []) == 1 else "group"),
                    "frame": r.get("frame") or [], "plate": bool(v.plate),
                    "issues": [{"rule": i["rule"], "cut": i["cut"], "excepted": bool(i.get("excepted"))}
                               for i in by.get(s, [])]})
    return out


def place_all(d: Path) -> dict:
    from filmcheck import anglemap
    doc, b = _load(d)
    out = {s: anglemap.place(b, s) for s in doc.get("shots") or [] if b.scene_of.get(s)
           and (b.shot_rows.get(s) or {}).get("view")}
    p = d / "ae" / "data" / "place.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def plates(d: Path, views=None) -> list:
    """FR-011: a Blender still per chosen view without a plate; the plate path is written into blocking.json."""
    from filmcheck import blocking as bk
    doc, b = _load(d)
    need = []
    for s in doc.get("shots") or []:
        sc = b.scene_of.get(s)
        r = b.shot_rows.get(s) or {}
        if not sc or not r.get("view"):
            continue
        v = b.view(sc, r["view"])
        if (views and r["view"] not in views) or (v.plate and (d / v.plate).is_file()):
            continue
        if (sc["set"], r["view"]) not in [(x[0], x[1]) for x in need]:
            need.append((sc["set"], r["view"], v))
    if not need:
        return []
    src = d / "angles" / "plates-src"
    shutil.rmtree(src, ignore_errors=True)
    (src / "blender").mkdir(parents=True)
    (src / "ae").mkdir()
    (src / "ae" / "shots.jsx").write_text("// plates\n")
    names, plan = [], {}
    for i, (sid, vname, v) in enumerate(need, 1):
        st = b.sets[sid]
        bl = st.get("blender") or {}
        kw = "".join(f", {k}={json.dumps(val)}" for k, val in bl.items() if k != "set")
        n = f"S{i}"
        names.append(n)
        (src / "blender" / f"{n}.py").write_text(
            f"def shot(k):\n    # plate {vname}\n    k.set({json.dumps(bl.get('set', sid))}{kw})\n"
            f"    k.cam(move=\"static\", lens={v.lens:.1f}, frm={tuple(round(x, 3) for x in v.frm)}, "
            f"look={tuple(round(x, 3) for x in v.look)})\n")
        plan[n] = {"engine": "blender", "set": bl.get("set", sid), "size": "wide", "cam_height": "eye",
                   "lens": "normal", "move": "static"}
    film = {"engine": "ae", "fps": 30, "size": [1920, 1080], "shots": names, "ae_files": ["shots.jsx"],
            "shot_plan": plan}
    (src / "film.json").write_text(json.dumps(film, indent=1))
    (src / "timing.json").write_text(json.dumps({"version": 1, "fps": 30, "frames": {n: 30 for n in names}}))
    cmd = ["sh", str(REPO / "bin" / "studio"), "blender", "build", d.name, *names, "--still", "1", "--dir", str(src)]
    p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
    sys.stdout.write(p.stdout)
    if p.returncode:
        sys.stderr.write(p.stderr)
        raise PlateError(p.returncode, f"blender build failed (exit {p.returncode})")
    if "gpu:" in p.stdout and any(w in p.stdout.split("gpu:")[1].split("\n")[0].lower() for w in ("cpu", "software", "none")):
        raise PlateError(3, "Blender rendered without a GPU: stop and ask the owner (no software renders)")
    bp = bk.path(d)
    blk = json.loads(bp.read_text(encoding="utf-8"))
    done = []
    for n, (sid, vname, v) in zip(names, need):
        f = src / "out" / "blender" / f"{n}-still-0001.png"
        if not f.is_file():
            raise PlateError(1, f"no still for {vname} ({f})")
        dst = d / "ae" / "data" / "plates" / f"{vname}.png"
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dst)
        blk["sets"][sid]["views"][vname]["plate"] = f"ae/data/plates/{vname}.png"
        done.append(str(dst.relative_to(d)))
    bp.write_text(json.dumps(blk, ensure_ascii=False, indent=1), encoding="utf-8")
    return done


class PlateError(Exception):
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def board(d: Path, scene=None) -> list:
    """R10: storyboard per scene, the map on the left and the shots in order (camera stills or grey boxes)."""
    from filmcheck import anglemap, angles
    doc, b = _load(d)
    try:
        r = angles.check(d)
        bad = {i["shot"] for i in r["issues"] if i["severity"] == "block" and not i.get("excepted")}
    except angles.AnglesError:
        bad = set()
    rs = {x["shot"]: x for x in rows(d)}
    out = []
    for sc in b.scenes:
        if scene and sc.get("id") != scene:
            continue
        m = anglemap.draw_map(b, sc, d / "angles" / f"map-{sc.get('id')}.png", bad)
        cells = []
        for s in sc.get("shots") or []:
            x = rs.get(s) or {}
            still = None
            for cand in (d / "angles" / "stills" / f"{s}.jpg", d / "camera" / "stills" / f"{s}-o1.jpg",
                         d / "animatic" / "shots" / f"{s}.jpg"):
                if cand.is_file():
                    still = cand
                    break
            v = b.view(sc, (b.shot_rows.get(s) or {}).get("view")) if x.get("view") else None
            if still is None and v is not None and v.plate and (d / v.plate).is_file():
                still = d / v.plate
            cells.append({"shot": s, "still": still, "bad_cut": s in bad,
                          "label": f"{x.get('size', '?')} · {x.get('height', '?')} · {x.get('framing', '?')} · {x.get('side', '?')}"})
        out.append(anglemap.draw_board(b, sc, cells, d / "angles" / f"board-{sc.get('id')}.jpg", m))
    return out


BOARD_DIRS = ("angles/", "camera/stills/")


def view(d: Path) -> dict:
    """The storyboard of the app (specs/043 US4): per scene the map, the board and the shots in order with the issues
    at the cut into each; boards are drawn again when blocking.json, film.json or timing.json is newer."""
    from filmcheck import angles
    if not (d / "blocking.json").is_file():
        return {"scenes": [], "map_missing": True}
    srcs = [d / n for n in ("blocking.json", "film.json", "timing.json", "camera/options.json") if (d / n).is_file()]
    newest = max(p.stat().st_mtime for p in srcs)
    doc, b = _load(d)
    for sc in b.scenes:
        bp = d / "angles" / f"board-{sc.get('id')}.jpg"
        if not bp.is_file() or bp.stat().st_mtime < newest:
            board(d, sc.get("id"))
    rs = {x["shot"]: x for x in rows(d)}
    out = []
    for sc in b.scenes:
        sid = sc.get("id")
        shots = []
        for s in sc.get("shots") or []:
            x = dict(rs.get(s) or {"shot": s})
            st = next((f"{p}" for p in (f"angles/stills/{s}.jpg", f"camera/stills/{s}-o1.jpg") if (d / p).is_file()), None)
            x["still"] = st
            x["bad_cut"] = any(not i["excepted"] for i in x.get("issues") or []
                               if i["rule"] in ("cut_180", "cut_jump", "eyeline_flip", "travel_flip"))
            shots.append(x)
        out.append({"id": sid, "set": sc["set"], "map": f"angles/map-{sid}.png", "board": f"angles/board-{sid}.jpg",
                    "shots": shots})
    try:
        warn = [i for i in angles.check(d)["issues"] if i["severity"] != "block"]
    except angles.AnglesError:
        warn = []
    return {"scenes": out, "map_missing": False, "warnings": [{"rule": i["rule"], "shot": i.get("shot")} for i in warn]}


def board_file(d: Path, rel: str) -> Path:
    """A file of the storyboard: only under angles/ or camera/stills/ of the film, never outside it."""
    from filmcheck import angles
    if not rel or rel.startswith("/") or "\\" in rel or ".." in rel.split("/") or not rel.startswith(BOARD_DIRS):
        raise angles.AnglesError(f"not a storyboard file: {rel}")
    p = (d / rel).resolve()
    root = d.resolve()
    if root not in p.parents or not p.is_file():
        raise angles.AnglesError(f"not a storyboard file: {rel}")
    return p


def cmd_angles(a) -> int:
    from filmcheck import angles, blocking as bk, tiers
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "map":
            ps = maps(d, a.scene)
            rs = rows(d)
            lines = [f"  {x['shot']}: " + (f"scene {x['scene']} · {x['view']} · side {x['side']} · {x['size']} · "
                                           f"{x['height']} · {', '.join(x['frame'])}" if x.get("scene") else "no view")
                     for x in rs] + [f"✓ map → {p}" for p in ps]
            _out(a, {"maps": [str(p) for p in ps], "shots": rs}, lines)
            return 0
        if a.cmd == "place":
            if a.write or not a.shot:
                r = place_all(d)
                _out(a, r, [f"✓ ae/data/place.json · {len(r)} shot(s)"])
                return 0
            from filmcheck import anglemap
            _, b = _load(d)
            r = anglemap.place(b, a.shot)
            _out(a, r, [f"  {w}: x {e['x']} y {e['y']} scale {e['scale']} flip {e['flip']}"
                        + (" (off frame)" if e.get("off_frame") else "") for w, e in r.items()])
            return 0
        if a.cmd == "suggest":
            o = angles.suggest(d, style=a.style, scenes=_list(a.scenes), keep_chosen=not a.no_keep_chosen)
            lines = []
            for s, r in o["shots"].items():
                for x in r["options"]:
                    lines.append(f"  {s} {'★' if x['star'] else ' '}{x['n']} {x['view']}: {x['size']} · {x['height']} · "
                                 f"{x['framing']} · side {x['side']}" + (" · new plate" if x["needs_plate"] else "")
                                 + (f" — {x['why']}" if x["star"] else ""))
            lines.append(f"✓ angles/options.json · {len(o['shots'])} shot(s) · style {o['style']}")
            _out(a, o, lines)
            return 0
        if a.cmd == "choose":
            if a.all_star:
                opts = json.loads((d / "angles" / "options.json").read_text(encoding="utf-8"))
                done = {s: angles.choose(d, s, 1, by=a.by) for s in opts.get("shots") or {}}
                _out(a, done, [f"✓ {s}: {x['view']} {x['size']}" for s, x in done.items()])
                return 0
            if not a.shot or a.n is None:
                print("✗ usage: angles choose <film> <shot> <n> | --all-star", file=sys.stderr)
                return 2
            x = angles.choose(d, a.shot, a.n, by=a.by)
            _out(a, x, [f"✓ {a.shot}: {x['view']} {x['size']} {x['height']} {x['framing']} (by {x['by']})"])
            return 0
        if a.cmd == "show":
            rs = rows(d)
            lines = [f"  {x['shot']:<5} " + (f"{x['scene']:<3} {x['view']:<28} {x['side']:<3} {x['size']:<5} {x['height']:<5} "
                                            f"{x['framing']:<6} " + " ".join(("·" if i["excepted"] else "✗") + i["rule"]
                                                                              for i in x["issues"])
                                            if x.get("scene") else "-") for x in rs]
            _out(a, {"shots": rs}, lines)
            return 0
        if a.cmd == "plates":
            done = plates(d, _list(a.views))
            _out(a, {"plates": done}, [f"✓ {p}" for p in done] or ["✓ every chosen camera has a plate"])
            return 0
        if a.cmd == "board":
            ps = board(d, a.scene)
            _out(a, {"boards": [str(p) for p in ps]}, [f"✓ board → {p}" for p in ps])
            return 0
    except PlateError as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.code
    except (angles.AnglesError, bk.BlockingError, tiers.TierError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    except FileNotFoundError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    return 2


def cmd_qc_angles(a) -> int:
    """specs/043: every cut against the blocking rules (block the render) and the style's grammar (warnings)."""
    from filmcheck import angles, blocking as bk
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        r = angles.run(d, style=getattr(a, "style", None))
    except (angles.AnglesError, bk.BlockingError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    lines = [angles.issue_line(i) for i in r["issues"]]
    for w in r["warnings"]:
        lines.append(f"  ! {w['rule']}" + (f" {w['shot']}" if w.get("shot") else "")
                     + f": have {json.dumps(w['have'], ensure_ascii=False)}, want {json.dumps(w['want'], ensure_ascii=False)}"
                     + f" — {w['fix']}")
    blk = [i for i in r["issues"] if i["severity"] == "block" and not i.get("excepted")]
    if r["map_missing"]:
        lines.append("  · no blocking.json: grammar only, the render is not blocked")
    lines.append(f"{'✓' if r['pass'] else '✗'} angles: " + ("every cut keeps the line and changes the angle" if r["pass"]
                                                           else f"{len(blk)} cut problem(s)")
                 + f" · {r['measures']['cuts']} cut(s) · style {r['measures'].get('style')}")
    _out(a, r, lines)
    return 0 if r["pass"] else 1


COMMANDS = {("angles", k): cmd_angles for k in ("map", "place", "suggest", "choose", "show", "plates", "board")}
COMMANDS[("qc-angles", "qc-angles")] = cmd_qc_angles
