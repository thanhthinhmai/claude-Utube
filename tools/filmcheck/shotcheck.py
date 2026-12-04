"""Tier 2: one frame per shot, frame faults and the style comparison (specs/020 US2; FR-011 – FR-014; research R5, R6).

shots.mjs draws and measures the frames in the page; this module scores them (contracts/checks.md "shots"), compares
the film with the style's measured ranges (warnings only, FR-013), draws the contact sheet and saves tiers.shots."""
import hashlib
import json
import shutil
import os
import subprocess
import tempfile
import time
from pathlib import Path

from filmcheck import focus, labeler, motioncheck, plancheck, qc, rhythm, stylerefs, tiers

HERE = Path(__file__).resolve().parent
FLAT_SHARE, FLAT_SD, TEXT_AREA = 0.60, 0.04, 0.02
DARK_P50, BLOWN_SHARE, SUB_ZONE = 0.04, 0.25, (0.82, 1.0)
SHORT_FILM = 30.0
SEC_PER_FRAME = {"gpu": 0.4, "software": 1.0}


class ShotError(Exception):
    """The frames cannot be made (exit code 2)."""


def frames_for(shots: list, cards: list) -> list:
    """[{key, shot, t, label}]: the middle of each shot, plus the middle of each card inside the shot that holds it."""
    out = []
    for s in shots:
        out.append({"key": s["id"].replace("/", "_"), "shot": s["id"], "t": round((s["t0"] + s["t1"]) / 2, 3), "label": s["id"]})
    for k in cards or []:
        mid = (k["t0"] + max(k["t0"], k.get("t1", k["t0"] + k.get("got", 0)))) / 2
        s = rhythm.shot_at(shots, mid)
        if not s:
            continue
        if abs(mid - (s["t0"] + s["t1"]) / 2) < 0.05:
            continue
        key = f"{s['id']}~{k['id']}".replace("/", "_")
        if any(f["key"] == key for f in out):
            continue
        out.append({"key": key, "shot": s["id"], "t": round(mid, 3), "label": f"{s['id']} {k['id']}"})
    return out


def _issue(rule, ref, at, measure, limit, text="", fix="", severity="block"):
    return {"tier": "shots", "ref": ref, "at": round(at, 2) if at is not None else None, "rule": rule, "severity": severity,
            "measure": measure, "limit": limit, "text": text, "fix": fix, "excepted": None}


def wmedian(pairs) -> float:
    """Median of values weighted by duration: [(value, weight)]."""
    pairs = sorted((v, w) for v, w in pairs if w > 0)
    tot = sum(w for _, w in pairs)
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= tot / 2:
            return v
    return pairs[-1][0] if pairs else 0.0


