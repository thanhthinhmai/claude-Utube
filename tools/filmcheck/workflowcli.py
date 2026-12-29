"""sh bin/studio design … · video … · workflow … (specs/076 contracts/cli.md).

Exit codes: 0 done · 1 checks not passed (the reason is printed) · 2 bad input · 3 no GPU, or drawn in software (stop
and ask the owner) · 4 the notes changed since they were read."""
import json
import sys
from pathlib import Path


def _list(text):
    return [s.strip().upper() for s in str(text).split(",") if s.strip()] if text else None


def _names(text):
    """Action names as written (lowercase; _list is for shot and scene ids)."""
    return [s.strip() for s in str(text).split(",") if s.strip()] if text else None


def _at(text):
    if not text:
        return None, None
    try:
        x, y = (float(v) for v in str(text).split(","))
    except ValueError:
        raise SystemExit("✗ --at x,y in percent of the picture (0–100)") from None
    return x, y


MARK = {"approved": "✓", "stale": "↻", "waiting": "…", "ready": "•", "not_reached": "∅", "soon": "·", "skipped": "-",
        "off": "-", "rejected": "✗"}


def _err(e) -> int:
    print(f"✗ {getattr(e, 'message', e)}", file=sys.stderr)
    return e.exit_code() if hasattr(e, "exit_code") else 1


def _print_notes(book: dict, key_name: str) -> None:
    for key, ns in (book.get(key_name) or {}).items():
        for n in (ns.get("notes") or [] if isinstance(ns, dict) else ns):
            if n.get("done"):
                continue
            where = f" @ {n['t']}s ({n.get('shot')})" if "t" in n else ""
            print(f"• {n['id']} {key}{where} [{n.get('x')},{n.get('y')}] {n.get('text')}")
            for im in n.get("images") or []:
                print(f"    picture: {im}")
            if n.get("reply"):
                print(f"    reply: {n['reply']}")


def cmd_design(a) -> int:
    from filmcheck import design, designsuggest
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "suggest":
            f = designsuggest.suggest(d, a.write, a.force)
            for g in ("cast", "sets", "props"):
                print(f"{design.LABEL[g]} ({len(f[g]) + len(f['stage'].get(g, []))}):")
                for r in f[g] + f["stage"].get(g, []):
                    extra = r.get("expressions") or ([v for v in r.get("variants") or [] if v != "day"])
                    print(f"  {r['item']:<18} {len(r['uses']):>3} shots" + (f" · {', '.join(extra)}" if extra else ""))
            if a.write:
                print(f"✓ wrote episode/design.tsx and design/plan.json: check every sheet, then sh bin/studio design build {d.name}")
            return 0
        if a.cmd == "build":
            r = design.build(d, _list(a.sheets), a.sheet_group, force=a.force)
            for s in r["unchanged"]:
                print(f"= {s} unchanged")
            for s, names in r["skipped"].items():
                shots = [n[6:] for n in names if n.startswith("stage_")]
                print(f"✗ {s} left out, not drawn in Blender yet: {', '.join(names)}. Draw it, then build {s} again: "
                      + (f"sh bin/studio remotion stage {d.name} {','.join(shots)} --draft" if shots else f"sh bin/studio remotion plates {d.name}"))
            print(f"✓ Design: {len(r['built'])} sheet(s) drawn in {r['seconds']} s → design/")
            for it in design.items(d):
                if it.get("undrawn"):
                    print(f"  … {it['label']}: {len(it['undrawn'])} of {len(it['sheets'])} not drawn yet, cannot be sent: {', '.join(it['undrawn'])}")
                    continue
                extra = (f" · new: {', '.join(it['new'])}" if it.get("new") else "") + \
                        (f" · changed: {', '.join(it['changed'])}" if it.get("changed") else "")
                print(f"  {MARK.get(it['state'], '?')} {it['label']}: {it['state']}{extra}")
            return 1 if r["skipped"] else 0
        if a.cmd == "status":
            if a.json:
                print(json.dumps(design.summary(d), ensure_ascii=False))
                return 0
            s = design.summary(d)
            print(f"Design {d.name}: {s['state']}")
            undrawn = {x for it in design.items(d) for x in it.get("undrawn") or []}
            for g, it in s["groups"].items():
                print(f"{MARK.get(it['state'], '?')} {it['label']:<6} {it['state']:<11} {len(it['sheets'])} sheets · round {it['round']}")
                for sh in it["sheets"]:
                    flag = " (not drawn)" if sh["id"] in undrawn else " (new)" if sh["new"] else " (changed)" if sh["changed"] else ""
                    print(f"    {sh['id']:<4} {sh['name']}{flag}" + (f" · {sh['uses']} shots" if sh["uses"] else "")
                          + (f" · {sh['open_notes']} note(s)" if sh["open_notes"] else ""))
            return 0
        if a.cmd == "send":
            sent = design.send(d, _list(a.sheet_group) and [g.lower() for g in _list(a.sheet_group)])
            print("✓ sent: " + (", ".join(f"{g} (round {n})" for g, n in sent.items()) or "nothing changed"))
            return 0
        if a.cmd == "note":
            if a.ncmd == "list":
                book = design.notes_load(d)
                if a.json:
                    print(json.dumps(book, ensure_ascii=False))
                    return 0
                print(f"base: {design.notes_base(d)}")
                _print_notes(book, "sheets")
                return 0
            if a.ncmd == "add":
                x, y = _at(a.at)
                n = design.note_add(d, a.sheet, a.text, x, y, by="owner", b=a.base, images=a.image)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {n['sheet']}")
                return 0
            if a.ncmd == "remove":
                design.note_remove(d, a.id, a.base)
                print(f"✓ removed {a.id}")
                return 0
            if a.ncmd == "reply":
                design.note_reply(d, a.id, a.text, True if a.done else None, a.base)
                print(f"✓ replied to {a.id}" + (" (done)" if a.done else ""))
                return 0
    except design.DesignError as e:
        return _err(e)
    return 2


