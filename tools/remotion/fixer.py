"""Full render and shot fix of a Remotion film (specs/044 FR-010, FR-011, research R4, R5).

render: parts that start on shot starts (about PART frames each), muted, with a key frame at every shot start; a run
        that stops keeps its finished parts and the next run goes on from there. Parts are joined by copy, the sound
        is rendered on its own and muxed in.
fix:    only the named shots' frames, spliced into the current raw video by frame (tools/ae/splice.py), the sound
        rendered again and muxed in, frame count checked, one previous version kept in out/.prev/.
specs/050: render keeps the current raw video when the shared code, the shot lengths and the scale are the same and
        it was drawn on the GPU: no shot changed → nothing is drawn; some shots changed → only those (as fix). The
        sound is kept in out/.cache/ by a key of its inputs and made again only when one of them changed.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import engine
import film as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ae import splice  # noqa: E402

SOUND_SLACK = 0.15       # s: AAC frames (1024 samples) at both ends; a cut file is far shorter


def parts(doc: dict, size: int = engine.PART) -> list:
    """[(a, b, [shot starts inside, relative])] groups of whole shots of about `size` frames."""
    out, cur = [], None
    for s in doc["timeline"]["segments"]:
        if cur is None or cur[1] - cur[0] >= size:
            cur = [s["a"], s["b"], []]
            out.append(cur)
        else:
            cur[2].append(s["a"] - cur[0])
            cur[1] = s["b"]
    return [tuple(p) for p in out]


def _concat(files: list, out: Path) -> None:
    lst = out.with_suffix(".txt")
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    lst.unlink()


def mux(video: Path, audio: Path, out: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-shortest", str(out)], check=True)


def check_frames(video: Path, total: int) -> None:
    n = splice.frame_count(video)
    if n != total:
        raise F.RmError("check", f"{video.name} has {n} frames, the timeline has {total}")


def black_frames(video: Path) -> list:
    """Seconds where the picture is black for ≥ 0.5 s (tier 3)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(video), "-vf", "blackdetect=d=0.5:pix_th=0.06", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [float(x.split("black_start:")[1].split()[0]) for x in r.stderr.splitlines() if "black_start:" in x]


def keep_prev(raw: Path) -> None:
    if raw.is_file():
        prev = raw.parent / ".prev"
        shutil.rmtree(prev, ignore_errors=True)
        prev.mkdir()
        shutil.move(str(raw), str(prev / raw.name))


def _seconds(audio: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(audio)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return -1.0


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cached_sound(doc: dict, key) -> Path:
    """The kept sound for this key when it is whole: same bytes as when kept, and as long as the film (FR-008)."""
    if not key:
        return None
    c = F.out_dir(doc) / ".cache" / f"sound-{key}.aac"
    try:
        meta = json.loads(c.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    tl = doc["timeline"]
    fps = tl.get("fps") or doc.get("fps") or 30
    if not c.is_file() or meta.get("sha256") != _sha(c) or abs(_seconds(c) - tl["total"] / fps) > SOUND_SLACK:
        return None
    return c


def keep_sound(doc: dict, key: str, made: Path) -> Path:
    cache = F.out_dir(doc) / ".cache"
    cache.mkdir(exist_ok=True)
    for old in cache.glob("sound-*"):
        old.unlink()
    c = cache / f"sound-{key}.aac"
    shutil.copyfile(made, c)
    c.with_suffix(".json").write_text(json.dumps({"key": key, "sha256": _sha(c), "seconds": _seconds(c),
                                                  "at": time.strftime("%Y-%m-%dT%H:%M:%S")}), encoding="utf-8")
    return c


def silent(doc: dict) -> bool:
    """No sound file in the timeline and no <Audio> in the film's code: the composition plays nothing."""
    a = doc["timeline"].get("audio") or {}
    return F.audio_cacheable(doc) and not any(a.get(k) for k in ("voice", "sfx", "music"))


def silence(doc: dict, out: Path) -> None:
    """A silent track as long as the film, in the format the browser gives (AAC, 48 kHz, stereo)."""
    tl = doc["timeline"]
    secs = tl["total"] / (tl.get("fps") or doc.get("fps") or 30)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{secs:.6f}",
                    "-c:a", "aac", "-b:a", "128k", str(out)], check=True)


