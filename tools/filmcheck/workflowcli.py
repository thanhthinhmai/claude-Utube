"""sh bin/studio design … · video … · workflow … (specs/076 contracts/cli.md).

Exit codes: 0 done · 1 checks not passed (the reason is printed) · 2 bad input · 3 no GPU, or drawn in software (stop
and ask the owner) · 4 the notes changed since they were read."""
import json
import sys
from pathlib import Path


def _list(text):
    return [s.strip().upper() for s in str(text).split(",") if s.strip()] if text else None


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
        for n in ns:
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
                print(f"{design.LABEL[g]} ({len(f[g])}):")
                for r in f[g]:
                    extra = r.get("expressions") or ([v for v in r.get("variants") or [] if v != "day"])
                    print(f"  {r['item']:<18} {len(r['uses']):>3} shots" + (f" · {', '.join(extra)}" if extra else ""))
            if a.write:
                print(f"✓ wrote episode/design.tsx and design/plan.json: check every sheet, then sh bin/studio design build {d.name}")
            return 0
        if a.cmd == "build":
            r = design.build(d, _list(a.sheets), a.sheet_group, force=a.force)
            for s in r["unchanged"]:
                print(f"= {s} unchanged")
            print(f"✓ Design: {len(r['built'])} sheet(s) drawn in {r['seconds']} s → design/")
            for it in design.items(d):
                extra = (f" · new: {', '.join(it['new'])}" if it.get("new") else "") + \
                        (f" · changed: {', '.join(it['changed'])}" if it.get("changed") else "")
                print(f"  {MARK.get(it['state'], '?')} {it['label']}: {it['state']}{extra}")
            return 0
        if a.cmd == "status":
            if a.json:
                print(json.dumps(design.summary(d), ensure_ascii=False))
                return 0
            s = design.summary(d)
            print(f"Design {d.name}: {s['state']}")
            for g, it in s["groups"].items():
                print(f"{MARK.get(it['state'], '?')} {it['label']:<6} {it['state']:<11} {len(it['sheets'])} sheets · round {it['round']}")
                for sh in it["sheets"]:
                    flag = " (new)" if sh["new"] else " (changed)" if sh["changed"] else ""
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
            print(f"✓ part {a.part} sent (round {r['round']})")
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
        items = " · ".join(f"{i['id']} {i['state']}" for i in s["items"]) if s["items"] else ""
        print(f"{MARK.get(s['state'], '?')} {s['label']:<9} {s['state']:<11}{'' if s['open'] else ' (waits)'}"
              + (f"  [{items}]" if items else ""))
    nx = workflow.next_step(d)
    print(f"next: {nx}" if nx else "✓ every step approved")
    return 0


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

    wf = sub.add_parser("workflow", help="the 9 steps of a Remotion film in the full workflow (specs/076)").add_subparsers(
        dest="cmd", required=True)
    s = wf.add_parser("status"); s.add_argument("film"); s.add_argument("--json", action="store_true")


COMMANDS = {**{("design", k): cmd_design for k in ("suggest", "build", "status", "send", "note")},
            **{("video", k): cmd_video for k in ("status", "send", "note")},
            ("workflow", "status"): cmd_workflow}