def cmd_video(a) -> int:
    from filmcheck import partvideo
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "status":
            s = partvideo.summary(d)
            if a.json:
                print(json.dumps(s, ensure_ascii=False))
                return 0
            print(f"Video {d.name}: {s['state']}")
            for p in s["parts"]:
                print(f"{MARK.get(p['state'], '?')} {p['id']:<8} {p['state']:<11} {p['seconds']:>6} s · Board {p['board_state']}"
                      + (f" · older than {', '.join(p['stale_shots'][:6])}" if p["stale_shots"] else "")
                      + (f" · {p['open_notes']} note(s)" if p["open_notes"] else ""))
            return 0
        if a.cmd == "send":
            r = partvideo.send(d, a.part)
            print(f"✓ part {a.part} sent (round {r['round']})" + (f" · {partvideo.drawing_line(r['draw'])}" if r.get("draw") else ""))
            return 0
        if a.cmd == "note":
            if a.ncmd == "list":
                book = partvideo.notes_load(d)
                if a.json:
                    print(json.dumps(book, ensure_ascii=False))
                    return 0
                print(f"base: {partvideo.notes_base(d)}")
                _print_notes(book, "parts")
                return 0
            if a.ncmd == "add":
                x, y = _at(a.at)
                n = partvideo.note_add(d, a.part, a.t, a.text, x, y, by="owner", b=a.base, images=a.image)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {a.part} at {n['t']} s ({n['shot']})")
                return 0
            if a.ncmd == "remove":
                partvideo.note_remove(d, a.id, a.base)
                print(f"✓ removed {a.id}")
                return 0
            if a.ncmd == "reply":
                partvideo.note_reply(d, a.id, a.text, True if a.done else None, a.base)
                print(f"✓ replied to {a.id}" + (" (done)" if a.done else ""))
                return 0
    except partvideo.PartError as e:
        return _err(e)
    return 2


def cmd_workflow(a) -> int:
    from filmcheck import workflow
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    if not workflow.is_workflow(d):
        print(f"{d.name} is not in the full workflow (sh bin/studio remotion workflow on {d.name})")
        return 0
    st = workflow.steps(d)
    if a.json:
        print(json.dumps({"steps": st, "next": workflow.next_step(d)}, ensure_ascii=False))
        return 0
    for s in st:
        its = s["items"] or []
        if len(its) > 20:                         # 78 camera scenes: counts by state, then the ones not approved yet
            from collections import Counter
            c = Counter(i["state"] for i in its)
            items = " · ".join(f"{n} {k}" for k, n in c.most_common())
        else:
            items = " · ".join(f"{i['id']} {i['state']}" for i in its)
        print(f"{MARK.get(s['state'], '?')} {s['label']:<9} {s['state']:<11}{'' if s['open'] else ' (waits)'}"
              + (f"  [{items}]" if items else ""))
    nx = workflow.next_step(d)
    print(f"next: {nx}" if nx else "✓ every step approved")
    return 0


