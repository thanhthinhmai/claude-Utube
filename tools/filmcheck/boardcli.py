"""sh bin/studio board … (specs/045 contracts/cli.md): key-frame stills, the 11-item check, status, send, notes.

Exit codes: 0 done · 1 the build failed · 2 bad input or blocked (blocking items, unchecked shots, old stills) · 3 no
After Effects, no Blender or no GPU (a software render stops and asks) · 4 the notes changed since they were read."""
import json
import sys
from pathlib import Path


def _shots(text):
    return [s.strip().upper() for s in str(text).split(",") if s.strip()] if text else None


def _at(text):
    if not text:
        return None
    try:
        x, y = (float(v) for v in str(text).split(","))
    except ValueError:
        raise SystemExit("✗ --at x,y in percent of the picture (0–100)") from None
    return x, y


def _print_shot(sid, r):
    mark = {"clean": "✓", "failing": "✗", "unchecked": "…", "missing": "∅", "stale": "↻"}.get(r["state"], "?")
    head = f"{mark} {sid:<5} {r['state']:<9} block {r['block']} · remind {r['remind']}"
    if r.get("missing"):
        head += f" · {r['missing']}"
    print(head)
    for k, v in (r.get("items") or {}).items():
        if not v["ok"]:
            at = f" @ {v['at'][0]},{v['at'][1]}" if v.get("at") else ""
            print(f"    ✗ {k} ({v['level']}, {v.get('by')}): {v.get('note')}{at}")
    if r["pending"]:
        print(f"    … to look at: {', '.join(r['pending'])}")


