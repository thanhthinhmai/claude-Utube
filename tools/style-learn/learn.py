"""Style learning CLI. Called by: sh bin/studio learn <command> …   (contracts/learn-cli.md)
Exit codes: 0 done · 1 a step failed / check not passed · 2 bad usage."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sl import refset  # noqa: E402
from sl.refset import StepError, UsageError  # noqa: E402


def cmd_fetch(a):
    from sl import fetch
    deny = a.deny or []
    if a.files:
        fetch.fetch_files(a.set, a.files, a.max_seconds, deny)
    elif a.channel:
        fetch.check_count(a.count)
        fetch.fetch_urls(a.set, "channel", [a.channel], a.count, a.max_seconds, deny)
    elif a.videos:
        fetch.fetch_urls(a.set, "videos", a.videos, len(a.videos), a.max_seconds, deny)
    else:
        raise UsageError("cần một trong: --channel URL, --videos URL…, --files PATH…")
    return 0


def cmd_refetch(a):
    from sl import fetch
    return fetch.refetch(a.set, a.videos)


def cmd_strips(a):
    from sl import strips
    n = strips.strips_set(a.set, a.only)
    print(f"Strips: {n} new strip(s).")
    return 0


def cmd_depth(a):
    from sl import depth
    try:
        n = depth.depth_set(a.set, a.only)
    except depth.dm.DepthMissing as e:
        print(f"✗ {e}", file=sys.stderr)
        return 3
    print(f"Depth: {n} shot(s) measured.")
    return 0


def cmd_palette(a):
    from sl import palette
    col = palette.palette_set(a.set, a.only)
    print(f"Palette: {len(col.get('palette', []))} set colour(s), {len(col.get('by_part', []))} part(s).")
    return 0


def cmd_cuts(a):
    """specs/042 US6: list one-sided cuts, or record the owner's decision (vNN:<seconds>=keep|drop)."""
    from sl import cuts2
    data = refset.load(a.set)
    for d in a.decide or []:
        try:
            ref, val = d.split("=")
            vid, t = ref.split(":")
            t = float(t)
            assert val in ("keep", "drop")
        except (ValueError, AssertionError):
            raise UsageError(f"--decide {d}: use vNN:<seconds>=keep|drop") from None
        f = refset.profile_dir(a.set, vid) / "cut-review.json"
        if not f.exists():
            raise StepError(f"{vid}: no cut-review.json (learn shots with the second detector first)")
        doc = refset.read_json(f)
        row = next((r for r in doc["cuts"] if abs(r["t"] - t) <= cuts2.AGREE_S), None)
        if not row:
            raise StepError(f"{vid}: no one-sided cut near {t} s")
        row["decision"], row["source"] = val, "owner"
        refset.write_json(f, doc)
        print(f"✓ {vid} {row['t']} s → {val} (run learn shots {a.set} --only {vid} again to rebuild the shots)")
    if not a.decide:
        for v in data["videos"]:
            f = refset.profile_dir(a.set, v["id"]) / "cut-review.json"
            if f.exists():
                doc = refset.read_json(f)
                by = {k: sum(1 for r in doc["cuts"] if r["by"] == k) for k in ("scene", "model")}
                own = sum(1 for r in doc["cuts"] if r.get("source") == "owner")
                print(f"{v['id']}: scene-only {by['scene']} (dropped), model-only {by['model']} (kept), decided {own} · "
                      f"{', '.join(doc.get('sheets', []))}")
    return 0


def cmd_whole(a):
    refset.go_whole(a.set)
    return 0


def cmd_measure(a):
    from sl import measure
    done = measure.measure_set(a.set, a.only)
    data = refset.load(a.set)
    ok = [v for v in data["videos"] if v.get("state") in ("measured", "transcribed")]
    print(f"Đã đo mới {len(done)} video; tổng {len(ok)}/{len(data['videos'])} video có hồ sơ đo.")
    return 0 if ok else 1