def cmd_rmcam(a) -> int:
    """specs/076 wave 2 R10: `remotion camera scenes|measure|status|send|note <film>` (forwarded as `rmcam …`)."""
    from filmcheck import rmcamera, rmcammeasure, rmcamplan
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "scenes":
            if a.write:
                new = rmcamplan.write_missing(d)
                print(f"✓ {len(new)} new scene(s) in episode/camera-plan.json" + (f": {', '.join(new)}" if new else ""))
            plan = rmcamplan.load(d)
            scenes = plan["scenes"] or {f"K{i + 1:02d}": {"shots": r} for i, r in enumerate(rmcamplan.propose(d))}
            for k, sc in scenes.items():
                sh = sc["shots"]
                print(f"{k}  {sh[0]}–{sh[-1]} ({len(sh)})  {sc.get('kind') or ''}")
            why = rmcamplan.check(d) if plan["scenes"] else []
            for w in why[:20]:
                print(f"  ! {w}")
            return 1 if any("in no scene" in w or "is also in" in w for w in why) else 0
        if a.cmd == "measure":
            doc = rmcammeasure.run(d, _list(a.scenes))
            bad = sum(len(r.get("mismatch") or []) for k, r in doc["scenes"].items() if not a.scenes or k in _list(a.scenes))
            return 1 if bad else 0
        if a.cmd == "status":
            s = rmcamera.summary(d)
            if a.json:
                print(json.dumps(s, ensure_ascii=False))
                return 0
            print(f"Camera {d.name}: {s['state']} ({'2D' if s.get('flat') else '3D'})")
            for r in s["scenes"]:
                print(f"{MARK.get(r['state'], '?')} {r['id']}  {r['shots'][0]}–{r['shots'][-1]}  {r['state']:<11} {r['kind']}")
                if r["plan"]:
                    print(f"    Claude: {r['plan']}")
                for sid in r["shots"]:
                    m = r["measured"].get(sid)
                    if m:
                        print(f"    {sid}: {m.get('words')}")
                for p in r["problems"][:6]:
                    print(f"    ! {p}")
            return 0
        if a.cmd == "send":
            sent = rmcamera.send(d, _list(a.scenes))
            print(f"✓ sent: {', '.join(f'{k} (round {n})' for k, n in sent.items()) or 'nothing new'}")
            return 0
        if a.cmd == "note":
            if a.ncmd == "list":
                book = rmcamera.NOTES.load(d)
                if a.json:
                    print(json.dumps(book, ensure_ascii=False))
                    return 0
                print(f"base: {rmcamera.notes_base(d)}")
                _print_notes(book, "scenes")
                return 0
            if a.ncmd == "add":
                x, y = _at(a.at)
                n = rmcamera.note_add(d, a.scene, a.text, x, y, shot=a.shot, by="owner", b=a.base, images=a.image)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {a.scene}")
                return 0
            if a.ncmd == "remove":
                rmcamera.note_remove(d, a.id, a.base)
                print(f"✓ removed {a.id}")
                return 0
            if a.ncmd == "reply":
                rmcamera.note_reply(d, a.id, a.text, True if a.done else None, a.base)
                print(f"✓ replied to {a.id}" + (" (done)" if a.done else ""))
                return 0
    except (rmcamera.CamError, rmcammeasure.MeasureError) as e:
        if isinstance(e, rmcammeasure.MeasureError):
            print(f"✗ {e.message}", file=sys.stderr)
            return e.code
        return _err(e)
    except rmcamplan.PlanError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return 2
    return 2


def cmd_rmanim(a) -> int:
    """specs/076 wave 2 R9: `remotion animatic build|status|note <film>` (forwarded as `rmanim …`)."""
    from filmcheck import rmanimatic as RA
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "build":
            RA.build(d)
            why = RA.problems(d)
            for w in why:
                print(f"  ! {w}")
            return 0
        if a.cmd == "status":
            s = RA.summary(d)
            if a.json:
                print(json.dumps(s, ensure_ascii=False))
                return 0
            vs = s["voice_seconds"]
            print(f"Animatic {d.name}: {s['state']} · {s['seconds']} s" + (f" (voice {vs:.1f} s)" if vs else "")
                  + (" · fresh" if s["fresh"] else " · old: build it again" if s["video"] else " · not built"))
            for p in s["problems"]:
                print(f"  ! {p}")
            return 0
        if a.cmd == "note":
            if a.ncmd == "list":
                book = RA.NOTES.load(d)
                if a.json:
                    print(json.dumps(book, ensure_ascii=False))
                    return 0
                print(f"base: {RA.notes_base(d)}")
                _print_notes(book, "shots")
                return 0
            if a.ncmd == "add":
                x, y = _at(a.at)
                n = RA.note_add(d, a.t, a.text, x, y, by="owner", b=a.base, images=a.image)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {n['shot']} at {n['t']} s")
                return 0
            if a.ncmd == "remove":
                RA.note_remove(d, a.id, a.base)
                print(f"✓ removed {a.id}")
                return 0
            if a.ncmd == "reply":
                RA.note_reply(d, a.id, a.text, True if a.done else None, a.base)
                print(f"✓ replied to {a.id}" + (" (done)" if a.done else ""))
                return 0
    except RA.AnimaticError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit_code()
    return 2