def cmd_board(a) -> int:
    from filmcheck import board, boardcheck
    from filmcheck.cli import film_dir
    d = film_dir(a.film)
    try:
        if a.cmd == "build":
            shots = _shots(a.shots)
            if getattr(a, "part", None):                  # specs/076: the Board of one part
                from filmcheck import boardparts
                pp = boardparts.parts(d)
                if a.part not in pp:
                    print(f"✗ board build: no part {a.part} (sh bin/studio board parts {d.name})", file=sys.stderr)
                    return 2
                shots = list(pp[a.part]["shots"])
                if not a.all:
                    old = set(board.stale(d, board.film(d)))
                    shots = [s for s in shots if s in old]
                    if not shots:
                        print(f"✓ every Board flipbook of part {a.part} is up to date")
                        _print_waiting_actions(d, pp[a.part]["shots"])
                        return 0
            elif getattr(a, "chapter", None):
                doc = board.film(d)
                ch = board.chapters(doc)
                shots = [s for s in doc["shots"] if ch.get(s) == a.chapter.upper()]
                if not shots:
                    print(f"✗ board build: no shot in chapter {a.chapter}", file=sys.stderr)
                    return 2
                if not a.all:                              # a chapter rebuilds only what changed in it
                    shots = [s for s in shots if s in board.stale(d, doc)] or []
                    if not shots:
                        print(f"✓ every Board flipbook of {a.chapter.upper()} is up to date")
                        return 0
            elif not shots and not a.all and board.engine(d) == "remotion":
                doc = board.film(d)
                old = board.stale(d, doc)
                built = [s for s in old if (board.load(d)["shots"].get(s) or {}).get("still")]
                if built:                                   # FR-010: a change reaches these shots (all chapters)
                    print(f"reaches {len(built)} shot(s) drawn before: {', '.join(built[:40])}{' …' if len(built) > 40 else ''}")
            r = board.build(d, shots, force=a.all)
            for s, why in r["missing"].items():
                print(f"∅ {s}: {why}")
            if not r["built"] and not r["missing"]:
                print("✓ every Board still is up to date")
                return 0
            n = max(1, len(r["built"]))
            print(f"✓ Board stills: {', '.join(r['built']) or 'none'} → {d / 'board'} ({r['seconds']} s, "
                  f"{r['seconds'] / n:.1f} s per shot)")
            n_items = len(boardcheck.base_items(board.engine(d) if board.engine(d) == "remotion" else "ae"))
            print(f"next: look at each still and record the {n_items} items (sh bin/studio board check {d.name} S<n>)")
            _print_waiting_actions(d, shots or r["built"])
            return 0
        if a.cmd == "clips":                                # specs/075 FR-012: a clip of each shot for the Board
            r = board.cut_clips(d, _shots(a.shots))
            if r["old"]:
                print(f"! the video is older than {len(r['old'])} shot(s), no clip: {', '.join(r['old'][:20])} "
                      f"(sh bin/studio remotion fix {d.name} <shots>, then board clips again)")
            print(f"✓ Board clips: {len(r['cut'])} → {d / board.CLIP_DIR}")
            return 0
        if a.cmd == "check":
            if a.item:
                if not a.shot:
                    print("✗ board check: name the shot with --item", file=sys.stderr)
                    return 2
                if (a.ok is None) == (a.fail_text is None):
                    print("✗ board check: --pass or --fail \"<what is wrong>\"", file=sys.stderr)
                    return 2
                ok = bool(a.ok)
                r = board.record(d, a.shot.upper(), a.item, ok, a.fail_text or "", _at(a.at))
                print(f"{'✓' if ok else '✗'} {a.shot.upper()} {a.item} ({r['level']})" + ("" if ok else f": {r['note']}"))
                return 0
            s = board.summary(d)
            rows = {k: v for k, v in s["shots"].items() if not a.shot or k == a.shot.upper()}
            if a.json:
                print(json.dumps(rows, ensure_ascii=False))
                return 0
            eng = "remotion" if board.engine(d) == "remotion" else "ae"
            print("items: " + " · ".join(f"{k} ({v[0]})" for k, v in boardcheck.items_for(eng).items()))
            for sid, r in rows.items():
                _print_shot(sid, r)
            return 0
        if a.cmd == "parts" and getattr(a, "propose", False):   # specs/076 R6: the default parts
            from filmcheck import boardparts
            prop = boardparts.propose(d)
            for pid, v in prop.items():
                print(f"  {pid:<6} {v['shots']:<10} {v['count']:>3} shots {v['seconds']:>6} s" + (f" · {v['title']}" if v["title"] else ""))
            if a.write:
                boardparts.write_parts(d, prop, a.force)
                print(f"✓ {len(prop)} parts written to episode.json → board.parts")
            return 0
        if a.cmd == "parts":                                # specs/075: the parts and their review state
            from filmcheck import boardparts
            rows = boardparts.summary(d)
            if a.json:
                print(json.dumps(rows, ensure_ascii=False))
                return 0
            if not rows:
                print(f"{d.name} has no parts (episode.json → board.parts): one review for the whole Board")
                return 0
            for r in rows:
                mark = {"approved": "✓", "stale": "↻", "waiting": "…", "ready": "•", "not_reached": "∅"}.get(r["state"], "?")
                print(f"{mark} {r['id']:<10} {r['state']:<11} {len(r['shots']):>3} shots {r['shots'][0]}–{r['shots'][-1]}"
                      f" · block {r['block']} · remind {r['remind']} · notes {r['open_notes']}"
                      + (f" · {r['title']}" if r["title"] else ""))
            return 0
        if a.cmd == "status" and getattr(a, "part", None):
            from filmcheck import boardparts
            pp = boardparts.parts(d)
            shots = boardparts._get(d, a.part, pp)
            s = board.summary(d)
            print(f"Board {d.name} part {a.part}: {boardparts.state(d, a.part, pp)} · {len(shots)} shots")
            for sid in shots:
                _print_shot(sid, s["shots"][sid])
            why = boardparts.problems(d, a.part, pp)
            print("✓ ready to send" if not why else f"✗ not ready: {len(why)} problem(s)")
            return 0
        if a.cmd == "status":
            s = board.summary(d)
            if a.json:
                print(json.dumps(s, ensure_ascii=False))
                return 0
            print(f"Board {d.name}: {s['state']} · round {s['round']}" + (f" · sent {s['sent_at']}" if s["sent_at"] else ""))
            for sid, r in s["shots"].items():
                _print_shot(sid, r)
            if s.get("fg_blur") and not s["fg_blur"]["ok"]:
                print(f"! blurred foreground in {round(s['fg_blur']['share'] * 100)}% of {s['fg_blur']['shots']} "
                      f"Blender shot(s) (aim for about one in three)")
            for sid, n in s["open_notes"].items():
                print(f"! {sid}: {n} open note(s)")
            why = board.problems(d)
            print("✓ ready to send" if not why else f"✗ not ready: {len(why)} problem(s)")
            return 0
        if a.cmd == "send" and getattr(a, "part", None):
            from filmcheck import boardparts
            r = boardparts.send(d, a.part)
            print(f"✓ part {a.part} round {r['round']} ready for review (review request --kind board --film {d.name})")
            return 0
        if a.cmd == "send":
            b = board.send(d)
            print(f"✓ Board round {b['round']} ready for review (review request --kind board --film {d.name})")
            return 0
        if a.cmd == "note":
            if a.ncmd == "add":
                n = board.note_add(d, a.shot, a.text, *(_at(a.at) or (None, None)), b=a.base)
                print(json.dumps(n, ensure_ascii=False) if a.json else f"✓ note {n['id']} on {n['shot']}")
                return 0
            if a.ncmd == "remove":
                board.note_remove(d, a.id, b=a.base)
                print(f"✓ note {a.id} removed")
                return 0
            if a.ncmd == "reply":
                board.note_reply(d, a.id, a.text, True if a.done else None, b=a.base)
                print(f"✓ reply on {a.id}")
                return 0
            doc = board.notes_load(d)
            if a.json:
                print(json.dumps({"base": board.notes_base(d), "notes": doc}, ensure_ascii=False))
                return 0
            print(f"base {board.notes_base(d)}")
            for sid, v in (doc.get("shots") or {}).items():
                for n in v.get("notes", []):
                    print(f"{'✓' if n.get('done') else '•'} {n['id']} {sid} @ {n.get('x')},{n.get('y')}: {n.get('text')}")
                    for im in n.get("images") or []:
                        print(f"    picture: {board.IMG_DIR}/{im}")
                    for rp in n.get("replies") or []:
                        print(f"    ↳ {rp.get('text')}")
            return 0
    except board.BoardError as e:
        print(f"✗ board {a.cmd}: {e.message}", file=sys.stderr)
        return e.exit_code()
    return 2