def cmd_transcribe(a):
    from sl import probe, speech
    data = refset.load(a.set)
    n = 0
    for v in data["videos"]:
        path = refset.video_path(a.set, v)
        again = v.get("state") == "transcribed" and path.exists() and \
            not (refset.profile_dir(a.set, v["id"]) / "words.json").exists()      # refetched after clean (specs/023)
        if v.get("state") != "measured" and not again:
            continue
        meta = probe.probe(path)
        print(f"… chép lời {v['id']}")
        tr = speech.transcribe(path, meta, v["segments"], a.model, None if a.lang == "auto" else a.lang)
        out = refset.profile_dir(a.set, v["id"])
        refset.write_json(out / "words.json", tr)
        prof = refset.read_json(out / "video.json")
        r = speech.rate(tr["words"], tr["language"])
        if r:
            r["first_word_t"] = tr["words"][0]["start"]
            r["language"] = tr["language"]
        else:      # music or noise only: Whisper's language guess means nothing here
            r = {"words": 0, "rate": None, "unit": None, "language": None,
                 "note": tr.get("note") or "không phát hiện lời nói"}
        prof["speech"] = r
        refset.write_json(out / "video.json", prof)
        v["state"] = "transcribed"
        refset.save(a.set, data)
        n += 1
    print(f"Đã chép lời {n} video.")
    return 0


def cmd_shots(a):
    from sl import shots
    done = shots.shots_set(a.set, a.only)
    print(f"Shots: {len(done)} video(s) split (already split ones skipped).")
    return 0


def cmd_label(a):
    from sl import shots
    from filmcheck import labeler
    if a.set_label:
        for item in a.set_label:
            ref, *pairs = item.split()
            row = shots.set_label(a.set, ref, pairs)
            print(f"✓ {ref}: {row.get('scale')} · {row.get('angle')} (edited by the user)")
        return 0
    try:
        if a.pass_ == 2:
            shots.second_pass(a.set, a.sample)
        elif shots.has_strips(a.set):                 # specs/042: strips, two passes, agreement
            t = shots.label_strips_set(a.set)
            print(f"Agreement: {t['agree']}/{t['shots']} ({100 * t['agreement']:.0f} %) · review: "
                  f"references/{a.set}/profile/label-review/ ({len(t['review'])} shot(s))")
            if t["agreement"] < 0.85:
                print("! agreement under 85 %: look at the review sheets (SC-002)")
                return 3
        else:
            shots.label_set(a.set)
    except labeler.LabelError as e:
        raise StepError(str(e)) from None
    return 0


def cmd_craft_label(a):
    from sl import craftset
    from filmcheck import craftlabel
    skip = [x for x in (a.skip or "").split(",") if x]
    try:
        tot = craftset.label_set(a.set, a.force)
    except craftlabel.CraftLabelError as e:
        raise StepError(str(e)) from None
    print(f"Craft labels: {tot['shots']} shot(s) labelled now in {tot['videos']} video(s), {tot['calls']} call(s).")
    sm = craftset.summary(a.set, skip)
    if not sm["per_video"]:
        raise StepError("chưa có nhãn nào: bộ chưa có shots.json (chạy learn shots và learn label trước)")
    print("\n".join(craftset.table(sm)))
    if a.write:
        c = craftset.write_style(a.set, a.write, sm, skip)
        print(f"✓ my-styles/{a.write}/template.json → craft (action min {c['action']['min']}), EVIDENCE.md")
    return 0


def cmd_summary(a):
    from sl import summary
    s = summary.build(a.set)
    print((refset.set_dir(a.set) / "profile" / "summary.md").read_text(encoding="utf-8"))
    return 0 if s["videos_measured"] else 1


def cmd_check_names(a):
    from sl import names
    return names.cli(a.set, a.files)


def cmd_compare(a):
    from sl import compare
    if a.clip:
        return compare.clip_cli(a.set, a.clip)
    if not (a.ref and a.ours):
        raise UsageError("cần --ref và --ours (khung chứng minh), hoặc --clip (đoạn video, specs/023)")
    return compare.cli(a.set, a.ref, a.ours, a.round)