def sound(doc: dict, br: dict, out: Path, log=print) -> tuple:
    """(file, "reused" | "rendered", key): the film's sound, from out/.cache/ when its inputs did not change
    (specs/050 FR-006–FR-008). Not sure (no key) → always made again. A silent film skips the browser (specs/065): it
    has nothing to collect there, and the pass mounts every frame in several tabs at once, which a heavy 3D-camera
    film could not do (paper-plane: one frame over 28 s)."""
    key = F.audio_key(doc)
    hit = cached_sound(doc, key)
    if hit:
        log(f"sound: reused (key {key})")
        return hit, "reused", key
    t0 = time.time()
    if silent(doc):
        silence(doc, out)
        how = "silent"
    else:
        engine.run(doc, [{"kind": "audio", "out": str(out)}], br)
        how = "rendered"
    if key:
        keep_sound(doc, key, out)
    log(f"sound: {how} (key {key or 'none: not cacheable'}, {time.time() - t0:.0f} s)")
    return out, "rendered", key


def _part_ok(p: Path, frames: int) -> bool:
    """A part left by an earlier run counts only when it is whole: a machine that stopped mid-write can leave an empty
    or cut file under the final name. A broken part is removed and drawn again."""
    if not p.is_file():
        return False
    if p.stat().st_size > 0 and splice.frame_count(p) == frames:
        return True
    p.unlink()
    return False


def reuse_plan(doc: dict, fresh: bool = False, scale: float = 1) -> tuple:
    """(mode, shots, why_full): "none" = keep the raw video as it is, "some" = draw only `shots` and splice them,
    "all" = draw the whole film, for the reason why_full (specs/050 FR-001–FR-005, research R1)."""
    rec, raw = F.build_record(doc), F.raw(doc)
    if fresh:
        return "all", [], "fresh"
    if not rec.get("reuse_key") or not raw.is_file() or rec.get("kind") not in ("render", "fix"):
        return "all", [], "no record"
    if rec.get("scale", 1) != scale:
        return "all", [], "scale changed"
    if rec.get("renderer") != "gpu":
        return "all", [], "software render"
    if rec.get("path", "remotion") != F.renderer(doc):                     # specs/082: the other path's pixels
        return "all", [], "drawn by the other path"
    if rec.get("path") == "fframes" and F.renderer(doc) == "fframes":      # specs/083: a spliced part must match
        import ffpath
        if rec.get("encoder", "x264") != ffpath.ENCODER:
            return "all", [], "drawn by the other encoder"
    if rec.get("segments_key") != F.segments_key(doc):
        return "all", [], "shot lengths changed"
    if rec["reuse_key"] != F.reuse_key(doc):
        return "all", [], "kit or shared code changed"
    if splice.frame_count(raw) != doc["timeline"]["total"]:
        return "all", [], "frame count"
    ch = changed_shots(doc)
    return ("some", ch, None) if ch else ("none", [], None)