def score(frames: list, shots: list, cues, style: dict, dur: float, film_dir=None) -> tuple:
    """(issues, measures, skipped) from measured frames (see shots.mjs `measure`)."""
    flat = FLAT_SHARE
    dark = float(style.get("dark_p50") or DARK_P50)
    blown = float(style.get("blown_share") or BLOWN_SHARE)
    zone = style.get("subtitle_zone") or SUB_ZONE
    issues, skipped = [], []
    for f in frames:
        m, ref, at = f["m"], f["shot"], f["t"]
        has_text = m["text_share"] >= TEXT_AREA
        if m["blown_share"] > blown:                          # one fault per frame: blown, then dark, then flat
            issues.append(_issue("blown", ref, at, round(m["blown_share"], 2), blown, fix="bring the highlights down"))
        elif m["content_p50"] < dark and not has_text:
            issues.append(_issue("dark", ref, at, round(m["content_p50"], 3), dark, fix="light the shot"))
        elif (m["dominant_share"] > flat or m["luma_sd"] < FLAT_SD) and not has_text:   # US2 AC4: a card is content
            issues.append(_issue("flat", ref, at, round(max(m["dominant_share"], 0), 2), flat,
                                 text=f"one colour covers {m['dominant_share']:.0%}, luma spread {m['luma_sd']:.3f}",
                                 fix="move the camera out of the object, or add the shot as an exception"))
        elif f.get("focus") is not None and f["focus"]["focused_share"] == 0 and not has_text:   # specs/021 FR-011
            issues.append(_issue("blurred", ref, at, f["focus"]["focused_share"], f"> 0 of 12 tiles sharp",
                                 text=f"sharpest tile {f['focus']['sharpest']} (sharp from {focus.FOCUS_T:g})",
                                 fix="put the subject in focus (focus distance, aperture), or add the shot as an exception"))
        cue_on = any(a <= at < b for a, b, _ in cues or [])
        if cue_on:
            H = 540
            for b in f["texts"]:
                if b["y1"] / H > zone[0] and b["y0"] / H < zone[1]:
                    issues.append(_issue("text_over_subtitle", ref, at, round(b["y1"] / H, 2), zone[0],
                                         text=str(b["text"])[:30], fix="move the text above the subtitle band"))
                    break
    # missing glyphs: every on-screen text and subtitle
    texts = sorted({str(b["text"]) for f in frames for b in f["texts"]} | {str(c[2]) for c in cues or []})
    glyphs, fonts_ok = qc.missing_glyphs(Path(film_dir or "."), texts) if texts else ([], True)
    for g in glyphs:
        f = next((f for f in frames if any(g["char"] in str(b["text"]) for b in f["texts"])), None)
        issues.append(_issue("missing_glyph", f["shot"] if f else "subtitles", f["t"] if f else None, g["codepoint"], "a font",
                             text=g["text"], fix="use a font that has the character"))
    if not fonts_ok:
        skipped.append("fonts: fontconfig is not installed, missing glyphs not checked")
    # the style (warnings): duration-weighted medians of the mid-shot frames
    mids = [f for f in frames if "~" not in f["key"]]
    by = {s["id"]: s["t1"] - s["t0"] for s in shots}
    meas = {"frames": len(frames), "luma_p50": round(wmedian((f["m"]["luma_mean"], by.get(f["shot"], 0)) for f in mids), 3),
            "saturation_p50": round(wmedian((f["m"]["sat_p50"], by.get(f["shot"], 0)) for f in mids), 3),
            "cuts_per_min": round((len(shots) - 1) / (dur / 60), 1) if dur > 0 else 0}
    if not stylerefs.has_ranges(style):
        skipped.append("style: no measurements (no EVIDENCE.md ranges or qc.json), style comparison skipped")
    else:
        meas["style_source"] = style.get("source")
        for key, rule in (("luma_p50", "style_luma"), ("saturation_p50", "style_saturation"), ("cuts_per_min", "style_cuts_per_min")):
            rng = style.get(key)
            if not rng:
                continue
            if key == "cuts_per_min" and dur < SHORT_FILM:
                skipped.append("style cuts per minute: the film is under 30 s")
                continue
            v = meas[key]
            if not (rng[0] <= v <= rng[1]):
                issues.append(_issue(rule, "film", None, v, f"{rng[0]:g}–{rng[1]:g}", severity="warn",
                                     fix="match the style, or accept with a reason (qc accept-style)"))
    return issues, meas, skipped


def _node(args, timeout):
    p = subprocess.run(["node", *map(str, args)], capture_output=True, text=True, timeout=timeout)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise ShotError(f"the frames could not be made: {(p.stderr or p.stdout).strip()[-400:]}") from None


FRAMES_V = 1


def _sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""


def _rm_base(d: Path, st: dict, inp: dict, style: dict, tpl, labels=False) -> str:
    """specs/050 R4: everything a Remotion film's qc frames depend on but the shot code: the shared picture code,
    the plan input, the style, the voice and words, the drawing mode and (video mode) the frames generation."""
    h = hashlib.sha256()
    keep = {k: v for k, v in inp.items() if k != "fingerprint"}
    mode, gen = (None, None) if labels else (st.get("mode"), st.get("frames_gen"))   # specs/051: labels need no mode
    for part in (st.get("reuse_key"), mode, gen, FRAMES_V, labeler.version()):
        h.update(json.dumps(part).encode() + b"\0")
    for part in (keep, style, tpl):
        h.update(json.dumps(part, sort_keys=True, ensure_ascii=False, default=str).encode() + b"\0")
    for f in (d / "public" / "voice.wav", d / "episode" / "words.json"):
        h.update(_sha_file(f).encode() + b"\0")
    return h.hexdigest()[:16]


def _mode_kind(mode) -> str:
    """specs/051: frames cut from the raw video ("video") or drawn by Remotion ("still": gpu or software)."""
    return "video" if mode == "video" else "still"


def _sha_img(d: Path, f) -> str:
    p = Path(f) if f and Path(f).is_absolute() else Path(d) / (f or "")
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if f else ""
    except OSError:
        return ""