def cmd_save(a):
    from sl import save
    return save.save(a.set, a.slug, a.en, a.cn, a.based_on, a.accept_proof, a.update)


def cmd_template_check(a):
    from sl import template
    return template.cli(a.slug, a.partial)


def cmd_craft_summary(a):
    from sl import template
    s = template.craft_summary(a.set, a.parts)
    template.print_summary(s)
    return 0


def cmd_craft(a):
    from sl import craft
    try:
        return craft.craft_set(a.set, a.only, a.strips)
    except craft.CraftError as e:
        raise StepError(str(e))


def cmd_camera(a):
    """specs/039 US1: measure every reference shot's camera; --write puts the library into an existing style."""
    from sl import camlib, save
    vids = [x for x in (a.videos or "").split(",") if x] or None
    try:
        tot = camlib.camera_set(a.set, vids, a.force)
    except camlib.camtrack.TrackError as e:
        raise StepError(str(e)) from None
    except camlib.CameraError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 2
    print(f"Camera: {tot['shots']} shot(s) measured now in {tot['videos']} video(s), {tot['skipped']} skipped.")
    if tot.get("relabelled"):
        print(f"Labels joined again in {tot['relabelled']} already measured video(s).")
    for n in tot["need"]:
        print(f"! left empty until you run: {n} {a.set}")
    if a.write:
        dest = refset.root() / "my-styles" / refset.check_slug(a.write, "mã phong cách")
        if not dest.is_dir():
            raise UsageError(f"--write: chưa có my-styles/{a.write}/")
        n = save.write_camera(a.set, dest)
        if not (dest / "camera.json").exists():
            raise StepError("chưa có số đo máy quay nào để ghi")
        print(f"✓ my-styles/{a.write}/camera.json ({n} shot(s) with evidence frames)")
    if tot.get("no_shots"):                              # specs/070: a step script must not read this as done
        print(f"✗ no shot list for {', '.join(tot['no_shots'])}: run learn shots {a.set} first", file=sys.stderr)
        return 2
    return 0


def cmd_grammar(a):
    """specs/043 R6: the cutting grammar of a reference set; --write puts grammar.json into an existing style."""
    from sl import grammar
    g = grammar.learn(a.set)
    print("\n".join(grammar.lines(g)))
    if a.write:
        dest = refset.root() / "my-styles" / refset.check_slug(a.write, "mã phong cách")
        if not dest.is_dir():
            raise UsageError(f"--write: chưa có my-styles/{a.write}/")
        grammar.write(g, dest)
        print(f"✓ my-styles/{a.write}/grammar.json")
    return 0


def cmd_motion(a):
    """specs/045 US4: the four motion numbers of each reference video (for comparison; the gate's rule is the user's)."""
    from sl import motiongate as motion
    vids = [x for x in (a.videos or "").split(",") if x] or None
    try:
        doc = motion.motion_set(a.set, vids)
    except motion.mm.MeterError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.code
    s = doc["summary"]
    print(f"✓ {motion.set_file(a.set)}: median of {len(doc['videos'])} video(s): mean {s['mean']:.2f} · still "
          f"{s['still_pct'] * 100:.1f}% · shot median {s['shot_median']:.2f} · weak {s['weak_pct'] * 100:.1f}%")
    if a.write:
        dest = refset.root() / "my-styles" / refset.check_slug(a.write, "mã phong cách")
        if not dest.is_dir():
            raise UsageError(f"--write: chưa có my-styles/{a.write}/")
        print(f"✓ {motion.write_style(a.set, dest)} (to compare only; the gate keeps the user's thresholds)")
    return 0


def cmd_evidence(a):
    from sl import craft
    print(craft.evidence(a.set, a.vid, a.t, a.name))
    return 0


def cmd_sound(a):
    from sl import soundcraft
    if getattr(a, "recompute", False):
        return soundcraft.recompute_set(a.set, a.only)
    return soundcraft.sound_set(a.set, a.only)