def render(doc: dict, fresh: bool = False, scale: float = 1, log=print) -> dict:
    tl, raw = doc["timeline"], F.raw(doc)
    mode, todo_shots, why = reuse_plan(doc, fresh, scale)
    n_shots = len(F.shot_hashes(doc))
    if mode == "some":
        log(f"render: reusing {raw.name}: {len(todo_shots)} shots to draw ({', '.join(todo_shots)})")
        rec = fix(doc, todo_shots, log=log)
        rec.update({"kind": "render", "reused": n_shots - len(todo_shots), "drawn": list(todo_shots), "why_full": None})
        F.write_record(doc, rec)
        return rec
    if mode == "none":
        log(f"render: reusing {raw.name}: 0 shots to draw")
        return _keep_raw(doc, n_shots, log)
    br = _browser(doc, log)
    h = F.hashes(doc)
    work = F.out_dir(doc) / ".parts" / (h["kit_hash"] + h["film_hash"] + (f"-s{scale}" if scale != 1 else ""))
    if fresh:
        shutil.rmtree(work.parent, ignore_errors=True)
    for old in work.parent.glob("*") if work.parent.is_dir() else []:
        if old != work:
            shutil.rmtree(old, ignore_errors=True)                # parts of an older version of the code
    work.mkdir(parents=True, exist_ok=True)
    plan = parts(doc)
    todo = [(i, a, b, k) for i, (a, b, k) in enumerate(plan) if not _part_ok(work / f"p{i:04d}.mp4", b - a)]
    log(f"render: {len(plan)} parts, {len(todo)} to draw, renderer {br['renderer']} (full: {why})")
    t0 = time.time()
    for i, a, b, k in todo:
        engine.run(doc, [{"kind": "video", "from": a, "to": b - 1, "out": str(work / f"p{i:04d}.mp4"), "muted": True,
                          "keys": k, "scale": scale}], br)
        log(f"  part {i + 1}/{len(plan)} frames {a}–{b - 1} ({time.time() - t0:.0f} s)")
    video = work / "video.mp4"
    _concat([work / f"p{i:04d}.mp4" for i in range(len(plan))], video)
    check_frames(video, tl["total"])
    black = black_frames(video)
    new = work / "raw.mp4"
    snd, state, akey = sound(doc, br, work / "sound.aac", log=log)
    mux(video, snd, new)
    keep_prev(raw)
    shutil.move(str(new), str(raw))
    shutil.rmtree(work.parent, ignore_errors=True)
    old_gen = F.build_record(doc).get("frames_gen") or 0
    rec = {"kind": "render", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **h, "total": tl["total"], "shots": [],
           "renderer": "software" if br["renderer"] == "software" else "gpu", "frames_ok": True, "black": black,
           "shot_hashes": F.shot_hashes(doc), "kit_files": F.kit_hashes(doc),
           "reuse_key": F.reuse_key(doc), "segments_key": F.segments_key(doc), "scale": scale,
           "audio_key": akey, "sound": state, "reused": 0, "drawn": "all", "why_full": why, "frames_gen": old_gen + 1,
           "prev": str(raw.parent / ".prev" / raw.name) if (raw.parent / ".prev" / raw.name).is_file() else None,
           **_path_rec(br, log)}
    F.write_record(doc, rec)
    return rec


def _browser(doc: dict, log=print) -> dict:
    """engine.browser(doc), with the path and GPU logged (specs/082 FR-011); the fast path's stage times start at 0."""
    br = engine.browser(doc, log=log)
    if br.get("path") == "fframes":
        import ffpath
        for k in ffpath.STAGES:
            ffpath.STAGES[k] = 0.0
        log(f"path fframes · gpu {br['renderer']}")
    return br


def _path_rec(br: dict, log=print) -> dict:
    """The record's path, gpu and stages (data-model.md); the stages are logged at the end."""
    if br.get("path") != "fframes":
        return {"path": "remotion"}
    import ffpath
    st = ffpath.stages()
    log("stages: " + " · ".join(f"{k} {v} s" for k, v in st.items()))
    ffpath.release()
    return {"path": "fframes", "gpu": br["renderer"], "stages": st, "encoder": ffpath.ENCODER}


def _keep_raw(doc: dict, n_shots: int, log=print) -> dict:
    """Nothing to draw: the raw video stays; only a changed sound is muxed in again (its picture is copied)."""
    tl, raw = doc["timeline"], F.raw(doc)
    rec = F.build_record(doc)
    key = F.audio_key(doc)
    if key and key == rec.get("audio_key") and splice.has_audio(raw):
        log(f"sound: reused (key {key}, already in {raw.name})")
        state = "reused"
    else:
        work = F.out_dir(doc) / ".fix"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir()
        snd, state, key = sound(doc, engine.browser(doc, log=log), work / "sound.aac", log=log)
        new = work / "raw.mp4"
        mux(raw, snd, new)
        check_frames(new, tl["total"])
        keep_prev(raw)
        shutil.move(str(new), str(raw))
        shutil.rmtree(work, ignore_errors=True)
        rec["prev"] = str(raw.parent / ".prev" / raw.name)
    rec.update({"kind": "render", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **F.hashes(doc), "total": tl["total"],
                "shots": [], "audio_key": key, "sound": state, "reused": n_shots, "drawn": [], "why_full": None})
    F.write_record(doc, rec)
    return rec


def changed_shots(doc: dict) -> list:
    """Shots whose source in shots.tsx differs from the last render or fix (FR-011: fix without shot ids)."""
    old = F.build_record(doc).get("shot_hashes") or {}
    now = F.shot_hashes(doc)
    return [s for s in F.shots(doc) if s in now and old.get(s) != now[s]]