def cmd_rmact(a) -> int:
    """specs/076 wave 2 R11: `remotion actions suggest|build|status|send|note <film>` (forwarded as `rmact …`)."""
    from filmcheck import rmactions as RA
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "suggest":
            rows = RA.suggest(d)
            have = {h for x in RA.load(d).values() for h in x.get("how") or []}
            for r in rows[:a.n]:
                ss = r["shots"]
                print(f"{'✓' if r['use'] in have else '·'} {r['use']:<24} {len(ss):>3} shots  sample {r['sample']}  "
                      f"{', '.join(ss[:8])}{'…' if len(ss) > 8 else ''}")
            print("write the actions you keep in episode/actions.json: {\"actions\": {name: {label, sample, shots, how}}}")
            return 0
        if a.cmd == "build":
            RA.build(d, _names(a.names))
            return 0
        if a.cmd == "status":
            s = RA.summary(d)
            if a.json:
                print(json.dumps(s, ensure_ascii=False))
                return 0
            print(f"Actions {d.name}: {s['state']} ({len(s['actions'])} actions)")
            for r in s["actions"]:
                print(f"{MARK.get(r['state'], '?')} {r['id']:<20} {r['state']:<11} {len(r['shots'])} shots, sample {r['sample']} · "
                      f"{r['label']} · how: {', '.join(r['how'])}")
                for p in r["problems"][:4]:
                    print(f"    ! {p}")
            why = RA.check(d)
            for w in why:
                print(f"  ! {w}")
            return 1 if why else 0
        if a.cmd == "send":
            sent = RA.send(d, _names(a.names))
            print(f"✓ sent: {', '.join(f'{k} (round {n})' for k, n in sent.items()) or 'nothing new'}")
            return 0
        if a.cmd == "note":
            if a.ncmd == "list":
                book = RA.NOTES.load(d)
                if a.json:
                    print(json.dumps(book, ensure_ascii=False))
                    return 0
                print(f"base: {RA.notes_base(d)}")
                _print_notes(book, "actions")
                return 0
            if a.ncmd == "add":
                x, y = _at(a.at)
                n = RA.note_add(d, a.action, a.text, x, y, frame=a.frame, by="owner", b=a.base, images=a.image)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {a.action}")
                return 0
            if a.ncmd == "remove":
                RA.note_remove(d, a.id, a.base)
                print(f"✓ removed {a.id}")
                return 0
            if a.ncmd == "reply":
                RA.note_reply(d, a.id, a.text, True if a.done else None, a.base)
                print(f"✓ replied to {a.id}" + (" (done)" if a.done else ""))
                return 0
    except RA.ActionError as e:
        print(f"✗ {e.message}", file=sys.stderr)
        return e.exit_code()
    return 2


def cmd_camera_book(a) -> int:
    from filmcheck import camerabook
    a.cbcmd = a.cmd
    return camerabook.cmd(a)


