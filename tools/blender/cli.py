"""sh bin/studio blender status|config|build|plate|check (specs/038 contracts/cli.md; check: specs/045).

Exit codes: 0 done · 1 build error · 2 bad input · 3 no Blender, software GPU or lost bridge."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from blender import bundle, config, estimate, local, remote, safeset  # noqa: E402
from blender.config import BlenderError  # noqa: E402


def fail(e) -> int:
    from ae import film as filmdoc
    if isinstance(e, filmdoc.FilmError):
        print(f"✗ {e.message}", file=sys.stderr)
        return 2
    if isinstance(e, BlenderError):
        print(f"✗ blender {e.code}: {e.message}", file=sys.stderr)
        if e.log_tail:
            print(e.log_tail, file=sys.stderr)
        return 2 if e.code == "bad_plan" else e.exit_code()
    raise e


def runner():
    return remote.build if remote.active() and os.environ.get("STUDIO_BLENDER_LOCAL") != "1" else local.build


def progress(p: dict) -> None:
    if p.get("frame", 0) % 24 == 0 or p.get("frame") == p.get("frames"):
        print(f"… {p.get('shot')} frame {p.get('frame')}/{p.get('frames')}", flush=True)


def film(a):
    from ae import cli as aecli
    from ae import film as filmdoc
    code, _ = aecli.film_dirs(a.film, getattr(a, "dir", None))
    doc = filmdoc.require_ae(code)
    return code, doc


def cmd_status(a) -> int:
    if remote.active():
        st = remote.status()
        print(f"bridge: {'ready' if st.get('ready') else 'not ready'}" + (f" · {st.get('blender')}" if st.get("blender") else ""))
        if st.get("gpu"):
            print(f"gpu: {st['gpu']}")
        return 0 if st.get("ready") else 3
    s = config.settings()
    print(f"config: {config.config_path()}")
    print(f"blender: {s['exe'] or 'not set'}")
    print(f"work: {s['work'] or 'not set'}")
    try:
        config.check(s)
    except BlenderError as e:
        return fail(e)
    probe = Path(local.work_root(s, Path(s["work"] or "."))) / "_probe"
    probe.mkdir(parents=True, exist_ok=True)
    (probe / "blender").mkdir(exist_ok=True)
    try:
        r = local.build(probe, {"kind": "probe", "film": "_probe", "fps": 24, "size": [64, 64], "quarter": False, "shots": []},
                        s=s)
    except BlenderError as e:
        if e.code == "gpu_software":
            print("gpu: software (blocked)")
        return fail(e)
    print(f"version: {r['version']}")
    print(f"gpu: {r['gpu']}")
    print(f"seconds per frame: {s['secPerFrame']}")
    return 0


def cmd_config(a) -> int:
    changes = {}
    if a.exe:
        loc = config.local_path(a.exe)
        if not Path(loc).exists():
            print(f"✗ {a.exe} not found", file=sys.stderr)
            return 2
        changes["blender"] = a.exe
    if a.work:
        Path(config.local_path(a.work)).mkdir(parents=True, exist_ok=True)
        changes["work"] = a.work
    if a.timeout:
        changes["shotTimeoutSec"] = int(a.timeout)
    cfg = config.save(changes) if changes else config.load()
    for k in ("blender", "work", "shotTimeoutSec", "secPerFrame"):
        print(f"{k}: {cfg.get(k, '-')}")
    return 0


def cmd_build(a) -> int:
    from ae import film as filmdoc
    try:
        code, doc = film(a)
        shots = filmdoc.pick_shots(doc, a.shots)
        bad = [s for s in shots if filmdoc.engine_of(doc, s) != "blender"]
        if bad:
            print(f"✗ {', '.join(bad)} not a Blender shot (shot_plan.<id>.engine); use sh bin/studio ae build", file=sys.stderr)
            return 2
        filmdoc.validate_plan(code, doc, shots)
        still = {s: a.still for s in shots} if a.still else None
        req = bundle.request(code, doc, shots, quarter=a.quarter, still=still)
        n = sum(1 if a.still else x["frames"] for x in req["shots"])
        print(estimate.line(n, quarter=a.quarter), flush=True)
        r = runner()(code, req, progress=progress)
    except (filmdoc.FilmError, BlenderError) as e:
        return fail(e)
    print(f"gpu: {r['gpu']}")
    for s, p in r["shots"].items():
        if a.still:
            dst = code / "out" / "blender" / f"{s}-still-{a.still:04d}.png"
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, dst)
            p = dst
        print(f"✓ {s} → {p}")
    return 0


PLATE_FX = ("dust", "flicker", "weather", "snow")


def cmd_check(a) -> int:
    """specs/045 US3: the world rules of each Blender shot (kit/worldcheck.py) → blender/check/S#.json, read by the
    Board (float_or_shadow blocks; enough_objects and light_source remind) and the film's blurred-foreground share."""
    from ae import film as filmdoc
    try:
        code, doc = film(a)
        shots = filmdoc.pick_shots(doc, a.shots or None)
        shots = [s for s in shots if filmdoc.engine_of(doc, s) == "blender"]
        if not shots:
            print("✗ no Blender shot to check (shot_plan.<id>.engine: blender)", file=sys.stderr)
            return 2
        r = runner()(code, bundle.request(code, doc, shots, kind="check"))
    except (filmdoc.FilmError, BlenderError) as e:
        return fail(e)
    dst = code / "blender" / "check"
    dst.mkdir(parents=True, exist_ok=True)
    block = 0
    for s, p in r["shots"].items():
        w = json.loads(Path(p).read_text(encoding="utf-8"))
        (dst / f"{s}.json").write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        marks = "; ".join(f"{'✗' if i['level'] == 'block' else '!'} {i['note']}" for i in w.get("issues") or [])
        block += sum(1 for i in w.get("issues") or [] if i["level"] == "block")
        print(f"{'✗' if marks.startswith('✗') else '✓'} {s}: {w.get('objects')} things"
              + (" (wide)" if w.get("wide") else "") + (", blurred foreground" if w.get("foreground_blur") else "")
              + (f" — {marks}" if marks else ""))
    print(f"→ {dst}")
    return 1 if block else 0