def _splice_plan(doc: dict, raw: Path, rows: list) -> list:
    """The parts a fast-path fix draws whole and splices at: parts(doc), as render made them. A master joined from
    approved parts (specs/076) starts its groups again in every part, so an edge of parts(doc) may not be a key frame there
    and the splice would encode the whole film again (specs/085): then the shot starts that are key frames are the edges."""
    plan = parts(doc)
    total = doc["timeline"]["total"]
    keys = splice.key_frames(raw, doc["timeline"].get("fps") or doc["fps"])
    need = {e for a, b, _ in plan if any(a < rb and ra < b for _, ra, rb in rows) for e in (a, b)} - {0, total}
    if need <= keys:
        return plan
    starts = sorted({0} | {s["a"] for s in doc["timeline"]["segments"] if s["a"] in keys})
    return [(a, b, []) for a, b in zip(starts, [*starts[1:], total])]


def fix(doc: dict, wanted: list, log=print) -> dict:
    tl, raw = doc["timeline"], F.raw(doc)
    if not raw.is_file():
        raise F.RmError("bad", f"no video yet ({raw.name}); run sh bin/studio remotion render {doc['dir'].name} first")
    n = splice.frame_count(raw)
    if n != tl["total"]:
        raise F.RmError("bad", f"{raw.name} has {n} frames but the timeline has {tl['total']}: shot lengths changed,"
                               f" so a fix cannot splice; run sh bin/studio remotion render {doc['dir'].name}")
    rows = F.ranges(doc, wanted)
    br = _browser(doc, log)
    work = F.out_dir(doc) / ".fix"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    t0 = time.time()
    marks = F.marks(doc)
    draw, redrawn = rows, [s for s, _, _ in rows]
    if br.get("path") == "fframes":
        # specs/082 R6: a fast-path video has key frames at its part starts, not at every shot: draw the whole parts
        # holding the shots and splice at the part edges, so every frame outside them is copied as it was
        plan = _splice_plan(doc, raw, rows)
        hit = [i for i, (a, b, _) in enumerate(plan) if any(a < rb and ra < b for _, ra, rb in rows)]
        draw = [(f"P{i}", plan[i][0], plan[i][1]) for i in hit]
        marks = [[round(a / doc["fps"], 4), round(b / doc["fps"], 4), "", f"P{i}"] for i, (a, b, _) in enumerate(plan)]
        redrawn = [s["shot"] for s in doc["timeline"]["segments"] if any(a <= s["a"] < b for _, a, b in draw)]
        log(f"fix: fast path draws whole part(s) {', '.join(f'{p} (frames {a}–{b - 1})' for p, a, b in draw)}")
    jobs = [{"kind": "video", "from": a, "to": b - 1, "out": str(work / f"{s}.mp4"), "muted": True} for s, a, b in draw]
    engine.run(doc, jobs, br, on_line=lambda o: log(f"  {Path(o['done']).stem}: {o['frames']} frames ({time.time() - t0:.0f} s)"))
    pieces = {s: (work / f"{s}.mp4", 0) for s, _, _ in draw}
    spliced = work / "spliced.mp4"
    res = splice.splice(raw, marks, pieces, spliced, crf=16)
    check_frames(spliced, tl["total"])
    new = work / "raw.mp4"
    snd, state, akey = sound(doc, br, work / "sound.aac", log=log)
    mux(spliced, snd, new)
    check_frames(new, tl["total"])
    keep_prev(raw)
    shutil.move(str(new), str(raw))
    shutil.rmtree(work, ignore_errors=True)
    rec = F.build_record(doc)
    exact = bool(res.get("exact")) if isinstance(res, dict) else False
    rk, sk = F.reuse_key(doc), F.segments_key(doc)
    rec.update({"reuse_key": rk if rec.get("reuse_key") == rk else None,          # the other shots: still the old code?
                "segments_key": sk if rec.get("segments_key") == sk else None,
                "audio_key": akey, "sound": state, "reused": len(F.shot_hashes(doc)) - len(redrawn),
                "drawn": [s for s, _, _ in rows], "why_full": None,
                "frames_gen": (rec.get("frames_gen") or 0) + (0 if exact else 1)})   # specs/050 R1 (analyze R1)
    hashes = rec.get("shot_hashes") or {}
    now = F.shot_hashes(doc)
    for s in redrawn:                       # every shot drawn again from the current code (whole parts on the fast path)
        if s in now:
            hashes[s] = now[s]
    rec.update({"kind": "fix", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **F.hashes(doc), "total": tl["total"],
                "shots": [s for s, _, _ in rows], "renderer": "software" if br["renderer"] == "software" else "gpu",
                "frames_ok": True, "shot_hashes": hashes, "exact": bool(res.get("exact")) if isinstance(res, dict) else False,
                "prev": str(raw.parent / ".prev" / raw.name), **_path_rec(br, log)})
    F.write_record(doc, rec)
    return rec