def add_parser(sub) -> None:
    de = sub.add_parser("design", help="model sheets of a Remotion film in the full workflow (specs/076)").add_subparsers(
        dest="cmd", required=True)
    s = de.add_parser("suggest", help="cast, sets and props found in the film's code; --write writes episode/design.tsx")
    s.add_argument("film"); s.add_argument("--write", action="store_true"); s.add_argument("--force", action="store_true")
    s = de.add_parser("build", help="draw the named sheets, or every sheet whose code changed (GPU)")
    s.add_argument("film"); s.add_argument("sheets", nargs="?"); s.add_argument("--group", dest="sheet_group", choices=("cast", "sets", "props"))
    s.add_argument("--force", action="store_true")
    s = de.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = de.add_parser("send", help="a new round for the groups with changes"); s.add_argument("film"); s.add_argument("--group", dest="sheet_group")
    no = de.add_parser("note", help="notes pinned on the sheets").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("sheet"); s.add_argument("text")
    s.add_argument("--at"); s.add_argument("--base"); s.add_argument("--image", action="append"); s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")

    vi = sub.add_parser("video", help="the video of each part of a Remotion film in the full workflow (specs/076)").add_subparsers(
        dest="cmd", required=True)
    s = vi.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = vi.add_parser("send"); s.add_argument("film"); s.add_argument("part")
    no = vi.add_parser("note", help="notes at a second of a part's video").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("part"); s.add_argument("text")
    s.add_argument("--t", type=float, required=True); s.add_argument("--at"); s.add_argument("--base")
    s.add_argument("--image", action="append"); s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")

    rc = sub.add_parser("rmcam", help="the Camera step of a Remotion film, scene by scene (specs/076 R10)").add_subparsers(
        dest="cmd", required=True)
    s = rc.add_parser("scenes", help="the scenes (proposed, or those of episode/camera-plan.json); --write adds the missing")
    s.add_argument("film"); s.add_argument("--write", action="store_true")
    s = rc.add_parser("measure", help="measure the real camera and compare it with the plan (GPU for 2D films)")
    s.add_argument("film"); s.add_argument("scenes", nargs="?")
    s = rc.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = rc.add_parser("send", help="a new round for the scenes with changes"); s.add_argument("film"); s.add_argument("scenes", nargs="?")
    no = rc.add_parser("note", help="notes on a scene").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("scene"); s.add_argument("text")
    s.add_argument("--shot"); s.add_argument("--at"); s.add_argument("--base"); s.add_argument("--image", action="append")
    s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")
    ra = sub.add_parser("rmanim", help="the Animatic of a Remotion film on the workflow v2 (specs/076 R9)").add_subparsers(
        dest="cmd", required=True)
    s = ra.add_parser("build", help="key frames (GPU, only the shots that changed) held per shot, voice + temp music")
    s.add_argument("film")
    s = ra.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    no = ra.add_parser("note", help="notes at a second of the animatic").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("t", type=float); s.add_argument("text")
    s.add_argument("--at"); s.add_argument("--base"); s.add_argument("--image", action="append")
    s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")
    rx = sub.add_parser("rmact", help="the Actions of a Remotion film on the workflow v2 (specs/076 R11)").add_subparsers(
        dest="cmd", required=True)
    s = rx.add_parser("suggest", help="what 2 or more shots do directly (acts, helper calls)"); s.add_argument("film")
    s.add_argument("-n", type=int, default=40)
    s = rx.add_parser("build", help="flipbook (GPU) and clip of the actions (default: those not drawn)")
    s.add_argument("film"); s.add_argument("names", nargs="?")
    s = rx.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = rx.add_parser("send", help="a new round for the actions with changes"); s.add_argument("film"); s.add_argument("names", nargs="?")
    no = rx.add_parser("note", help="notes on an action").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("action"); s.add_argument("text")
    s.add_argument("--frame", type=int); s.add_argument("--at"); s.add_argument("--base"); s.add_argument("--image", action="append")
    s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")
    cb = sub.add_parser("camera-book", help="the studio's camera book: scenes the owner approved (specs/076 R14)") \
        .add_subparsers(dest="cmd", required=True)
    cb.add_parser("list")
    s = cb.add_parser("show"); s.add_argument("id")
    s = cb.add_parser("find"); s.add_argument("words"); s.add_argument("-n", type=int, default=5)
    cb.add_parser("index")

    wf = sub.add_parser("workflow", help="the 9 steps of a Remotion film in the full workflow (specs/076)").add_subparsers(
        dest="cmd", required=True)
    s = wf.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")


COMMANDS = {**{("design", k): cmd_design for k in ("suggest", "build", "status", "send", "note")},
            **{("video", k): cmd_video for k in ("status", "send", "note")},
            ("workflow", "status"): cmd_workflow,
            **{("rmcam", k): cmd_rmcam for k in ("scenes", "measure", "status", "send", "note")},
            **{("rmact", k): cmd_rmact for k in ("suggest", "build", "status", "send", "note")},
            **{("rmanim", k): cmd_rmanim for k in ("build", "status", "note")},
            **{("camera-book", k): cmd_camera_book for k in ("list", "show", "find", "index")}}
