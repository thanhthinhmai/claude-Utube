"""sh bin/studio remotion new|status|build|render|fix|uses|wi|camcheck|camboard … (specs/044, 065 contracts/cli.md).
Exit: 0 ok · 1 check failed · 2 bad input · 3 software where a GPU is needed · 4 missing deps · 5 waiting for a review point.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))

import blankcheck  # noqa: E402
from blender.config import BlenderError  # noqa: E402
import camcheck as CC  # noqa: E402
import counter  # noqa: E402
import engine  # noqa: E402
import film as F  # noqa: E402
import fixer  # noqa: E402
import longep as L  # noqa: E402
import selfcheck as SC  # noqa: E402
import stage  # noqa: E402
import templates as TPL  # noqa: E402
import uses as U  # noqa: E402

WI = ("voice", "plan", "sfx", "mixcheck", "master", "board", "motiongrid", "stills", "music")


def say(msg: str) -> None:
    print(msg, flush=True)


def load(name: str) -> dict:
    d = F.film_dir(name)
    if not d.is_dir():
        raise F.RmError("bad", f"film folder not found: {d}")
    doc = F.load(d)
    say(f"film: {d}")
    return doc


def camera_data(doc: dict) -> dict:
    """specs/065: out/camera.json (contracts/camera-json.md), made by <Id>CamData, reused while the code is the same."""
    h = F.hashes(doc)
    out = F.out_dir(doc) / "camera.json"
    try:
        data = json.loads(out.read_text(encoding="utf-8"))
        if data.get("film_hash") == h["film_hash"] and data.get("kit_hash") == h["kit_hash"]:
            return data
    except (OSError, ValueError):
        pass
    engine.run(doc, [{"kind": "camdata", "out": str(out)}], comp=engine.comp_id(doc) + "CamData")
    data = json.loads(out.read_text(encoding="utf-8"))
    data = {"film": doc["slug"], "film_hash": h["film_hash"], "kit_hash": h["kit_hash"], **data}
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return data


def cmd_camcheck(a) -> int:
    """specs/065 US2: the 3D camera's rules on the probes and the frame edges; .check/camera.json; exit 0/1/2."""
    doc = load(a.film)
    d = doc["dir"]
    if not CC.has_cam(d):
        raise F.RmError("bad", "this film has no 3D camera (withCam in index.tsx)")
    want = {s for s in (a.shots or "").split(",") if s} or None
    if want:
        F.ranges(doc, want)                                   # unknown shots: exit 2
    data = camera_data(doc)
    frames = [r for r in data.get("frames") or [] if not want or r["shot"] in want]
    issues = CC.check_probes({**data, "frames": frames})
    # the edge rule: first, middle and last frame of each 3D-camera shot, drawn on the key colour (<Id>CamEdge)
    pick = CC.edge_frames(data, want)
    segs = doc["timeline"]["segments"]
    shot_of = lambda f: next((s["shot"] for s in segs if s["a"] <= f < s["b"]), segs[-1]["shot"])  # noqa: E731
    rgb = []
    if pick:
        st = d / ".check" / "camedge"
        shutil.rmtree(st, ignore_errors=True)
        st.mkdir(parents=True)
        engine.run(doc, [{"kind": "still", "frame": f, "out": str(st / f"f{f:05d}.png"), "scale": 0.5} for f in pick],
                   comp=engine.comp_id(doc) + "CamEdge")
        rgb = [(f, CC.read_rgb(st / f"f{f:05d}.png")) for f in pick]
    edge_issues, edge = CC.check_edges(rgb, CC.EDGE_KEY, shot_of)
    issues += edge_issues
    from filmcheck import tiers
    exc = {(e.get("shot"), e.get("rule")): e for e in tiers.load_exceptions(d)}
    for i in issues:
        e = exc.get((i["shot"], i["rule"]))
        i["excepted"] = {"reason": e["reason"], "at": e.get("at")} if e else None
    ok = all(i["excepted"] for i in issues)
    res = {"ok": ok, "film_hash": data.get("film_hash"), "frames_checked": len(frames), "shots": sorted(want) if want else None,
           "rules": issues, "edge": edge}
    (d / ".check").mkdir(exist_ok=True)
    (d / ".check" / "camera.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        for i in issues:
            tag = "~" if i["excepted"] else "✗"
            say(f"{tag} {i['shot']} {i['rule']} {i['detail']} at frame {i['frame']} — {i['fix']}"
                + (f" (excepted: {i['excepted']['reason']})" if i["excepted"] else ""))
        n_sh = len({r["shot"] for r in frames})
        say(f"{'✓' if ok else '✗'} camcheck: {len(frames)} frames in {n_sh} shot(s), {sum(1 for i in issues if not i['excepted'])} problem(s)"
            f"; edge band worst {max(edge.values()) if edge else 0:.1f} %")
    return 0 if ok else 1


def cmd_camboard(a) -> int:
    """specs/065 US3: the camera board (<Id>Cam) on the GPU: out/camboard.mp4, or one PNG per shot at its key frame."""
    doc = load(a.film)
    if not CC.has_cam(doc["dir"]):
        raise F.RmError("bad", "this film has no 3D camera (withCam in index.tsx)")
    out = F.out_dir(doc)
    comp = engine.comp_id(doc) + "Cam"
    t0 = time.time()
    if a.stills:
        info = {s["id"]: s for s in doc["timeline"].get("shots") or []}
        rows = F.ranges(doc, a.stills.split(","))
        st = out / "camboard"
        jobs = [{"kind": "still", "frame": a0 + min(b0 - a0 - 1, (info.get(s) or {}).get("key", (b0 - a0) // 2)),
                 "out": str(st / f"{s}.png"), "scale": a.scale} for s, a0, b0 in rows]
        engine.run(doc, jobs, comp=comp)
        say(f"✓ {len(jobs)} board stills in {st} ({time.time() - t0:.0f} s)")
        return 0
    total = doc["timeline"]["total"]
    f0 = max(0, a.frm or 0)
    f1 = min(total - 1, a.to if a.to is not None else total - 1)
    if f1 < f0:
        raise F.RmError("bad", f"--from {f0} is after --to {f1}")
    dst = Path(a.out).resolve() if a.out else out / "camboard.mp4"   # 076 R10: one clip per camera scene
    dst.parent.mkdir(parents=True, exist_ok=True)
    engine.run(doc, [{"kind": "video", "from": f0, "to": f1, "out": str(dst), "muted": True, "scale": a.scale}], comp=comp)
    say(f"✓ camera board: {dst} ({f1 - f0 + 1} frames, {time.time() - t0:.0f} s)")
    return 0


# ------------------------------------------------------------------ new
def _set_slug(film: Path, slug: str) -> None:
    for f in ("episode/timeline.json", "episode/episode.json", "film.json"):
        p = film / f
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["slug"] = slug
        p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _new_renderer(a) -> dict:
    """specs/083 FR-001/FR-004: --renderer wins; otherwise the machine default. Asking for the fast path on a machine
    that cannot use it stops before the film is made (exit 4)."""
    if a.renderer == "remotion":
        return {"renderer": "remotion", "reason": "asked for", "gpu": None}
    if a.look == "stage":                               # specs/087: in a job of the app its core knows the machine
        from blender import drawclient
        if drawclient.active():
            return {"renderer": "fframes", "reason": None, "gpu": drawclient.status()["gpu"]}
    d = F.default_renderer()
    if a.renderer == "fframes" and d["renderer"] != "fframes":
        raise F.RmError("deps", f"the fast path is not usable here: {d['reason']}")
    return d


def _set_renderer(d: Path, r: dict) -> None:
    p = d / "film.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["renderer"] = r["renderer"]
    p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    if r["renderer"] == "fframes":
        say(f"renderer: fframes (gpu {r.get('gpu') or '?'})")
    else:
        say(f"renderer: remotion ({r.get('reason') or 'default'})")


def cmd_new(a) -> int:
    if not F.SLUG.fullmatch(a.film):
        raise F.RmError("bad", f"bad film name: {a.film!r}")
    d = F.ROOT / "films" / a.film
    if (d / "film.json").is_file():
        raise F.RmError("bad", f"{d} already has a film.json")
    if (d / "episode").exists():
        raise F.RmError("bad", f"{d}/episode already exists")
    try:
        rnd = _new_renderer(a)                          # specs/083: decided before anything is written
    except BlenderError as e:
        raise F.RmError("deps", e.message) from None
    if a.look == "stage":                               # specs/087: flat characters in 3D sets
        if a.template or a.source or a.whatif:
            raise F.RmError("bad", "--look stage has its own starter: not with --template, --from or --whatif")
        if rnd["renderer"] != "fframes":
            raise F.RmError("deps", f"flat characters in 3D sets need the fast path (fframes): {rnd['reason']}")
        d.mkdir(parents=True, exist_ok=True)
        for sub in ("episode", "blender"):
            shutil.copytree(HERE / "template-stage" / sub, d / sub, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(HERE / "template-stage" / "film.json", d / "film.json")
        (d / "public").mkdir(exist_ok=True)
        _set_slug(d, a.film)
        _board_on(d)
        _set_renderer(d, rnd)
        say(f"✓ new Remotion film {a.film}: flat characters in 3D sets (2 scenes, 1 set, 2 people). "
            f"Next: sh bin/studio remotion stage {a.film} --check")
        return 0
    if a.template:                                      # specs/052: a film opened from a template in my-styles/
        if a.source or a.whatif:
            raise F.RmError("bad", "--template takes the method of the template: not with --from or --whatif")
        TPL.new_from(a.film, a.template)
        _board_on(d)
        _set_renderer(d, rnd)
        say(f"✓ new Remotion film {a.film} from template {a.template} (starter shots, the template's parts, look and settings). "
            f"Next: sh bin/studio remotion build {a.film}")
        return 0
    d.mkdir(parents=True, exist_ok=True)
    if not a.source:
        shutil.copytree(HERE / "template" / "episode", d / "episode")
        (d / "public").mkdir(exist_ok=True)
        shutil.copy(HERE / "template" / "film.json", d / "film.json")
        _set_slug(d, a.film)
        if a.whatif:                                    # specs/048: the 8-step What If flow, self-check gate on
            doc = json.loads((d / "film.json").read_text(encoding="utf-8"))
            doc["method"] = "whatif"
            (d / "film.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
        _board_on(d)
        _set_renderer(d, rnd)
        say(f"✓ new Remotion film {a.film} (2 shots{', What If' if a.whatif else ''}). Next: sh bin/studio remotion build {a.film}")
        return 0
    src = Path(a.source).expanduser().resolve()                      # research R12: an episode of an old What If studio
    slug = a.slug or a.film
    ep = src / "src" / "episodes" / slug
    if not (ep / "timeline.json").is_file():
        raise F.RmError("bad", f"no episode {slug} in {src} (looked for {ep}/timeline.json)")
    shutil.copytree(ep, d / "episode", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(src / "public" / slug, d / "public", dirs_exist_ok=True, symlinks=False) if (src / "public" / slug).is_dir() else (d / "public").mkdir(exist_ok=True)
    fps = json.loads((ep / "timeline.json").read_text())["fps"]
    (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": slug, "fps": fps}, indent=1) + "\n")
    _set_renderer(d, rnd)
    old = src / "out" / slug / f"{slug}-raw.mp4"
    if old.is_file():
        (d / "out").mkdir(exist_ok=True)
        shutil.copy2(old, d / "out" / old.name)               # a copy: the delivered final stays untouched (FR-013)
    say(f"✓ {a.film} made from {ep} (the old folder is kept). Next: sh bin/studio remotion build {a.film}")
    return 0


def cmd_renderer(a) -> int:
    """specs/083 contracts/cli.md: show or switch who draws the film's video."""
    d = F.ROOT / "films" / a.film
    doc = F.load(d)
    if a.value:
        r = F.set_renderer(d, a.value)
        if r["redraw"]:
            say(f"✓ {a.film}: renderer {r['was']} → {r['renderer']}. The next render draws the whole video again.")
        else:
            say(f"✓ {a.film}: renderer is already {r['renderer']}")
        return 0
    last = F.last_draw(doc)
    say(f"renderer: {F.renderer(doc)}")
    if last:
        bits = [f"path {last['path']}", f"gpu {last.get('gpu') or '?'}"]
        if last.get("encoder"):
            bits.append(f"encoder {last['encoder']}")
        if last.get("draw_s"):
            bits.append(f"{last['draw_s']} s")
        say("last video: " + " · ".join(bits))
    else:
        say("last video: none yet")
    return 0


# ------------------------------------------------------------------ status
def _changed_kit_shots(doc: dict, rec: dict) -> dict:
    old = rec.get("kit_files") or {}
    now = F.kit_hashes(doc)
    changed = [f for f in now if old.get(f) != now[f]] + [f for f in old if f not in now]
    if not changed or not old:
        return {}
    names = {n for n, f in U.kit_names().items() if f in changed}
    used = U.uses(doc["dir"] / "episode" / "shots.tsx", names) if (doc["dir"] / "episode" / "shots.tsx").is_file() else {}
    return {"files": changed, "shots": {s: n for s, n in used.items() if n}}


def cmd_status(a) -> int:
    if not a.film:
        ok = (HERE / "node_modules" / "@remotion" / "renderer").is_dir()
        ver = "?"
        try:
            ver = json.loads((HERE / "node_modules" / "remotion" / "package.json").read_text())["version"]
        except (OSError, ValueError, KeyError):
            pass
        say(f"node: {shutil.which('node') or 'missing'}")
        say(f"remotion: {ver if ok else 'missing (sh bin/studio deps remotion)'} (pinned {json.loads((HERE / 'package.json').read_text())['dependencies']['remotion']})")
        p = engine.probe()
        say(f"gpu: {'yes' if p.get('mode') == 'gpu' else 'no'} ({p.get('renderer') or p.get('reason')})")
        sfx = stage.data_dir() / "remotion" / "sfx"
        say(f"sound library: {len(list(sfx.glob('*'))) if sfx.is_dir() else 0} clips in {sfx}")
        s = counter.summary()
        say(f"renders this month: {s['renders']} ({s['online']} online, {s['frames']} frames)")
        return 0 if ok else 4
    doc = load(a.film)
    rec = F.build_record(doc)
    raw = F.raw(doc)
    tl = doc["timeline"]
    say(f"shots: {len(tl['segments'])}, frames: {tl['total']} ({tl['total'] / doc['fps']:.1f} s)")
    say(f"video: {raw.name + ' (' + rec.get('kind', '?') + ' ' + rec.get('at', '') + ')' if raw.is_file() else 'not rendered'}")
    if rec:
        h = F.hashes(doc)
        say(f"kit: {'same as the last build' if rec.get('kit_hash') == h['kit_hash'] else 'CHANGED since the last build'}")
        ch = _changed_kit_shots(doc, rec)
        if ch:
            say(f"  kit files changed: {', '.join(ch['files'])}")
            for s, n in ch["shots"].items():
                say(f"  {s} uses {', '.join(n)}")
        shots = fixer.changed_shots(doc)
        say(f"shot code changed: {', '.join(shots) if shots else 'none'}")
    try:
        from filmcheck import points
        st = points.status(doc["dir"])
        waiting = [p for p, v in (st.get("points") or st).items() if isinstance(v, dict) and v.get("state") == "waiting"]
        say(f"review points waiting: {', '.join(waiting) if waiting else 'none'}")
    except Exception:                                          # noqa: BLE001  the film may have no checks yet
        pass
    return 0


# ------------------------------------------------------------------ build
def cmd_build(a) -> int:
    doc = load(a.film)
    engine.typecheck(doc)
    say("types: ok")
    want = [s for s in (a.shots or "").split(",") if s] or F.shots(doc)
    rows = F.ranges(doc, want)
    st = F.out_dir(doc) / ".stills"
    st.mkdir(exist_ok=True)
    br = engine.browser(doc) if not a.cpu else {"browser": "", "gl": "swangle", "renderer": "software"}
    jobs = [{"kind": "still", "frame": (a0 + b0) // 2, "out": str(st / f"{s}.png"), "scale": a.scale} for s, a0, b0 in rows]
    t0 = time.time()
    engine.run(doc, jobs, br)
    rec = F.build_record(doc)
    rec.update({"stills": {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "shots": [s for s, _, _ in rows], **F.hashes(doc)}})
    F.write_record(doc, rec)
    say(f"✓ {len(jobs)} stills in {st} ({time.time() - t0:.0f} s)")
    return 0


def _raw_current(doc: dict) -> bool:
    """The raw video's picture is the film's picture now (last render or fix): qc frames can be cut from it. specs/054:
    the picture keys (kit, shared code, shot list and lengths, each shot's code), not the sound."""
    raw, rec = F.raw(doc), F.build_record(doc)
    if not raw.is_file() or rec.get("kind") not in ("render", "fix") or (rec.get("scale") or 1) != 1:
        return False
    return (rec.get("kit_hash") == F.hashes(doc)["kit_hash"] and rec.get("reuse_key") == F.reuse_key(doc)
            and rec.get("segments_key") == F.segments_key(doc) and rec.get("shot_hashes") == F.shot_hashes(doc))


def cmd_state(a) -> int:
    """specs/050 US4: what qc shots needs to measure only changed shots, one JSON line."""
    doc = F.load(Path(a.film) if os.sep in a.film and Path(a.film).is_dir() else F.film_dir(a.film))
    cur = _raw_current(doc)
    print(json.dumps({"reuse_key": F.reuse_key(doc), "shot_hashes": F.shot_hashes(doc),
                      "mode": "video" if cur else "still",
                      "frames_gen": (F.build_record(doc).get("frames_gen") or 0) if cur else None}))
    return 0


def _from_raw(doc: dict, rows: list, w: int) -> bool:
    """Frames cut from the current raw video (same kit and film as the last render or fix): no drawing needed."""
    raw = F.raw(doc)
    if not _raw_current(doc):
        return False
    fps = doc["timeline"].get("fps") or 30
    for frame, out in rows:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{frame / fps:.4f}", "-i", str(raw), "-frames:v", "1",
                        "-vf", f"scale={w}:-2", "-q:v", "3", out], check=True)
    return True


def cmd_ffcompare(a) -> int:
    """specs/082 US3 (contracts/cli.md): exit 1 below the bar (min 0.97, median 0.98)."""
    import ffcompare
    doc = F.load(F.film_dir(a.film))
    if a.bench:
        try:
            x, y = (int(v) for v in a.bench.split(":"))
        except ValueError:
            raise F.RmError("bad", "--bench takes A:B (first and last frame)")
        if not (0 <= x <= y < doc["timeline"]["total"]):
            raise F.RmError("bad", f"--bench {a.bench}: outside the film (0–{doc['timeline']['total'] - 1})")
        ffcompare.bench(doc, x, y)
        return 0
    at = [int(v) for v in a.at.split(",")] if a.at else None
    return 0 if ffcompare.compare(doc, a.frames, at)["pass"] else 1


def cmd_frames(a) -> int:
    """Frames for qc (tier 2, specs/044 T030): job {frames|motion: [{key, t}], out, w} → the files, one JSON line."""
    doc = F.load(Path(a.film) if os.sep in a.film and Path(a.film).is_dir() else F.film_dir(a.film))
    job = json.loads(Path(a.job).read_text(encoding="utf-8"))
    fps, total = doc["timeline"].get("fps") or 30, doc["timeline"]["total"]
    out, w = Path(job["out"]), int(job.get("w") or 960)
    fr = lambda t: max(0, min(total - 1, int(round(float(t) * fps))))  # noqa: E731
    mids = [dict(f, file=str(out / f"{f['key']}.jpg")) for f in job.get("frames") or []]
    mot = [dict(f, file=str(out / "motion" / f"{f['key']}.jpg")) for f in job.get("motion") or []]
    rows = [(fr(f["t"]), f["file"]) for f in mids + mot]
    blank = {"redrawn": [], "still_blank": []}
    if _from_raw(doc, rows, w):
        mode, renderer = "video", "raw"
    else:
        br = engine.browser(doc)
        still = lambda sub: [{"kind": "still", "frame": n, "out": o, "scale": w / 1920} for n, o in sub]  # noqa: E731
        engine.run(doc, still(rows), br)
        mode, renderer = ("software" if br["renderer"] == "software" else "gpu"), br["renderer"]
        # specs/053: a blank or black drawing is drawn again in a new browser (each engine.run is a new Chrome)
        blank = blankcheck.redraw(rows, lambda sub: engine.run(doc, still(sub), engine.browser(doc)))
    key = {f["file"]: f["key"] for f in mids + mot}
    print(json.dumps({"mode": mode, "renderer": renderer, "frames": mids, "motion": mot,
                      "redrawn": [key[o] for o in blank["redrawn"]], "still_blank": [key[o] for o in blank["still_blank"]]}))
    return 0


# ------------------------------------------------------------------ render / fix
def _board_on(d: Path) -> None:
    """specs/073 FR-012: a new Remotion film has the Board (flipbooks reviewed before any video)."""
    p = Path(d) / "film.json"
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["board"] = True
    p.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


def _board_gate(doc: dict, shots=None) -> None:
    """specs/073 FR-009: with the Board on, video waits for the owner's approval of the current flipbooks.
    specs/075: a film in parts waits only for the parts that hold `shots` (None = the whole film)."""
    try:
        from filmcheck import boardparts, points
        if shots is not None and "board" in points.load(doc["dir"])["on"] and boardparts.declared(doc["dir"]):
            why = boardparts.gate(doc["dir"], list(shots))
        else:
            why = points.gate(doc["dir"], "board")
    except ImportError:
        return
    if why:
        raise F.RmError("review", "the Board is not approved: " + "; ".join(why)
                        + f" (sh bin/studio board status {Path(doc['dir']).name})")


def _gate(doc: dict) -> None:
    try:
        from filmcheck import points
        why = points.gate(doc["dir"], "shots")
    except ImportError:
        return
    if why:
        raise F.RmError("review", "the Shots review point is not approved: " + "; ".join(why))


def cmd_render(a) -> int:
    doc = load(a.film)
    SC.gate(doc)
    _gate(doc)
    _board_gate(doc)
    rec = fixer.render(doc, fresh=a.fresh, scale=a.scale, log=say)
    drawn = rec.get("drawn", "all")                  # specs/050: count only the frames drawn this time
    frames = doc["timeline"]["total"] if drawn == "all" else sum(b - a0 for _, a0, b in F.ranges(doc, drawn)) if drawn else 0
    if frames:
        counter.add(doc["dir"].name, "render", frames)
    if rec.get("black"):
        say(f"! black picture at {', '.join(f'{t:.1f}s' for t in rec['black'])}")
    say(f"✓ {F.raw(doc)} ({doc['timeline']['total']} frames, {rec['renderer']})")
    if not a.no_mix:
        master(doc)
    return 1 if rec.get("black") else 0


def cmd_part(a) -> int:
    """specs/076 US2: the video of one part (its Board approved), with its voice; the previous copy is kept."""
    from filmcheck import boardparts, partvideo, rmcamera
    doc = load(a.film)
    why = rmcamera.gate_shots(doc["dir"], (boardparts.parts(doc["dir"]).get(a.part) or {}).get("shots") or [])
    if why:                                       # specs/076 R10: workflow v2, the part's camera scenes first
        for w in why:
            print(f"✗ {w}", file=sys.stderr)
        return 1
    try:
        r = partvideo.render(doc["dir"], a.part, force=a.force, say=say)
    except partvideo.PartError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit_code()
    if r.get("unchanged"):
        say(f"= {a.part} unchanged ({r['video']}); --force draws it again")
        return 0
    counter.add(doc["dir"].name, "render", r["frames"])
    say(f"✓ {r['video']} ({r['frames']} frames, {r['seconds']} s)" + (f" · previous: {r['prev']}" if r.get("prev") else ""))
    return 0


def cmd_master(a) -> int:
    """specs/076 FR-026: the master joined from the approved part videos (no picture drawn again)."""
    from filmcheck import boardparts, partvideo
    doc = load(a.film)
    if not a.from_parts:
        raise F.RmError("bad", "remotion master needs --from-parts (a whole render is remotion render)")
    why = partvideo.gate(doc["dir"])
    if why:
        for w in why:
            print(f"✗ {w}", file=sys.stderr)
        return 1
    order = list(boardparts.parts(doc["dir"]))
    rec = fixer.master_from_parts(doc, order, log=say)
    say(f"✓ {F.raw(doc)} ({rec['total']} frames joined from {len(order)} parts)")
    if not a.no_mix:
        master(doc)
    return 0


def cmd_workflow(a) -> int:
    """specs/076: turn the full workflow on (or off) for a Remotion film."""
    from filmcheck import points, workflow
    doc = load(a.film)
    d = doc["dir"]
    p = d / "film.json"
    fj = json.loads(p.read_text(encoding="utf-8"))
    if a.action == "off":
        if any(points.state(d, s) == "waiting" for s, _ in workflow.STEPS if s not in workflow.WAVE2):
            raise F.RmError("check", "a step is waiting for the owner: answer it first")
        fj.pop("workflow", None)
        fj.pop("workflow_v", None)
        p.write_text(json.dumps(fj, indent=1) + "\n", encoding="utf-8")
        say(f"✓ {d.name}: the full workflow is off")
        return 0
    fj["workflow"], fj["board"] = "full", True
    if getattr(a, "v2", False):
        fj["workflow_v"] = 2
    p.write_text(json.dumps(fj, indent=1) + "\n", encoding="utf-8")
    from filmcheck import boardparts
    if a.parts == "propose" and not boardparts.declared(d):
        prop = boardparts.propose(d)
        boardparts.write_parts(d, prop)
        say(f"  parts: {len(prop)} proposed by chapter → episode.json board.parts")
    if a.source:
        from filmcheck import designmove
        for line in designmove.carry_from(d, F.film_dir(a.source), a.map or "", say=say):
            say("  " + line)
    for st in workflow.steps(d):
        items = " · ".join(f"{i['id']} {i['state']}" for i in st["items"])
        say(f"  {st['label']:<9} {st['state']}" + (f" [{items}]" if items else ""))
    say(f"✓ {d.name}: the full workflow is on (sh bin/studio workflow status {d.name})")
    return 0


def master(doc: dict) -> None:
    """The What If master step, writing a new final file: a final shared by hard link with the app's store is unlinked
    first, so the delivered copy keeps its content (FR-013, research R6). The app changes only by film replace."""
    fin = F.final(doc)
    if fin.is_file() and fin.stat().st_nlink > 1:
        fin.unlink()
        say(f"  {fin.name} was linked to a delivered copy: unlinked, the delivered copy is unchanged")
    wi(doc, "mixcheck", [], check=False)
    wi(doc, "master", ["--skip-render"])
    sj = write_shots(doc)
    poster(doc)
    if L.is_long(doc):                                  # specs/049: the delivery report of a long episode
        r = L.report(doc)
        say(f"  long episode: {r['seconds']} s · opening cuts/min {r['opening_cuts_per_min']} · rest cuts/min "
            f"{r['rest_cuts_per_min']} · chapters {r['chapters']} · shots {r['shots']} · voice chars {r['voice_chars']} "
            f"· music seconds {r['music_seconds']} → out/report-long.json")
    say(f"✓ {fin} (deliver with: sh bin/studio film replace {doc['dir'].name} {fin} --shots {sj} when approved)")


def poster(doc: dict):
    """films/<film>/poster.jpg for the app (specs/044 FR-015), only when the film has none: the middle frame of the
    shot at the middle of the film, cut from the master. Returns the path, or None when nothing was written."""
    out, fin = doc["dir"] / "poster.jpg", F.final(doc)
    if out.is_file() or not fin.is_file():
        return None
    tl = doc["timeline"]
    fps, total = tl.get("fps") or 30, tl["total"]
    mid = total // 2
    seg = next((g for g in tl.get("segments") or [] if g["a"] <= mid < g["b"]), {"a": mid, "b": mid + 1})
    at = (seg["a"] + seg["b"]) // 2
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{at / fps:.4f}", "-i", str(fin), "-frames:v", "1",
                        "-q:v", "2", str(out)], capture_output=True, text=True)
    if r.returncode != 0 or not out.is_file():       # a missing poster never fails the master
        out.unlink(missing_ok=True)
        say(f"! no poster: {(r.stderr.strip().splitlines() or ['ffmpeg failed'])[-1]}")
        return None
    say(f"✓ {out} (poster: frame {at}, {seg.get('shot', '')})")
    return out


def write_shots(doc: dict) -> Path:
    """out/shots.json for the app's shot notes and Fix with Claude (specs/044 T028): the shot marks of timeline.json."""
    from filmcheck import shotsexport
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    rows = [[s["a"] / fps, s["b"] / fps, "", s["shot"]] for s in tl["segments"]]
    out = F.out_dir(doc) / "shots.json"
    out.write_text(json.dumps(shotsexport.doc_from(rows, tl["total"] / fps, fps, f"{doc['dir'].name}.mp4", "timeline"),
                              ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return out


def cmd_fix(a) -> int:
    doc = load(a.film)
    want = [s for s in (a.shots or "").replace(" ", ",").split(",") if s]
    if not want:
        ch = fixer.changed_shots(doc)
        if not ch:
            say("no shot code changed since the last render or fix; name the shots: remotion fix <film> S3,S7")
        else:
            say(f"shots whose code changed: {', '.join(ch)}\n→ sh bin/studio remotion fix {doc['dir'].name} {','.join(ch)}")
        return 2
    SC.gate(doc, want)
    _board_gate(doc, want)
    t0 = time.time()
    rec = fixer.fix(doc, want, log=say)
    frames = sum(b - a0 for _, a0, b in F.ranges(doc, want))
    counter.add(doc["dir"].name, "fix", frames)
    say(f"✓ fixed {', '.join(rec['shots'])} in {time.time() - t0:.0f} s; previous video in {rec['prev']}")
    if not a.no_mix:
        master(doc)
    return 0


def cmd_plates(a) -> int:
    """specs/085: the Blender backgrounds of the film (contracts/plates.md): 0 done · 1 a set script failed · 2 bad input ·
    3 no Blender, no GPU, or inside a job of the app."""
    from blender import views
    from blender.config import BlenderError
    doc = load(a.film)
    try:
        if a.status:
            views.status(doc, a.names, say)
        else:
            views.make(doc, a.names, a.force, say)
    except BlenderError as e:
        say(f"✗ {e.message}" + (f"\n{e.log_tail}" if e.log_tail else ""))
        return 2 if e.code == "bad_work" else e.exit_code()
    return 0


def cmd_stage(a) -> int:
    """specs/086: the stage scenes of the film (contracts/stage.md): 0 done · 1 a scene or a check failed · 2 bad input ·
    3 no Blender, no GPU, or inside a job of the app · 4 no fframes."""
    import stageshots
    from blender.config import BlenderError
    doc = load(a.film)
    try:
        if a.status:
            stageshots.status(doc, a.shots, say)
        elif a.probe:
            import setprobe
            return 1 if setprobe.blocking(stageshots.probe(doc, a.shots, say)) else 0
        elif a.check:
            r = stageshots.check(doc, a.shots, say)
            return 1 if any(i["severity"] == "block" and not i.get("excepted") for i in r["issues"]) else 0
        else:
            stageshots.make(doc, a.shots, a.draft, a.force, say)
    except BlenderError as e:
        say(f"✗ {e.message}" + (f"\n{e.log_tail}" if e.log_tail else ""))
        return 2 if e.code == "bad_work" else e.exit_code()
    return 0


# ------------------------------------------------------------------ uses / wi
def cmd_uses(a) -> int:
    kit = U.kit_names()
    bad = [n for n in a.names if n not in kit]
    if bad:
        raise F.RmError("bad", f"not in the kit: {', '.join(bad)}")
    films = [F.film_dir(a.film)] if a.film != "--all" else [p.parent for p in (F.ROOT / "films").glob("*/film.json")]
    for d in films:
        try:
            doc = F.load(d)
        except F.RmError:
            continue
        for s, n in U.uses(doc["dir"] / "episode" / "shots.tsx", a.names).items():
            if n:
                say(f"{d.name} {s} {' '.join(n)}")
    return 0


def _voice_engine(doc: dict) -> str:
    """episode.json voice.engine: "kokoro" is the free local voice; anything else is ElevenLabs (wi/voice.py)."""
    try:
        ep = json.loads((doc["dir"] / "episode" / "episode.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "elevenlabs"
    return str((ep.get("voice") or {}).get("engine") or "elevenlabs").lower()


def wi(doc: dict, script: str, args: list, check: bool = True) -> int:
    """Run one What If step unchanged, from the stage (research R2). ElevenLabs keys are read by name only."""
    rm = stage.build(doc["dir"], doc["slug"])
    py = sys.executable
    if script == "voice" and _voice_engine(doc) == "kokoro":    # the free voice: Kokoro with the library's Python
        script = "take"
        lib = Path(os.environ.get("STUDIO_LIB") or HERE.parents[1] / "lib" / "lemo-opuscar")
        if (lib / ".venv" / "bin" / "python").is_file():
            py = str(lib / ".venv" / "bin" / "python")
        args = [x for x in args if x != "--force"]
    if script == "stills":                                    # specs/048: through render.mjs (keeps the stage's links)
        return _stills(doc, args)
    else:
        cmd = [py, str(HERE / "wi" / f"{script}.py"), doc["slug"], *args]
    env = dict(os.environ)
    if script in ("sfx",) and os.environ.get("STUDIO_RM_PAID") != "1":
        env.pop("ELEVENLABS_API_KEY", None)                   # sounds from the library only, unless paid runs are allowed
    r = subprocess.run(cmd, cwd=rm, env=env)
    if check and r.returncode:
        raise F.RmError("check", f"{script} failed (exit {r.returncode})")
    return r.returncode


def _stills(doc: dict, args: list) -> int:
    """wi/stills.mjs's outputs, rendered through render.mjs: stills.mjs bundles without resolve.symlinks false, so the
    stage's '../../engine' does not resolve (specs/048). Board stills (one per shot at its key frame, from <Id>Board) to
    out/board/<shot>.png; with --frames N…, frames of the film to out/frames/fNNNN.png."""
    scale = float(args[args.index("--scale") + 1]) if "--scale" in args else 0.5
    rest = [x for i, x in enumerate(args) if not x.startswith("--") and (i == 0 or args[i - 1] != "--scale")]
    out = doc["dir"] / "out"
    if "--frames" in args:
        jobs = [{"kind": "still", "frame": int(n), "out": str(out / "frames" / f"f{int(n):04d}.png"), "scale": scale}
                for n in rest]
        engine.run(doc, jobs)
    else:
        ids = [s["id"] for s in doc["timeline"]["shots"]]
        bad = [x for x in rest if x not in ids]
        if bad:
            raise F.RmError("bad", f"no shot {', '.join(bad)} in the timeline")
        jobs = [{"kind": "still", "frame": i, "out": str(out / "board" / f"{sid}.png"), "scale": scale}
                for i, sid in enumerate(ids) if not rest or sid in rest]
        engine.run(doc, jobs, comp=engine.comp_id(doc) + "Board")
    say(f"✓ {len(jobs)} stills in {out / ('frames' if '--frames' in args else 'board')}")
    return 0


def _opt(args: list, name: str):
    """The value after --name in args, and args without the pair."""
    if name not in args:
        return None, args
    i = args.index(name)
    if i + 1 >= len(args):
        raise F.RmError("bad", f"{name} needs a value")
    return args[i + 1], args[:i] + args[i + 2:]


def _wi_long(doc: dict, script: str, args: list):
    """specs/049: the steps a long episode runs through longep. None when the step runs as for a short film."""
    paid = os.environ.get("STUDIO_RM_PAID") == "1"
    if script == "voice":
        if _voice_engine(doc) == "kokoro":
            raise F.RmError("bad", "a long episode reads its chapters with ElevenLabs; Kokoro is not supported (specs/049)")
        only, args = _opt(args, "--only")
        rm = stage.build(doc["dir"], doc["slug"])

        def run(sub: str) -> int:
            for u in L.units(doc):
                if u["slug"] == sub:
                    stage.link_chapter(doc["dir"], doc["slug"], u["uid"])
            return subprocess.run([sys.executable, str(HERE / "wi" / "voice.py"), sub], cwd=rm).returncode
        return L.voice(doc, "--yes" in args, (only or "").replace(" ", "").split(",") if only else None, run)
    if script == "stills":
        cid, args = _opt(args, "--chapter")
        if cid:
            return _stills(doc, [*args, *L.chapter_shots(doc, [cid])])
        return None
    if script == "board":
        cid, _ = _opt(args, "--chapter")
        for c in [cid] if cid else list(L.chapter_ranges(doc)):
            say(f"✓ {L.board(doc, c)}")
        return 0
    if script == "music":
        return L.music(doc, dry="--dry" in args, paid=paid, fallback="--fallback" in args)
    if script == "sfx":
        rc = L.music(doc, dry="--dry" in args, paid=paid, fallback="--fallback" in args)
        if rc:
            return rc
    return None


def cmd_wi(a) -> int:
    if a.script not in WI:
        raise F.RmError("bad", f"no step {a.script!r}; steps: {', '.join(WI)}")
    doc = load(a.film)
    if L.is_long(doc):
        rc = _wi_long(doc, a.script, list(a.args))
        if rc is not None and not (a.script == "sfx" and rc == 0):
            return rc
    elif a.script == "music":
        raise F.RmError("bad", "wi music is for a long episode (episode.json chapters, specs/049)")
    if a.script == "voice" and "--yes" not in a.args and _voice_engine(doc) != "kokoro":
        raise F.RmError("bad", "this voice uses ElevenLabs (paid): add --yes after the user agrees "
                               "(or set episode.json voice.engine to \"kokoro\" for the free voice)")
    args = [x for x in a.args if x != "--yes"]
    if a.script == "master":                            # master.py renders the film: the stills must pass first
        SC.gate(doc)
        if not F.raw(doc).is_file():                   # specs/048: the picture comes from remotion render (GPU, stage)
            raise F.RmError("bad", f"no picture yet: run sh bin/studio remotion render {doc['dir'].name} --no-mix")
        if "--skip-render" not in args:
            args.append("--skip-render")
    rc = wi(doc, a.script, args, check=False)
    if a.script == "plan" and rc == 0:                  # specs/067 US4: the words' frames inside each shot
        import keys as K
        p = K.write(doc["dir"])
        if p:
            say(f"✓ {p.relative_to(doc['dir'])} (word frames per shot, for the key actions)")
    return rc


def cmd_selfcheck(a) -> int:
    """specs/048 contracts/cli.md: the 11-point storyboard self-check of a What If film."""
    doc = load(a.film)
    if not SC.is_whatif(doc):
        say("not a What If film (film.json has no \"method\": \"whatif\"): no self-check gate")
        return 0
    if a.init:
        todo = SC.init(doc)
        say(f"self-check file: {SC.path(doc)}")
    for s, rest in a.set or []:
        point, _, value = rest.partition("=")
        note = ""
        if " " in value:
            value, note = value.split(" ", 1)
        SC.set_point(doc, s, point, value, note.strip())
    if a.pass_:
        want = a.pass_.split(",")
        cids = [x for x in want if L.CID.fullmatch(x)]
        if cids:                                       # specs/049: --pass C03 passes every shot of chapter C03
            want = [x for x in want if x not in cids] + L.chapter_shots(doc, cids)
        SC.pass_all(doc, want)
    only = L.chapter_shots(doc, [a.chapter]) if a.chapter else None
    rows = SC.status(doc, only)
    if a.json:
        print(json.dumps([{"shot": s, "state": st, "points": p, "notes": n} for s, st, p, n in rows], ensure_ascii=False))
    else:
        for s, st, p, n in rows:
            extra = "; ".join(f"{k}: {n.get(k, '')}".rstrip(": ") for k in p) if st in ("fail", "open") else ""
            say(f"{s} {st}" + (f"  {extra}" if extra else ""))
        if a.init and todo:
            say(f"to check (refs/look.md, 11 points): {', '.join(todo)}")
        for c, ok_, n, left in SC.chapter_summary(doc, rows):
            say(f"{c} {ok_}/{n} pass" + (f"  open: {', '.join(left[:8])}{'…' if len(left) > 8 else ''}" if left else ""))
    ok = all(st == "pass" for _, st, _, _ in rows)
    say("✓ self-check passes" if ok else "✗ self-check not passed")
    return 0 if ok else 1


def cmd_template(a) -> int:
    """specs/052: save a film as a template in my-styles/<name>/, or list the templates."""
    if a.action == "list":
        rows = TPL.list_()
        for r in rows:
            say(f"{r['name']}  from {r['source']}  {r['saved']}  {r['parts']} parts"
                f"{', ' + str(r['chapters']) + ' chapters' if r['chapters'] else ''}  ({r['method'] or 'remotion'})")
        say(f"{len(rows)} template(s) in my-styles/" if rows else "no Remotion template in my-styles/")
        return 0
    if not a.film or not a.name:
        raise F.RmError("bad", "usage: remotion template save <film> <name> [--force]")
    m = TPL.save(a.film, a.name, force=a.force)
    draw = sum(1 for p in m["parts"] if p["kind"] in ("component", "look"))
    say(f"✓ template my-styles/{a.name}/ from {a.film}: {len(m['parts'])} parts ({draw} drawings or looks), "
        f"{len(m['preview'])} preview frames, {m['chapters']} chapters")
    for w in m["warnings"]:
        say(f"  ! {w}")
    say(f"Next film: sh bin/studio remotion new <film> --template {a.name}")
    return 0


def cmd_holds(a) -> int:
    """specs/049 R7: shots standing still for 3 s on the rendered picture."""
    doc = load(a.film)
    rows = L.holds(doc)
    for s, t, n in rows:
        say(f"{s} still {n:.1f} s at {t:.1f} s: add an action")
    say("✓ no shot stands still for 3 s" if not rows else f"✗ {len(rows)} still holds")
    return 1 if rows else 0


# ------------------------------------------------------------------ specs/067: follow a reference
def _fw(fn):
    """Run a follow step; FollowError / RefError become the contract's exit codes."""
    import follow as FW
    import refdata
    try:
        return fn()
    except FW.FollowError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit
    except refdata.RefError as e:
        print(f"✗ {e.message}" + (f"; make it with: {e.command}" if e.command else ""), file=sys.stderr)
        return 3


def cmd_follow(a) -> int:
    import follow as FW

    def run():
        doc = load(a.film)
        p = FW.plan(doc["dir"])
        if a.json:
            print(json.dumps(p, ensure_ascii=False, indent=1))
        else:
            for ln in FW.table(p):
                say(ln)
        if a.write or a.out:
            out = FW.write(doc["dir"], p, Path(a.out) if a.out else None)
            say(f"✓ {out} ({len(p['shots'])} shot(s))")
        else:
            say(f"{len(p['shots'])} shot(s) follow {p['set']}; nothing written (--write writes episode/follow.tsx)")
        return 1 if p["refused"] else 0
    return _fw(run)


def cmd_compare(a) -> int:
    import compare as CP

    def run():
        doc = load(a.film)
        only = [s for s in (a.shots or "").split(",") if s] or None
        res = CP.compare(doc["dir"], Path(a.video) if a.video else None, only)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            for ln in CP.table(res):
                say(ln)
            say(f"✓ {F.out_dir(doc) / 'compare.json'}")
        return 1 if res["summary"]["out"] else 0
    return _fw(run)


def cmd_strip(a) -> int:
    import strip as ST

    def run():
        doc = load(a.film)
        only = [s for s in (a.shots or "").split(",") if s] or None
        for sid, out, fr, n in ST.strip(doc, only, a.n):
            say(f"✓ {out}: top = film, bottom = reference, frames {fr} of {n}")
        return 0
    return _fw(run)


def parse_shots(doc, spec):
    import acting as AC
    return AC.parse_shots(doc, spec)


def _act(fn):
    import acting as AC
    try:
        return _fw(fn)
    except AC.ActError as e:
        print(f"✗ {e}", file=sys.stderr)
        return e.code


def cmd_acting(a) -> int:
    """specs/072: review the acting in motion (probe, sbs with sound, flipbooks, sheets, labeled rates)."""
    import acting as AC

    def run():
        doc = load(a.film)
        shots = AC.parse_shots(doc, a.shots) if a.shots else F.shots(doc)
        r = AC.review(doc, shots, a.video, labels=not a.no_label, probe_only=a.probe_only)
        p = r.get("probe")
        if p is not None:
            say(f"probe: {p['words']} spoken word(s), late {len(p['late'])}, open outside {p['openOutside']}, "
                f"still > 1 s {len(p['still'])}, keys {len(p['keys'])} (bad {len(p['badKeys'])})")
            for k in ("late", "still", "badKeys"):
                for x in p[k][:12]:
                    say(f"  ✗ {k}: {x}")
        if r.get("sbs"):
            say(f"✓ {r['sbs']}")
            say(f"✓ {len(r['pictures']['flip'])} flipbook(s), {len(r['pictures']['ours'])} sheet(s) in {AC.out_dir(doc)}")
        if r.get("rates"):
            sm = r["rates"]["summary"]
            say(f"rates (changes/s, median) ours {sm['ours']} · reference {sm['ref']} · ours/ref {sm['ratio_sum']}")
            say(f"flagged (< 0.5 × reference): {', '.join(sm['flags']) or 'none'}  → {AC.out_dir(doc) / 'report.md'}")
        return 1 if p is not None and not p["ok"] else 0
    return _act(run)


def cmd_acting_learn(a) -> int:
    import actlearn as AL

    def run():
        r = AL.learn(a.set, [v for v in (a.videos or "").split(",") if v] or None, a.n)
        say(f"✓ references/{a.set}/profile/acting.json: {r['shots_measured']} shot(s), {r['with_character']} with a character")
        say(f"  rates median {({k: v['median'] for k, v in r['rates'].items()})}")
        say(f"  talk {r['by_kind']['talk']} · quiet {r['by_kind']['quiet']}")
        say(f"  mouths move with heard words in {r['narration_mouth_share']:.0%} → narration default '{r['narration_default']}'")
        return 0
    return _act(run)


def cmd_sbs(a) -> int:
    import sbs as SB

    def run():
        doc = load(a.film)
        only = parse_shots(doc, a.shots) if getattr(a, "shots", None) else None
        say(f"✓ {SB.sbs(doc, Path(a.out) if a.out else None, Path(a.video) if a.video else None, only)}")
        return 0
    return _fw(run)


def cmd_words(a) -> int:
    import keys as K
    doc = load(a.film)
    p = K.write(doc["dir"])
    if p is None:
        raise F.RmError("bad", "no episode/timeline.json or words.json yet: make the voice and the plan first "
                               f"(sh bin/studio remotion wi {doc['dir'].name} voice | plan)")
    say(f"✓ {p} and {p.with_suffix('.md').name}")
    for k in K.check_film(doc["dir"]):
        say(f"✗ {k['rule']}: {k['text']} → {k['fix']}")
    return 0


def cmd_sound_suggest(a) -> int:
    import soundsuggest as SS

    def run():
        doc = load(a.film)
        import stageshots
        res = {}
        if stageshots.uses(doc):                               # specs/086: the film's own scenes say what is heard and when
            res["stage"] = SS.stage(doc["dir"])
        if not res or "follow" in json.loads((doc["dir"] / "episode" / "episode.json").read_text(encoding="utf-8")):
            res = {**SS.suggest(doc["dir"]), **res}
        p = SS.write(doc["dir"], res)
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            for ln in SS.table(res):
                say(ln)
            say(f"✓ {p}")
        return 0
    return _fw(run)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="sh bin/studio remotion")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("film"); p.add_argument("--from", dest="source"); p.add_argument("--slug")
    p.add_argument("--whatif", action="store_true", help="film.json method whatif: the 8-step flow with the self-check gate")
    p.add_argument("--look", choices=("stage",), help="specs/087: stage = flat characters in 3D sets (needs fframes and Blender)")
    p.add_argument("--template", help="specs/052: open the film from a template saved in my-styles/<name>/")
    p.add_argument("--renderer", choices=("fframes", "remotion"), help="specs/083: who draws the video (default: fframes when this machine can)")
    p = sub.add_parser("template"); p.add_argument("action", choices=("save", "list"))
    p.add_argument("film", nargs="?"); p.add_argument("name", nargs="?"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("selfcheck"); p.add_argument("film"); p.add_argument("--init", action="store_true")
    p.add_argument("--set", nargs=2, action="append", metavar=("SHOT", "POINT=pass|fail [note]"))
    p.add_argument("--pass", dest="pass_", metavar="S1,S2|C03|all"); p.add_argument("--json", action="store_true")
    p.add_argument("--chapter", help="a long episode: only this chapter's shots (C03)")
    p = sub.add_parser("holds"); p.add_argument("film")
    p = sub.add_parser("renderer", help="specs/083: show or switch who draws the video")
    p.add_argument("film"); p.add_argument("value", nargs="?", choices=("fframes", "remotion"))
    p = sub.add_parser("status"); p.add_argument("film", nargs="?")
    p = sub.add_parser("build"); p.add_argument("film"); p.add_argument("--shots"); p.add_argument("--scale", type=float, default=0.25)
    p.add_argument("--cpu", action="store_true", help="stills on the CPU (quick looks; not for the film)")
    p = sub.add_parser("render"); p.add_argument("film"); p.add_argument("--fresh", action="store_true")
    p.add_argument("--scale", type=float, default=1); p.add_argument("--no-mix", action="store_true")
    p = sub.add_parser("fix"); p.add_argument("film"); p.add_argument("shots", nargs="?"); p.add_argument("--no-mix", action="store_true")
    p = sub.add_parser("plates", help="specs/085: the Blender backgrounds of the film (blender/sets/*.py → episode/plates.ts)")
    p.add_argument("film"); p.add_argument("names", nargs="*", metavar="SET[/VIEW]")
    p.add_argument("--status", action="store_true"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("stage", help="specs/086: flat figures in a 3D set (episode/stage/S12.tsx → one picture per frame)")
    p.add_argument("film"); p.add_argument("shots", nargs="*", metavar="S1,S2"); g = p.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="solve and check, draw nothing"); g.add_argument("--status", action="store_true")
    g.add_argument("--probe", action="store_true", help="specs/089: only look at the sets: sky over the walls, too dark, burnt, bare")
    g.add_argument("--draft", action="store_true", help="only the frames the Animatic and the Board show, small"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("uses"); p.add_argument("film"); p.add_argument("names", nargs="+")
    p = sub.add_parser("part", help="specs/076: the video of one part (its Board approved)"); p.add_argument("film")
    p.add_argument("part"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("master", help="specs/076: the master joined from the approved part videos"); p.add_argument("film")
    p.add_argument("--from-parts", action="store_true"); p.add_argument("--no-mix", action="store_true")
    p = sub.add_parser("workflow", help="specs/076: the full workflow on the app"); p.add_argument("action", choices=("on", "off"))
    p.add_argument("film"); p.add_argument("--from", dest="source", help="a sheet film whose approved parts become Design groups")
    p.add_argument("--map", help="Characters=cast,Sets=sets"); p.add_argument("--parts", choices=("propose", "keep"), default="propose")
    p.add_argument("--v2", action="store_true", help="turn the wave 2 steps on too (Animatic, Camera, Actions; R15)")
    p = sub.add_parser("frames"); p.add_argument("film"); p.add_argument("job")
    p = sub.add_parser("ffcompare", help="specs/082: the same frames by Remotion and by the fast path (SSIM, sheet)")
    p.add_argument("film"); p.add_argument("--frames", type=int, default=30); p.add_argument("--at", help="600,6500,…")
    p.add_argument("--bench", help="A:B: render frames A..B as video both ways and time them")
    p = sub.add_parser("state"); p.add_argument("film")
    p = sub.add_parser("wi"); p.add_argument("film"); p.add_argument("script"); p.add_argument("args", nargs=argparse.REMAINDER)
    p = sub.add_parser("camcheck"); p.add_argument("film"); p.add_argument("--shots"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("camboard"); p.add_argument("film"); p.add_argument("--from", dest="frm", type=int)
    p.add_argument("--to", type=int); p.add_argument("--stills"); p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--out", help="the video file (default out/camboard.mp4)")
    p = sub.add_parser("follow", help="specs/067: the camera of each shot from the reference shot it follows")
    p.add_argument("film"); p.add_argument("--write", action="store_true", help="write episode/follow.tsx")
    p.add_argument("--out", help="write the generated follow.tsx here instead"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("compare", help="specs/067: measure the film's shots against their reference shots")
    p.add_argument("film"); p.add_argument("--video"); p.add_argument("--shots"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("strip", help="specs/067: CPU stills of film shots above the reference's frames")
    p.add_argument("film"); p.add_argument("--shots"); p.add_argument("--n", type=int, default=5)
    p = sub.add_parser("sbs", help="specs/067: side-by-side video, reference left, film right")
    p.add_argument("film"); p.add_argument("--out"); p.add_argument("--video")
    p.add_argument("--shots", help="specs/072: only these shots (S1-S60 or S3,S7)")
    p = sub.add_parser("acting", help="specs/072: review the acting in motion next to the reference")
    p.add_argument("film"); p.add_argument("--shots"); p.add_argument("--video")
    p.add_argument("--no-label", action="store_true"); p.add_argument("--probe-only", action="store_true")
    p = sub.add_parser("acting-learn", help="specs/072: measure the acting of a reference set")
    p.add_argument("set"); p.add_argument("--videos"); p.add_argument("--n", type=int, default=60)
    p = sub.add_parser("words", help="specs/067: episode/shot-words.json, the words' frames inside each shot")
    p.add_argument("film")
    p = sub.add_parser("sound-suggest", help="specs/067: the reference's sounds per followed setting, library match")
    p.add_argument("film"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("camera", help="specs/076 R10: the Camera step scene by scene (scenes|measure|status|send|note)")
    p.add_argument("args", nargs=argparse.REMAINDER)
    p = sub.add_parser("animatic", help="specs/076 R9: the Animatic of a workflow v2 film (build|status|note)")
    p.add_argument("args", nargs=argparse.REMAINDER)
    p = sub.add_parser("actions", help="specs/076 R11: the repeated actions of a workflow v2 film (suggest|build|status|send|note)")
    p.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    if a.cmd in ("camera", "animatic", "actions"):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from filmcheck import cli as fc
        return fc.main([{"camera": "rmcam", "animatic": "rmanim", "actions": "rmact"}[a.cmd]] + list(a.args))
    try:
        return {"new": cmd_new, "renderer": cmd_renderer, "status": cmd_status, "build": cmd_build, "render": cmd_render, "fix": cmd_fix,
                "uses": cmd_uses, "wi": cmd_wi, "frames": cmd_frames, "selfcheck": cmd_selfcheck,
                "holds": cmd_holds, "state": cmd_state, "template": cmd_template, "camcheck": cmd_camcheck,
                "camboard": cmd_camboard, "follow": cmd_follow, "compare": cmd_compare, "strip": cmd_strip,
                "sbs": cmd_sbs, "words": cmd_words, "sound-suggest": cmd_sound_suggest,
                "acting": cmd_acting, "acting-learn": cmd_acting_learn,
                "plates": cmd_plates, "stage": cmd_stage, "part": cmd_part, "master": cmd_master, "workflow": cmd_workflow, "ffcompare": cmd_ffcompare}[a.cmd](a)
    except F.RmError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit


if __name__ == "__main__":
    sys.exit(main())