# ---------------------------------------------------------------- specs/076: video per part, master from parts
PARTS_DIR = "parts"          # out/parts/<part>.mp4 (with sound), .prev copy, .video/<part>.mp4 (picture only)


def parts_dir(doc: dict) -> Path:
    return F.out_dir(doc) / PARTS_DIR


def _range_plan(doc: dict, f0: int, f1: int, size: int = engine.PART) -> list:
    """parts() of the frames f0..f1 (inclusive): groups of whole shots, key frames at every shot start."""
    out, cur = [], None
    for s in doc["timeline"]["segments"]:
        if s["a"] < f0 or s["a"] > f1:
            continue
        if cur is None or cur[1] - cur[0] >= size:
            cur = [s["a"], s["b"], []]
            out.append(cur)
        else:
            cur[2].append(s["a"] - cur[0])
            cur[1] = s["b"]
    return [tuple(p) for p in out]


def part_sound(doc: dict, f0: int, f1: int, out: Path) -> None:
    """The voice (and the music bed, when the timeline has one) over frames f0..f1: cut from the files, no render
    and no paid service. Silence when the film has no voice yet."""
    tl = doc["timeline"]
    fps = tl.get("fps") or doc.get("fps") or 30
    t0, dur = f0 / fps, (f1 + 1 - f0) / fps
    a = tl.get("audio") or {}
    pre = doc["slug"] + "/"
    srcs = []
    for k, vol in (("voice", a.get("voiceVol", 1)), ("music", a.get("musicVol", 0.25))):
        rel = a.get(k)
        if isinstance(rel, str) and rel.startswith(pre) and (doc["dir"] / "public" / rel[len(pre):]).is_file():
            srcs.append((doc["dir"] / "public" / rel[len(pre):], vol if vol is not None else 1))
    if not srcs:
        v = doc["dir"] / "public" / "voice.wav"
        if v.is_file():
            srcs.append((v, 1))
    if not srcs:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{dur:.6f}",
                        "-c:a", "aac", "-b:a", "192k", str(out)], check=True)
        return
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for p, _ in srcs:
        cmd += ["-ss", f"{t0:.6f}", "-t", f"{dur:.6f}", "-i", str(p)]
    chains = "".join(f"[{i}:a]volume={vol},aresample=48000,apad=whole_dur={dur:.6f}[a{i}];" for i, (_, vol) in enumerate(srcs))
    mix = "".join(f"[a{i}]" for i in range(len(srcs))) + f"amix=inputs={len(srcs)}:normalize=0:duration=longest[o]"
    cmd += ["-filter_complex", chains + mix, "-map", "[o]", "-t", f"{dur:.6f}", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(out)]
    subprocess.run(cmd, check=True)


def render_clip(doc: dict, shot: str, out: Path, scale: float = 0.5) -> Path:
    """One shot as a short clip with its voice and music (GPU, software refused), for a step that shows a shot without
    a film video yet (specs/076 R11: the sample shot of an action). Nothing of the film's renders is touched."""
    (_, a, b), = F.ranges(doc, [shot])
    br = engine.browser(doc)
    if br["renderer"] == "software":
        raise F.RmError("software", "no GPU for the clip: stop and ask the owner")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        v, snd = Path(tmp) / "v.mp4", Path(tmp) / "s.aac"
        engine.run(doc, [{"kind": "video", "from": a, "to": b - 1, "out": str(v), "muted": True, "keys": [],
                          "scale": scale}], br)
        part_sound(doc, a, b - 1, snd)
        mux(v, snd, Path(tmp) / "c.mp4")
        shutil.move(str(Path(tmp) / "c.mp4"), str(out))
    return out