def cmd_sfx(a):
    """specs/037: sound effects of the reference videos (two classifiers agreeing) → profile/<v>/sfx.json;
    --style writes the summary into my-styles/STYLE/template.json → sound.sfx and STYLE.md."""
    import json as _json
    from pathlib import Path as _P
    from sl import sfxlearn
    if a.file:
        if not a.words:
            print("✗ --file cần --words <words.json|segs.json>", file=sys.stderr); return 2
        wav, wf = _P(a.file), _P(a.words)
        if not wav.exists() or not wf.exists():
            print("✗ không thấy tệp âm thanh hoặc tệp từ", file=sys.stderr); return 3
        try:
            models = sfxlearn.Models()
        except sfxlearn.MissingDeps:
            print("✗ chưa cài tầng học tiếng: sh bin/studio deps sound", file=sys.stderr); return 3
        raw = _json.loads(wf.read_text(encoding="utf-8"))
        if isinstance(raw, list) and raw and "t" in raw[0] and "start" not in raw[0]:
            # sentence times only: muting the narrator needs word times, or a cheer inside a sentence is muted with it
            from sl import speech
            mix = speech.decode_16k(wav)
            dur = len(mix) / 16000
            print(f"… {wf.name} chỉ có mốc câu: chép lời lại để lấy mốc từ (faster-whisper, trên máy)")
            raw = speech.transcribe(wav, {"has_audio": True, "duration": dur}, [(0.0, dur)])
            wout = wav.with_suffix(".words.json") if not a.out else _P(a.out).with_suffix(".words.json")
            wout.write_text(_json.dumps(raw, ensure_ascii=False) + "\n", encoding="utf-8")
        words = sfxlearn.load_words(raw)
        cuts = sfxlearn.load_cuts(_json.loads(_P(a.shots).read_text(encoding="utf-8"))) if a.shots else []
        res = sfxlearn.run_file(wav, words, cuts, models, _P(a.stems) if a.stems else None)
        out = _P(a.out) if a.out else wav.with_suffix(".sfx.json")
        out.write_text(_json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        n_ok = sum(e["agree"] for e in res["events"])
        print(f"✓ {out}: {len(res['events'])} sự kiện, {n_ok} hai bộ đồng ý, {len(res['silences'])} lặng chọn")
        return 0
    if not a.set:
        print("✗ cần <set> hoặc --file", file=sys.stderr); return 2
    if not a.summary:
        rc = sfxlearn.sfx_set(a.set, a.only)
        if rc or not a.style:
            return rc
    return sfxlearn.summarize_set(a.set, a.style)


def cmd_beats(a):
    from sl import timesummary
    if a.auto:
        from sl import beats
        try:
            items = beats.beats_set(a.set, a.only)
        except beats.BeatError as e:
            print(f"✗ {e}", file=sys.stderr)
            return 1
        print(f"Beats: {sum(len(x.get('beats', [])) for x in items)} beat(s) in {len(items)} video(s).")
    probs = timesummary.check_beats(a.set)
    for x in probs:
        print(f"✗ {x}")
    if not probs:
        print("✓ beats.json đạt")
    return 1 if probs else 0


def cmd_pairs(a):
    from sl import pairs
    return pairs.cli(a.set, a.batch, a.component, a.ours, a.ref, a.notes, a.clip, a.ref_strip, a.ref_seconds)


def cmd_clean(a):
    from sl import save
    return save.clean(a.set, a.keep)


def cmd_captions(a):
    """specs/067 US1: captions from YouTube (or --vtt FILE), markers, sentences on words.json → captions.json."""
    from sl import captions
    vids = [x for x in (a.videos or "").split(",") if x] or None
    return captions.captions_set(a.set, vids, a.lang, a.vtt)


def cmd_lines(a):
    """specs/067 US1: sentences and markers per reference shot → lines.json."""
    from sl import lines
    vids = [x for x in (a.videos or "").split(",") if x] or None
    return lines.lines_set(a.set, vids)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="sh bin/studio learn", description="Học phong cách từ video tham chiếu")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="nhận video tham chiếu")
    f.add_argument("set")
    g = f.add_mutually_exclusive_group()
    g.add_argument("--channel")
    g.add_argument("--videos", nargs="+")
    g.add_argument("--files", nargs="+")
    f.add_argument("--count", type=int, default=12)
    f.add_argument("--max-seconds", type=refset.max_seconds_arg, default=refset.WHOLE,
                   help="whole (mặc định, specs/042) hoặc 30–1800 giây")
    f.add_argument("--deny", nargs="*")
    f.set_defaults(fn=cmd_fetch)

    rf = sub.add_parser("refetch", help="tải lại video của một bộ đã học, vào đúng vNN cũ (specs/023)")
    rf.add_argument("set"); rf.add_argument("--videos", nargs="+", required=True); rf.set_defaults(fn=cmd_refetch)

    sp = sub.add_parser("strips", help="dải 3–5 khung cho mỗi cảnh, để gán nhãn hai lượt (specs/042)")
    sp.add_argument("set"); sp.add_argument("--only", nargs="*"); sp.set_defaults(fn=cmd_strips)

    dp = sub.add_parser("depth", help="độ sâu đo bằng mô hình trên 3 khung mỗi cảnh (cần deps learn --depth; specs/042)")
    dp.add_argument("set"); dp.add_argument("--only", nargs="*"); dp.set_defaults(fn=cmd_depth)

    pl = sub.add_parser("palette", help="bảng màu, độ sáng từng cảnh, dải màu mỗi video (specs/042)")
    pl.add_argument("set"); pl.add_argument("--only", nargs="*"); pl.set_defaults(fn=cmd_palette)

    cu = sub.add_parser("cuts", help="cắt chỉ một bộ tách cảnh thấy: xem, hoặc --decide vNN:<giây>=keep|drop (specs/042)")
    cu.add_argument("set"); cu.add_argument("--decide", nargs="*"); cu.set_defaults(fn=cmd_cuts)

    wh = sub.add_parser("whole", help="học lại cả bộ trên toàn bộ video: sao lưu số đo cũ, đặt whole (specs/042)")
    wh.add_argument("set"); wh.set_defaults(fn=cmd_whole)

    m = sub.add_parser("measure", help="đo mọi khung của phần được đo")
    m.add_argument("set"); m.add_argument("--only", nargs="*")
    m.set_defaults(fn=cmd_measure)

    t = sub.add_parser("transcribe", help="chép lời (cần deps learn --extra)")
    t.add_argument("set"); t.add_argument("--model", default=None, help="default: the studio's model in tools/asr.json"); t.add_argument("--lang", default="auto")
    t.set_defaults(fn=cmd_transcribe)

    sh = sub.add_parser("shots", help="tách cảnh, khung giữa cảnh, độ nét, bối cảnh (specs/021)")
    sh.add_argument("set"); sh.add_argument("--only", nargs="*"); sh.set_defaults(fn=cmd_shots)

    lb = sub.add_parser("label", help="gán nhãn cỡ cảnh và góc máy bằng một lượt Claude độc lập (specs/021)")
    lb.add_argument("set"); lb.add_argument("--pass", dest="pass_", type=int, default=1, choices=(1, 2))
    lb.add_argument("--sample", type=int, default=40)
    lb.add_argument("--set", dest="set_label", action="append", metavar="'vNN:Sxxx key=value …'",
                    help="sửa tay một nhãn, ví dụ --set 'v03:S014 scale=huge angle=top'")
    lb.set_defaults(fn=cmd_label)

    cl = sub.add_parser("craft-label", help="gán nhãn hành động, ngoài trời, đồ trong tay cho mọi cảnh (specs/027)")
    cl.add_argument("set"); cl.add_argument("--force", action="store_true", help="gán lại tất cả")
    cl.add_argument("--skip", help="video không tính vào tỉ lệ, ví dụ v03,v08 (video 2D phẳng)")
    cl.add_argument("--write", metavar="STYLE", help="ghi craft vào my-styles/STYLE/template.json và EVIDENCE.md")
    cl.set_defaults(fn=cmd_craft_label)

    s = sub.add_parser("summary", help="tổng hợp cả bộ")
    s.add_argument("set"); s.set_defaults(fn=cmd_summary)

    c = sub.add_parser("check-names", help="chặn tên kênh và câu thoại nguyên văn")
    c.add_argument("set"); c.add_argument("files", nargs="+"); c.set_defaults(fn=cmd_check_names)

    k = sub.add_parser("compare", help="so khung chứng minh với khung gốc")
    k.add_argument("set"); k.add_argument("--ref"); k.add_argument("--ours")
    k.add_argument("--clip", help="đoạn video của khung chứng minh: so số đo chuyển động với kênh mẫu (specs/023)")
    k.add_argument("--round", type=int, default=1); k.set_defaults(fn=cmd_compare)

    v = sub.add_parser("save", help="lưu phong cách vào my-styles/")
    v.add_argument("set"); v.add_argument("--slug", required=True); v.add_argument("--en", required=True)
    v.add_argument("--cn", default=""); v.add_argument("--based-on", required=True)
    v.add_argument("--accept-proof", action="store_true", help="người dùng đã chấp nhận khung chứng minh chưa đạt ngưỡng")
    v.add_argument("--update", action="store_true", help="học lại một phong cách riêng đã có (giữ nhật ký sửa và phim mẫu)")
    v.set_defaults(fn=cmd_save)

    tc = sub.add_parser("template-check", help="kiểm TEMPLATE.md, template.json và nhãn luật của STYLE.md (specs/023)")
    tc.add_argument("slug"); tc.add_argument("--partial", metavar="a-b", help="chỉ kiểm mục a–b, bỏ công thức nhịp")
    tc.set_defaults(fn=cmd_template_check)

    cr = sub.add_parser("craft", help="đo máy, cử động trong cảnh, chuyển cảnh; cắt dải khung (specs/023)")
    cr.add_argument("set"); cr.add_argument("--only", nargs="*"); cr.add_argument("--strips", type=int, default=80)
    cr.set_defaults(fn=cmd_craft)

    ca = sub.add_parser("camera", help="máy quay từng shot mẫu: zoom, ease, trôi, thị sai, bố cục (specs/039)")
    ca.add_argument("set"); ca.add_argument("--videos", help="v01,v02"); ca.add_argument("--force", action="store_true")
    ca.add_argument("--write", metavar="STYLE", help="ghi thư viện vào my-styles/<STYLE>/ đã có (giữ phần khác)")
    ca.set_defaults(fn=cmd_camera)

    gr = sub.add_parser("grammar", help="ngữ pháp cắt: bước đổi cỡ, góc, khung, cặp chuyển (specs/043)")
    gr.add_argument("set"); gr.add_argument("--write", metavar="STYLE", help="ghi grammar.json vào my-styles/<STYLE>/")
    gr.set_defaults(fn=cmd_grammar)
    mo = sub.add_parser("motion", help="bốn số chuyển động mỗi video mẫu, đo như cổng chuyển động (specs/045)")
    mo.add_argument("set"); mo.add_argument("--videos", help="v01,v02")
    mo.add_argument("--write", metavar="STYLE", help="chép tóm tắt vào my-styles/<STYLE>/motion.json (chỉ để so)")
    mo.set_defaults(fn=cmd_motion)

    ev = sub.add_parser("evidence", help="trích một khung 640 px làm bằng chứng (video phải còn)")
    ev.add_argument("set"); ev.add_argument("vid"); ev.add_argument("t", type=float); ev.add_argument("--name", required=True)
    ev.set_defaults(fn=cmd_evidence)

    so = sub.add_parser("sound", help="nhịp đọc, nhạc, tiếng động (cần learn transcribe trước; specs/023)")
    so.add_argument("set"); so.add_argument("--only", nargs="*")
    so.add_argument("--recompute", action="store_true", help="lọc lại sound.json đã lưu theo đoạn đo, không cần video (specs/028)")
    so.set_defaults(fn=cmd_sound)

    sx = sub.add_parser("sfx", help="tiếng động của video mẫu, hai bộ phân loại đồng ý (cần deps sound, learn transcribe; specs/037)")
    sx.add_argument("set", nargs="?"); sx.add_argument("--only", nargs="*")
    sx.add_argument("--style", help="ghi tổng hợp vào my-styles/STYLE/template.json → sound.sfx và STYLE.md")
    sx.add_argument("--summary", action="store_true", help="chỉ tổng hợp sfx.json đã có, không chạy mô hình")
    sx.add_argument("--file", help="một tệp âm thanh/video ngoài bộ"); sx.add_argument("--words", help="words.json hoặc segs.json")
    sx.add_argument("--shots", help="mốc cắt: craft.json, shots.json hoặc danh sách giây")
    sx.add_argument("--out", help="nơi ghi kết quả (mặc định <tệp>.sfx.json)")
    sx.add_argument("--stems", help="thư mục ghi các lớp tách ra (mặc định không ghi)")
    sx.set_defaults(fn=cmd_sfx)

    bt = sub.add_parser("beats", help="nhịp kịch bản: --auto chia nhịp bằng Opus (specs/042), --check kiểm profile/beats.json (specs/023)")
    bt.add_argument("set"); bg = bt.add_mutually_exclusive_group(required=True)
    bg.add_argument("--check", action="store_true"); bg.add_argument("--auto", action="store_true")
    bt.add_argument("--only", nargs="*"); bt.set_defaults(fn=cmd_beats)

    pr = sub.add_parser("pairs", help="bảng so bộ dựng | kênh mẫu (specs/023)")
    pr.add_argument("set"); pr.add_argument("--batch", type=int, required=True, choices=(1, 2, 3, 4))
    pr.add_argument("--component", required=True); pr.add_argument("--ours", nargs="+", required=True)
    pr.add_argument("--ref", nargs="+", required=True); pr.add_argument("--notes", default="")
    pr.add_argument("--clip"); pr.add_argument("--ref-strip"); pr.add_argument("--ref-seconds", type=float)
    pr.set_defaults(fn=cmd_pairs)

    cs = sub.add_parser("craft-summary", help="gom số tay nghề của bộ: bố cục, độ sâu, ánh sáng; theo thời gian (specs/023)")
    cs.add_argument("set"); cs.add_argument("--parts", nargs="+", default=["look"], choices=("look", "time"))
    cs.set_defaults(fn=cmd_craft_summary)

    cp = sub.add_parser("captions", help="phụ đề YouTube của video mẫu, marker [music]…, câu đặt trên words.json (specs/067)")
    cp.add_argument("set"); cp.add_argument("--videos", help="v01,v02"); cp.add_argument("--lang")
    cp.add_argument("--vtt", help="đọc tệp VTT thay cho YouTube (một video)"); cp.set_defaults(fn=cmd_captions)
    ln = sub.add_parser("lines", help="câu nói và marker theo từng shot mẫu → lines.json (specs/067)")
    ln.add_argument("set"); ln.add_argument("--videos", help="v01,v02"); ln.set_defaults(fn=cmd_lines)

    d = sub.add_parser("clean", help="xoá video và âm thanh tham chiếu của bộ")
    d.add_argument("set"); d.add_argument("--keep", action="store_true"); d.set_defaults(fn=cmd_clean)

    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except UsageError as e:
        print(f"✗ {e}", file=sys.stderr); return 2
    except StepError as e:
        print(f"✗ {e}", file=sys.stderr); return 1
    except BrokenPipeError:                      # output piped into head/less and closed early
        sys.stderr.close(); return 0
    except OSError as e:
        print(f"✗ lỗi đọc/ghi file: {e}", file=sys.stderr); return 1


if __name__ == "__main__":
    sys.exit(main())