def plate_overscan(code: Path, doc: dict, shot: str):
    """specs/045 R8: how much wider the plate of `shot` is drawn so its chosen 2D move (run-in, follow, float, hits)
    never shows the edge in AE; None for a camera without the new moves (the plate is drawn as before)."""
    from ae import campath
    from blender import bundle as bb
    cam = ((doc.get("shot_plan") or {}).get(shot) or {}).get("camera")
    if not cam or not campath.is_new(cam):
        return None
    n = bb.frames_of(code, doc, [shot])[shot]
    return bb.with_path2d(code, doc, shot, {"camera": cam}, n)["camera"]["overscan"]


def cmd_plate(a) -> int:
    """A background plate without characters: the set of --from, the camera planned for the shot."""
    from ae import film as filmdoc
    try:
        code, doc = film(a)
        src = a.src if a.src.startswith("S") else "S" + a.src
        shot = a.shot if a.shot.startswith("S") else "S" + a.shot
        filmdoc.pick_shots(doc, [src, shot])
        if not (code / "blender" / f"{src}.py").is_file():
            raise BlenderError("bad_plan", f"{src}: blender/{src}.py is missing")
        doc = json.loads(json.dumps(doc))
        plan = dict(doc.get("shot_plan", {}).get(src) or {})
        plan.update({k: v for k, v in (doc.get("shot_plan", {}).get(shot) or {}).items()
                     if k in ("size", "cam_height", "lens", "move")})
        ov = plate_overscan(code, doc, shot)
        if ov:                                    # specs/045: a still plate drawn wider, the 2D move happens in AE
            plan.pop("camera", None)
            plan.update(move="static", plate_overscan=ov)
        doc.setdefault("shot_plan", {})[src] = plan
        req = bundle.request(code, doc, [src], kind="plate")
        fx = [x.strip() for x in (a.fx or "").split(",") if x.strip()]
        bad = [x for x in fx if x not in PLATE_FX]
        if bad:
            raise BlenderError("bad_plan", f"unknown plate fx: {', '.join(bad)} (one of {', '.join(PLATE_FX)})")
        if fx:
            req["shots"][0]["fx"] = fx
            req["shots"][0]["frames"] = bundle.frames_of(code, doc, [shot])[shot]
        r = runner()(code, req)
    except (filmdoc.FilmError, BlenderError) as e:
        return fail(e)
    moving = r["shots"][src].endswith(".mp4")
    dst = code / "ae" / "data" / "plates" / f"{shot}.{'mp4' if moving else 'png'}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    other = dst.with_suffix(".png" if moving else ".mp4")
    if other.exists():
        other.unlink()                         # one plate per shot: the moving one or the still one
    shutil.copyfile(r["shots"][src], dst)
    side = dst.with_suffix(".json")
    if ov:
        side.write_text(json.dumps({"overscan": ov}) + "\n")
    elif side.exists():
        side.unlink()
    print(f"✓ plate {shot} (set of {src})" + (f", drawn {ov:g}× wide for the 2D camera" if ov else "") + f" → {dst}")
    return 0


def cmd_trust(a) -> int:
    if os.environ.get("STUDIO_JOB"):
        return fail(BlenderError("not_here", "only the owner trusts a set, from their own shell"))
    p = Path(os.environ.get("STUDIO_ROOT") or HERE.parents[1]) / "films" / a.film / "blender" / "sets" / f"{a.set}.py"
    if not p.is_file():
        return fail(BlenderError("script", f"no {p}"))
    src = p.read_text(encoding="utf-8")
    got = safeset.problems(src)
    safeset.trust(src, f"{a.film}/{a.set}")
    print(f"✓ {a.film}/{a.set}.py runs with your rights as it is now" + (f" (it uses: {'; '.join(got[:8])})" if got else " (it was safe already)"))
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="sh bin/studio blender")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("config")
    s.add_argument("--exe")
    s.add_argument("--work")
    s.add_argument("--timeout", type=int)
    s.set_defaults(fn=cmd_config)
    s = sub.add_parser("trust", help="a set script you wrote or read yourself may use more than the kit (specs/087)")
    s.add_argument("film")
    s.add_argument("set")
    s.set_defaults(fn=cmd_trust)
    s = sub.add_parser("build")
    s.add_argument("film")
    s.add_argument("shots", nargs="+")
    s.add_argument("--still", type=int)
    s.add_argument("--quarter", action="store_true")
    s.add_argument("--dir")
    s.set_defaults(fn=cmd_build)
    s = sub.add_parser("check")
    s.add_argument("film")
    s.add_argument("shots", nargs="*")
    s.add_argument("--dir")
    s.set_defaults(fn=cmd_check)
    s = sub.add_parser("plate")
    s.add_argument("film")
    s.add_argument("shot")
    s.add_argument("--from", dest="src", required=True)
    s.add_argument("--fx", help="a moving plate with a still camera: dust,flicker,weather (specs/045)")
    s.add_argument("--dir")
    s.set_defaults(fn=cmd_plate)
    return p


def main(argv=None) -> int:
    a = parser().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