def _mode_copy(d: Path, f: str, kind: str) -> Path:
    """specs/051 R2: this mode's own copy of a frame picture (.check/shots/.mode-<kind>/…): a frame cut from the video
    and the same frame drawn by Remotion differ byte for byte, and both modes write the shared .check/shots/."""
    p = Path(f) if Path(f).is_absolute() else Path(d) / f
    out = Path(d) / ".check" / "shots"
    try:
        rel = p.resolve().relative_to(out.resolve())
    except ValueError:
        rel = Path(p.name)
    return out / f".mode-{kind}" / rel


def _restore(d: Path, f: dict, kind: str) -> bool:
    """Put this mode's copy of the picture back when the other mode drew over it. True when the copy matched."""
    c = _mode_copy(d, f["file"], kind)
    if not f.get("file") or _sha_img(d, str(c)) != f["sha"]:
        return False
    dst = Path(f["file"]) if Path(f["file"]).is_absolute() else Path(d) / f["file"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(c, dst)
    return True


def _read_baseline(out: Path, kind) -> dict:
    """specs/051 R1, R3: this mode's baseline, else the one shared file of specs/050 when it was made in this mode."""
    for name, check in ((f"frames-{kind}.json", False), ("frames.json", True)):
        try:
            old = json.loads((out / name).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not check or _mode_kind(old.get("mode")) == kind:
            return old
    return {}


def _incremental(d: Path, inp: dict, shots: list, style: dict, tpl, say) -> dict:
    """{base, shot_hashes, mode, redo (set or None), old}: redo None = measure every shot (specs/050 FR-010)."""
    from filmcheck import rmfilm
    try:
        st = rmfilm.state(d)
    except RuntimeError as e:
        say(f"  incremental: off ({e})")
        return {"base": None, "shot_hashes": {}, "mode": None, "redo": None, "old": None}
    ctx = {"base": _rm_base(d, st, inp, style, tpl), "label_base": _rm_base(d, st, inp, style, tpl, labels=True),
           "shot_hashes": st.get("shot_hashes") or {}, "mode": st.get("mode"), "redo": None, "old": None}
    old = _read_baseline(d / ".check" / "shots", ctx["mode"])
    if not old or old.get("version") != FRAMES_V or old.get("base") != ctx["base"] or not old.get("frames"):
        return ctx
    ids = [s["id"] for s in shots]
    oh, nh = old.get("shot_hashes") or {}, ctx["shot_hashes"]
    changed = {s for s in ids if s not in oh or oh.get(s) != nh.get(s)}
    for f in old["frames"] + (old.get("motion") or []):    # specs/051 FR-007: the picture on disk is the one measured
        if f.get("sha") and _sha_img(d, f.get("file")) != f["sha"] and not _restore(d, f, ctx["mode"]):
            changed.add(f["shot"])
    redo = set(changed)
    for i, s in enumerate(ids):
        if s in changed:
            redo.update(ids[max(0, i - 1):i + 2])
    have = {f["key"] for f in old["frames"]} | {f["key"] for f in old.get("motion") or []}
    ctx.update(redo=redo, old=old, have=have)
    return ctx


def run(film_dir: Path, lib, say=print, full: bool = False) -> dict:
    t0 = time.time()
    d = Path(film_dir)
    fp = tiers.fingerprint(d)
    try:
        inp = plancheck.read_input(d, lib, fp)
    except plancheck.PlanError as e:
        raise ShotError(str(e)) from None
    dur, shots = inp["dur"], inp["shots"]
    if not shots:                                   # no shot list: a frame every 3 s
        n = max(1, int(dur // 3))
        shots = [{"id": f"t{i * 3:05.1f}", "t0": i * 3.0, "t1": min(dur, i * 3.0 + 3)} for i in range(n)]
    frames = frames_for(shots, inp.get("cards"))
    tpl = motioncheck.template_of(d)                 # specs/023: frames inside each shot for the motion rules
    mframes = motion_frames(shots) if tpl else []
    style = stylerefs.load(d)
    rm = inp.get("engine") == "remotion"
    inc = _incremental(d, inp, shots, style, tpl, say) if rm else None
    if inc:
        inc["full"] = full                           # specs/051: --full labels every shot again
    redo = inc["redo"] if inc and not full else None
    if redo is not None and not all(f["key"] in inc["have"] for f in frames + mframes if f["shot"] not in redo):
        redo = None                                  # a frame the last run did not measure (cards moved): measure all
    dframes = frames if redo is None else [f for f in frames if f["shot"] in redo]
    dmotion = mframes if redo is None else [f for f in mframes if f["shot"] in redo]
    mode = os.environ.get("STUDIO_RENDER_MODE") or "software"
    say(f"  {len(dframes)} frames · {mode} · ≈ {len(dframes) * SEC_PER_FRAME.get(mode, 1.0):.0f} s")
    if redo is not None:
        say(f"  incremental: {len({f['shot'] for f in dframes})} shots redrawn ({', '.join(sorted(redo, key=_shot_order(shots)))}),"
            f" {len(shots) - len(redo & {s['id'] for s in shots})} reused")
    out = d / ".check" / "shots"
    out.mkdir(parents=True, exist_ok=True)
    drop = None if redo is None else {f["key"] for f in dframes + dmotion}
    for f in out.glob("*.jpg"):                      # sheets always; frames all, or only those drawn again
        if drop is None or f.stem in drop or f.name.startswith(("sheet-", "label-sheet")):
            f.unlink()
    if (out / "motion").is_dir():
        for f in (out / "motion").glob("*.jpg"):
            if drop is None or f.stem in drop:
                f.unlink()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"frames": dframes, "out": str(out), "w": 960, "h": 540, "motion": dmotion}, fh)
        job = fh.name
    try:
        if rm:                                       # specs/044: Remotion draws the frames, the page only measures them
            from filmcheck import rmfilm
            try:
                drawn = rmfilm.frames(d, {"frames": dframes, "motion": dmotion, "out": str(out), "w": 960})
            except RuntimeError as e:
                raise ShotError(f"Remotion could not draw the frames: {e}") from None
            if drawn.get("redrawn"):                 # specs/053
                say(f"  redrawn {len(drawn['redrawn'])} blank frame(s) in a new browser: {', '.join(drawn['redrawn'][:12])}"
                    + (" …" if len(drawn["redrawn"]) > 12 else ""))
            if drawn.get("still_blank"):
                say(f"  ! still blank after 3 draws (look at them): {', '.join(drawn['still_blank'])}")
            if redo is not None and drawn["mode"] != inc["old"].get("mode"):
                say(f"  incremental: frames drawn as {drawn['mode']}, last run {inc['old'].get('mode')}: measuring all")
                return run(film_dir, lib, say, full=True)
            if dframes or dmotion:
                with open(job, "w") as fh:
                    json.dump({"frames": drawn["frames"], "motion": drawn["motion"], "out": str(out), "w": 960, "h": 540,
                               "given": True}, fh)
                got = _node([HERE / "shots.mjs", d, job], timeout=7200)
            else:
                got = {"frames": [], "motion": []}
            got.update(mode=drawn["mode"], renderer=drawn["renderer"])
        else:
            got = _node([HERE / "shots.mjs", d, job], timeout=7200)
        for f in got["frames"]:                          # specs/021: the shared focus measure
            try:
                f["focus"] = focus.measure(f["file"])
            except focus.FocusError:
                f["focus"] = None
        if redo is not None:                             # specs/050: the other shots' measures from the last run
            new = {f["key"]: f for f in got["frames"]}
            newm = {f["key"]: f for f in got.get("motion") or []}
            oldf = {f["key"]: f for f in inc["old"]["frames"]}
            oldm = {f["key"]: f for f in inc["old"].get("motion") or []}
            got["frames"] = [new.get(f["key"]) or oldf[f["key"]] for f in frames]
            got["motion"] = [newm.get(f["key"]) or oldm[f["key"]] for f in mframes]
        issues, meas, skipped = score(got["frames"], shots, inp.get("cues"), style, dur, film_dir=d)
        meas["render"] = {"mode": got.get("mode"), "renderer": got.get("renderer")}
        mids = [f for f in got["frames"] if "~" not in f["key"]]
        g_issues, g_meas, g_skipped, labels = shot_grammar(d, fp, job, out, mids, shots, style, say,
                                                           inc=dict(inc, redo=redo) if inc else None)
        issues += g_issues
        skipped += g_skipped
        meas.update(g_meas)
        m_issues, m_meas, m_skipped = motion_rules(tpl, shots, got.get("motion") or [], inp.get("cast") or {}, labels,
                                                   {f["shot"]: f.get("focus") for f in mids}, dur)
        issues += m_issues
        skipped += m_skipped
        meas.update(m_meas)
        exc = tiers.load_exceptions(d)
        tiers.apply_exceptions(issues, exc)
        bad = {i["ref"] for i in issues if i["severity"] == "block" and not i.get("excepted")}
        marks = {f["key"]: True for f in frames if f["shot"] in bad}
        for f in frames:                                 # FR-014: the sheet shows each shot's labels
            lab = labels.get(f["shot"])
            if lab and "~" not in f["key"]:
                f["label"] = f"{f['shot']} · {lab['scale'].upper()} · {lab['angle']}"
        with open(job, "w") as fh:
            json.dump({"frames": frames, "out": str(out), "sheet": {"marks": marks, "cols": 6, "per": 48}}, fh)
        sheets = _node([HERE / "shots.mjs", d, job], timeout=1800).get("sheets", [])
    finally:
        os.unlink(job)
    meas["sheets"] = [str(Path(s).relative_to(d)) for s in sheets]
    meas["per_frame"] = [{"key": f["key"], "shot": f["shot"], "t": f["t"], **{k: round(v, 4) if isinstance(v, float) else v
                                                                           for k, v in f["m"].items()}} for f in got["frames"]]
    if redo is not None:
        meas["incremental"] = {"redrawn": sorted({f["shot"] for f in dframes}, key=_shot_order(shots)),
                               "reused": len(shots) - len({f["shot"] for f in dframes})}
    if rm and inc and inc.get("base") and _mode_kind(got.get("mode")) == inc.get("mode"):
        # specs/050: what the next run may keep; specs/051: one baseline per mode, each frame with its picture's hash
        keep = lambda fs: [dict(f, sha=_sha_img(d, f.get("file"))) for f in fs]  # noqa: E731
        for f in got["frames"] + (got.get("motion") or []):
            src = Path(f["file"]) if Path(f["file"]).is_absolute() else d / f["file"]
            if src.is_file():
                c = _mode_copy(d, f["file"], inc["mode"])
                c.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, c)
        (out / f"frames-{inc['mode']}.json").write_text(json.dumps(
            {"version": FRAMES_V, "base": inc["base"], "mode": got.get("mode"), "shot_hashes": inc["shot_hashes"],
             "frames": keep(got["frames"]), "motion": keep(got.get("motion") or [])}, ensure_ascii=False),
            encoding="utf-8")
        (out / "frames.json").unlink(missing_ok=True)
    res = tiers.result("shots", issues, meas, skipped, time.time() - t0, fp, exceptions=exc)
    tiers.save_tier(d, "shots", res)
    return tiers.load_tier(d, "shots")


def preview(film_dir: Path, lib, ids: list) -> list:
    """specs/026 R10: draw the frames of a few shots again into .check/shots/ (to look at after an edit). No tier
    result is written: the shots review still needs a full `qc shots` on the current film. Returns the files."""
    d = Path(film_dir)
    try:
        inp = plancheck.read_input(d, lib, tiers.fingerprint(d))
    except plancheck.PlanError as e:
        raise ShotError(str(e)) from None
    want = set(ids)
    shots = [s for s in inp["shots"] if s["id"] in want]
    missing = want - {s["id"] for s in shots}
    if missing:
        raise ShotError(f"no shot {', '.join(sorted(missing))} in the film's shot list")
    inside = lambda k: any(s["t0"] <= (k["t0"] + max(k["t0"], k.get("t1", k["t0"]))) / 2 < s["t1"] for s in shots)  # noqa: E731
    frames = frames_for(shots, [k for k in inp.get("cards") or [] if inside(k)])   # only the cards of these shots
    out = d / ".check" / "shots"
    out.mkdir(parents=True, exist_ok=True)
    if inp.get("engine") == "remotion":             # specs/044
        from filmcheck import rmfilm
        try:
            return [str(Path(f["file"]).relative_to(d)) for f in rmfilm.frames(d, {"frames": frames, "out": str(out), "w": 960})["frames"]]
        except RuntimeError as e:
            raise ShotError(str(e)) from None
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
        json.dump({"frames": frames, "out": str(out), "w": 960, "h": 540}, fh)
        job = fh.name
    try:
        got = _node([HERE / "shots.mjs", d, job], timeout=1800)
    finally:
        os.unlink(job)
    return [str(Path(f["file"]).relative_to(d)) for f in got["frames"]]


MOTION_AT = (0.2, 0.4, 0.6, 0.8)


def motion_frames(shots: list) -> list:
    """[{key, shot, t}]: four frames inside each shot (specs/023 FR-012), for the motion rules."""
    return [{"key": f"{s['id'].replace('/', '_')}-m{k}", "shot": s["id"], "t": round(s["t0"] + (s["t1"] - s["t0"]) * a, 3)}
            for s in shots for k, a in enumerate(MOTION_AT)]


def motion_rules(tpl, shots: list, mframes: list, cast: dict, labels: dict, focus_of: dict, dur: float) -> tuple:
    """still_person (block): people, a still camera, nothing moving, at least still_person_min_s long;
    style_person_motion (warn): the film's dead time over the style's; style_depth (warn): a shot's sharp share outside
    its scale's range. (issues, measures, skipped)"""
    if not tpl:
        return [], {}, ["motion: the style has no template.json, skipped"]
    mo = tpl.get("motion") or {}
    min_s = float(mo.get("still_person_min_s") or 2.0)
    by = {}
    for f in mframes:
        by.setdefault(f["shot"], []).append(f["file"])
    issues, rows, skipped = [], [], []
    estimated = not cast
    if estimated:
        skipped.append("motion: the page has no window.CAST; people estimated from the labels (every shot but insert)")
    for s in shots:
        files = by.get(s["id"]) or []
        if len(files) < 2:
            continue
        try:
            m = motioncheck.shot_motion(files, gap=(s["t1"] - s["t0"]) * (MOTION_AT[1] - MOTION_AT[0]))
        except motioncheck.MotionError as e:
            return [_issue("motion_unchecked", "film", None, "not measured", "craft.py", fix=str(e))], {}, skipped
        n = cast.get(s["id"]) if not estimated else (0 if (labels.get(s["id"]) or {}).get("scale") in ("insert", None) else 1)
        row = {"id": s["id"], "t0": s["t0"], "t1": s["t1"], "cast": n or 0, **m}
        rows.append(row)
        if motioncheck.dead(row, min_s):
            issues.append(_issue("still_person", s["id"], s["t0"], "nothing moves", f"a shot ≥ {min_s:g} s with people moves",
                                 text=f"{s['t1'] - s['t0']:.1f} s, still camera",
                                 fix="add an act (gesture, expression, head tilt), talk, or a camera move (move)"))
    dead_t = sum(r["t1"] - r["t0"] for r in rows if motioncheck.dead(r, min_s))
    meas = {"motion": {"shots": rows, "dead_share": round(dead_t / dur, 3) if dur else None, "people": "estimated" if estimated else "CAST"}}
    mx = mo.get("dead_share_max")
    if mx is not None and dur and dead_t / dur > mx:
        issues.append(_issue("style_person_motion", "film", None, round(dead_t / dur, 3), f"≤ {mx:g}", severity="warn",
                             fix="give the still shots with people something to do"))
    fr = (tpl.get("framing") or {}).get("by_scale") or {}
    for s in shots:
        sc = (labels.get(s["id"]) or {}).get("scale")
        f = focus_of.get(s["id"])
        rng = (fr.get(sc) or {}).get("focused_share")
        if not (sc and f and rng):
            continue
        v = f["focused_share"]
        if v < rng[0] - 0.17 or v > rng[1] + 0.17:      # one tile of twelve either side of the style's p25–p75
            issues.append(_issue("style_depth", s["id"], s["t0"], v, f"{rng[0]:g}–{rng[1]:g} for {sc}", severity="warn",
                                 fix="blur more of the frame (a wider aperture, focus on the face)" if v > rng[1]
                                 else "keep more of the frame sharp"))
    return issues, meas, skipped


def _gissue(rule, ref, measure, limit, ids=(), fix="", severity="warn"):
    i = _issue(rule, ref, None, measure, limit, text=(" ".join(ids[:12]) + (" …" if len(ids) > 12 else "")) if ids else "",
               fix=fix, severity=severity)
    i["shots"] = list(ids)
    return i


def _rng(r) -> str:
    return f"{r[0]:g}–{r[1]:g}"


def _shot_order(shots: list):
    pos = {s["id"]: i for i, s in enumerate(shots)}
    return lambda sid: pos.get(sid, len(pos))


def shot_grammar(d: Path, fp: str, job: str, out: Path, mids: list, shots: list, style: dict, say, inc=None) -> tuple:
    """specs/021 FR-010, FR-012, FR-013: labels from the independent labeler (kept per source), the film's shot
    grammar, and warnings against the style's ranges with the shots concerned. (issues, measures, skipped, labels)"""
    issues, skipped, meas = [], [], {}
    sg = style.get("shot_grammar") or {}
    lf = d / ".check" / "labels.json"
    labels, info = {}, {}
    try:
        old = json.loads(lf.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    base, hashes = (inc or {}).get("base"), (inc or {}).get("shot_hashes") or {}
    lbase = (inc or {}).get("label_base")
    keep = {}                                    # specs/050: labels of shots whose picture did not change
    # specs/051: a shot's labels do not depend on how its frame was made (cut from the video or drawn), so they are kept
    # across modes (label_base has no mode), and in a run that measures all because this mode had no baseline yet
    if inc and lbase and old.get("label_base") == lbase and not inc.get("full") and \
            old.get("labeler") == labeler.version() and old.get("labels"):
        oh, redo = old.get("shot_hashes") or {}, inc.get("redo") or set()
        keep = {s: v for s, v in old["labels"].items()
                if s not in redo and oh.get(s) and oh.get(s) == hashes.get(s)}
    todo = [f for f in mids if f["shot"] not in keep]
    if old.get("fingerprint") == fp and old.get("labeler") == labeler.version() and old.get("labels"):
        labels, info = old["labels"], {"reused": True, "model": old.get("model")}
        say("  labels: reused")
        if base and old.get("base") != base:
            lf.write_text(json.dumps({**old, "base": base, "label_base": lbase, "shot_hashes": hashes}, ensure_ascii=False),
                          encoding="utf-8")
    elif keep and not todo:
        labels, info = {s: keep[s] for s in (f["shot"] for f in mids) if s in keep}, {"reused": True, "model": old.get("model")}
        say(f"  labels: 0 relabelled, {len(labels)} reused")
        lf.write_text(json.dumps({**old, "fingerprint": fp, "base": base, "label_base": lbase, "shot_hashes": hashes,
                                  "labels": labels},
                                 ensure_ascii=False), encoding="utf-8")
    else:
        try:
            with open(job, "w") as fh:
                json.dump({"frames": [{**f, "label": f["shot"]} for f in todo], "out": str(out),
                           "sheet": {"marks": {}, "cols": 6, "per": 48, "prefix": "label-sheet"}}, fh)
            sheets = _node([HERE / "shots.mjs", d, job], timeout=1800).get("sheets", [])
            ids = [f["shot"] for f in todo]
            groups = [(sh, ids[k * 48:(k + 1) * 48]) for k, sh in enumerate(sheets)]
            van = labeler.vanish_hints({f["shot"]: f["file"] for f in todo if f.get("file")})    # specs/038
            got = labeler.label(groups, {f["shot"]: {**(f.get("focus") or {}), "vanish": van.get(f["shot"])} for f in todo})
            for sid, v in van.items():
                if sid in got["labels"]:
                    got["labels"][sid]["vanish"] = v
                    got["labels"][sid]["check"] = labeler.vanish_disagrees(got["labels"][sid], v)
            labels = {**keep, **got["labels"]}
            info = {"reused": False, "model": got["model"], "calls": got["calls"], "usage": got["usage"]}
            if keep:
                info["kept"] = len(keep)
            lf.write_text(json.dumps({"fingerprint": fp, "labeler": labeler.version(), "model": got["model"], "at": tiers.now(),
                                      "base": base, "label_base": lbase, "shot_hashes": hashes, "labels": labels},
                                     ensure_ascii=False), encoding="utf-8")
            say(f"  labels: {len(got['labels'])} relabelled, {len(keep)} reused · {got['model']} · {len(sheets)} sheet(s)"
                if keep else f"  labels: {len(labels)} shots · {got['model']} · {len(sheets)} sheet(s)")
        except (labeler.LabelError, ShotError) as e:
            issues.append(_gissue("shot_grammar_unchecked", "film", "not labelled", "labels",
                                  fix=f"the labeler could not run ({e}); run qc shots again, or accept with a reason"))
            return issues, {"labels": {"error": str(e)}}, skipped, {}
    focus_of = {f["shot"]: f.get("focus") for f in mids}
    rows = [{"id": s["id"], "t0": s["t0"], "t1": s["t1"], "set": s.get("set") or None, "focus": focus_of.get(s["id"]),
             **(labels.get(s["id"]) or {})} for s in shots]
    g = labeler.grammar(rows)
    meas["labels"] = info
    meas["shot_grammar"] = g
    if not stylerefs.has_shot_grammar(style):
        skipped.append("shot grammar: the style has no measurements (shots.json), skipped")
        return issues, meas, skipped, labels
    length = {r["id"]: r["t1"] - r["t0"] for r in rows}
    by_scale = {}
    for r in rows:
        if r.get("scale"):
            by_scale.setdefault(r["scale"], []).append(r["id"])
    over = max(((k, (g["scale_share"].get(k) or 0) - (sg["scale_share"].get(k) or [0, 1])[1]) for k in sg.get("scale_share", {})),
               key=lambda kv: kv[1], default=(None, 0))[0]
    for key, film, ref, rule in (("scale", g["scale_share"], sg.get("scale_share") or {}, "style_scale_"),
                                 ("angle", g["angle_share"], sg.get("angle_share") or {}, "style_angle_")):
        for k, r in ref.items():
            v = film.get(k)
            if v is None or r[0] <= v <= r[1]:
                continue
            if v < r[0]:
                pool = sorted(by_scale.get(over, []) if key == "scale" else [x["id"] for x in rows if x.get("angle") == "eye"],
                              key=lambda i: -length[i])[:5]
                fix = f"too few {k}: change some of these shots to {k}"
            else:
                pool = [x["id"] for x in rows if x.get(key) == k]
                fix = f"too many {k}: change some of these shots"
            issues.append(_gissue(rule + k, "film", v, _rng(r), pool, fix))
    if sg.get("scale_change_share") and g["scale_change_share"] is not None:
        r = sg["scale_change_share"]
        if g["scale_change_share"] < r[0]:
            same = [b["id"] for a, b in zip(rows, rows[1:]) if a.get("scale") and a.get("scale") == b.get("scale")
                    and a["scale"] not in ("insert", "unknown")]
            issues.append(_gissue("style_scale_change", "film", g["scale_change_share"], _rng(r), same,
                                  "cut between different scales more often (these shots repeat the scale before them)"))
        elif g["scale_change_share"] > r[1]:
            issues.append(_gissue("style_scale_change", "film", g["scale_change_share"], _rng(r), [],
                                  "the style keeps the same scale across a cut more often: let some neighbouring shots share a scale"))
    if sg.get("longest_same_scale_max"):
        for run in labeler.runs(rows):
            if len(run) > sg["longest_same_scale_max"]:
                issues.append(_gissue("style_same_scale_run", run[0], len(run), f"≤ {sg['longest_same_scale_max']}", run,
                                      "break the run with a shot of another scale"))
    if sg.get("focused_share_p50") and g["focused_share_p50"] is not None:
        r = sg["focused_share_p50"]
        if not (r[0] <= g["focused_share_p50"] <= r[1]):
            pool = sorted((x for x in rows if x.get("focus")), key=lambda x: x["focus"]["focused_share"])[:5]
            issues.append(_gissue("style_focus", "film", g["focused_share_p50"], _rng(r), [x["id"] for x in pool],
                                  "match the style's depth of field"))
    if sg.get("top_set_share_max") and g["top_set_share"] is not None and g["top_set_share"] > sg["top_set_share_max"]:
        sets = [x.get("set") for x in rows if x.get("set")]
        top = max(set(sets), key=sets.count)
        issues.append(_gissue("style_top_set", "film", g["top_set_share"], f"≤ {sg['top_set_share_max']:g}",
                              [x["id"] for x in rows if x.get("set") == top], f"too many shots in one place ({top})"))
    return issues, meas, skipped, labels


def accept_style(film_dir: Path, reason: str) -> dict:
    reason = (reason or "").strip()
    if not reason:
        raise tiers.TierError("accepting the style warnings needs a reason (--reason \"…\")")
    if len(reason) > tiers.REASON_MAX:
        raise tiers.TierError(f"the reason is {len(reason)} characters; at most {tiers.REASON_MAX}")
    r = tiers.load_tier(film_dir, "shots")
    if not r or not any(i["severity"] == "warn" for i in r["issues"]):
        raise tiers.TierError("there is no open style warning (run: sh bin/studio qc shots <film>)")
    from filmcheck import report
    report.update(film_dir, lambda x: x["tiers"]["shots"].update(style_accept={"reason": reason, "at": tiers.now()}))
    return tiers.load_tier(film_dir, "shots")