def render_part(doc: dict, pid: str, shots: list, log=print) -> dict:
    """Draw only the frames of one part (GPU, software refused) into out/parts/<pid>.mp4 with its voice; the previous
    copy is kept as <pid>.prev.mp4. Returns {from, to, frames, renderer, seconds}."""
    rows = F.ranges(doc, shots)
    f0, f1 = rows[0][1], rows[-1][2] - 1
    br = _browser(doc, log)
    if br["renderer"] == "software":
        raise F.RmError("software", "no GPU for the part video: stop and ask the owner")
    pd = parts_dir(doc)
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in pid)
    work = pd / f".work-{safe}"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    plan = _range_plan(doc, f0, f1)
    t0 = time.time()
    log(f"part {pid}: frames {f0}–{f1} ({f1 - f0 + 1}), {len(plan)} piece(s), renderer {br['renderer']}")
    for i, (a, b, k) in enumerate(plan):
        engine.run(doc, [{"kind": "video", "from": a, "to": b - 1, "out": str(work / f"p{i:04d}.mp4"), "muted": True,
                          "keys": k}], br)
        log(f"  piece {i + 1}/{len(plan)} frames {a}–{b - 1} ({time.time() - t0:.0f} s)")
    video = work / "video.mp4"
    _concat([work / f"p{i:04d}.mp4" for i in range(len(plan))], video)
    check_frames(video, f1 - f0 + 1)
    snd = work / "sound.aac"
    part_sound(doc, f0, f1, snd)
    new = work / "part.mp4"
    mux(video, snd, new)
    check_frames(new, f1 - f0 + 1)
    (pd / ".video").mkdir(parents=True, exist_ok=True)
    out, prev = pd / f"{safe}.mp4", pd / f"{safe}.prev.mp4"
    if out.is_file():
        shutil.move(str(out), str(prev))
    shutil.move(str(new), str(out))
    shutil.move(str(video), str(pd / ".video" / f"{safe}.mp4"))
    shutil.rmtree(work, ignore_errors=True)
    return {"from": f0, "to": f1, "frames": f1 - f0 + 1, "video": str(out.relative_to(doc["dir"])),
            "prev": str(prev.relative_to(doc["dir"])) if prev.is_file() else None,
            "renderer": "gpu", "seconds": round(time.time() - t0, 1), **_path_rec(br, log)}


def master_from_parts(doc: dict, order: list, log=print) -> dict:
    """Join the part videos (picture only, frame exact) into the raw video, as if the film was rendered whole: the
    sound is made as for a render and the build record written, so later render and fix reuse it."""
    tl, raw = doc["timeline"], F.raw(doc)
    pd = parts_dir(doc)
    files = []
    for pid in order:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in pid)
        p = pd / ".video" / f"{safe}.mp4"
        if not p.is_file():
            raise F.RmError("check", f"no video of part {pid} (sh bin/studio remotion part {doc['dir'].name} {pid})")
        files.append(p)
    work = F.out_dir(doc) / ".join"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    video = work / "video.mp4"
    _concat(files, video)
    check_frames(video, tl["total"])
    br = _browser(doc, log)
    snd, state, akey = sound(doc, br, work / "sound.aac", log=log)
    new = work / "raw.mp4"
    mux(video, snd, new)
    check_frames(new, tl["total"])
    keep_prev(raw)
    shutil.move(str(new), str(raw))
    shutil.rmtree(work, ignore_errors=True)
    old_gen = F.build_record(doc).get("frames_gen") or 0
    rec = {"kind": "render", "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **F.hashes(doc), "total": tl["total"], "shots": [],
           "renderer": "gpu", "frames_ok": True, "black": black_frames(raw), "shot_hashes": F.shot_hashes(doc),
           "kit_files": F.kit_hashes(doc), "reuse_key": F.reuse_key(doc), "segments_key": F.segments_key(doc), "scale": 1,
           "audio_key": akey, "sound": state, "reused": 0, "drawn": "parts", "why_full": None, "from_parts": list(order),
           "frames_gen": old_gen + 1,
           "prev": str(raw.parent / ".prev" / raw.name) if (raw.parent / ".prev" / raw.name).is_file() else None,
           **_path_rec(br, log)}
    F.write_record(doc, rec)
    log(f"master from parts: {len(order)} part(s) joined, {tl['total']} frames, sound {state}")
    return rec