def add_parser(sub) -> None:
    bo = sub.add_parser("board", help="key frames of every shot and the 11-item check (specs/045)").add_subparsers(
        dest="cmd", required=True)
    s = bo.add_parser("build", help="draw the key frame of the named shots, or of every shot whose code changed")
    s.add_argument("film"); s.add_argument("shots", nargs="?"); s.add_argument("--all", action="store_true")
    s.add_argument("--chapter", help="a Remotion film's chapter (C01)")
    s.add_argument("--part", help="one part of a film in parts (specs/076): its shots whose code changed")
    s = bo.add_parser("clips", help="cut a clip of each shot from the latest video, to watch on the Board (Remotion)")
    s.add_argument("film"); s.add_argument("shots", nargs="?")
    s = bo.add_parser("check", help="list the items of a shot, or record one: --item <id> --pass | --fail \"…\" [--at x,y]")
    s.add_argument("film"); s.add_argument("shot", nargs="?"); s.add_argument("--item")
    s.add_argument("--pass", dest="ok", action="store_true", default=None); s.add_argument("--fail", dest="fail_text")
    s.add_argument("--at"); s.add_argument("--json", action="store_true")
    s = bo.add_parser("status", help="state, blocking and reminder items per shot, open notes")
    s.add_argument("film"); s.add_argument("--json", action="store_true")
    s.add_argument("--part", help="only one part of a film in parts (specs/075)")
    s = bo.add_parser("send", help="mark the Board ready for review (refused while a blocking item fails)")
    s.add_argument("film"); s.add_argument("--part", help="send one part of a film in parts (specs/075)")
    s = bo.add_parser("parts", help="the parts of a film in parts and their review state (specs/075); --propose: by chapter (076)")
    s.add_argument("film"); s.add_argument("--json", action="store_true")
    s.add_argument("--propose", action="store_true"); s.add_argument("--write", action="store_true"); s.add_argument("--force", action="store_true")
    no = bo.add_parser("note", help="Board notes (pins)").add_subparsers(dest="ncmd", required=True)
    s = no.add_parser("add"); s.add_argument("film"); s.add_argument("shot"); s.add_argument("text")
    s.add_argument("--at"); s.add_argument("--base"); s.add_argument("--json", action="store_true")
    s = no.add_parser("remove"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--base")
    s = no.add_parser("list"); s.add_argument("film"); s.add_argument("--json", action="store_true")
    s = no.add_parser("reply"); s.add_argument("film"); s.add_argument("id"); s.add_argument("--text", required=True)
    s.add_argument("--done", action="store_true"); s.add_argument("--base")


def _print_waiting_actions(d, shots) -> None:
    """specs/076 FR-021: shots of this Board whose shared action is not approved yet (they may change with it)."""
    try:
        from filmcheck import rmactions
        w = rmactions.unapproved_shots(d, list(shots))
    except Exception:                                  # noqa: BLE001
        return
    if w:
        acts = sorted({k for v in w.values() for k in v})
        print(f"! {len(w)} shot(s) use an action not approved yet ({', '.join(acts)}): {', '.join(list(w)[:30])}"
              f"{' …' if len(w) > 30 else ''} (they change if the action changes)")


COMMANDS = {("board", k): cmd_board for k in ("build", "clips", "check", "status", "send", "note", "parts")}
