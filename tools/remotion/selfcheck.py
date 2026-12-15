"""The storyboard self-check of a What If film (specs/048, refs/look.md step 5).

films/<name>/selfcheck.json   {schema, common, shots: {S1: {sig, at, by, points: {read: pass|fail|null, …}, notes}}}
A shot passes when its 11 points are "pass" and its sig is the current one: its code in shots.tsx, its frames in the
timeline, and parts.tsx + index.tsx (research R1). render, fix and wi master refuse a What If film until then.
"""
import hashlib
import json
import time
from pathlib import Path

import film as F

SCHEMA = "wi-selfcheck/1"
POINTS = ("read", "sizes", "light", "pop", "depth", "full", "perspective", "acting", "continuity", "text", "ours")


def is_whatif(doc: dict) -> bool:
    return str(doc.get("method") or "").lower() == "whatif"


def path(doc: dict) -> Path:
    return Path(doc["dir"]) / "selfcheck.json"


def common(doc: dict) -> str:
    ep = Path(doc["dir"]) / "episode"
    h = hashlib.sha256()
    for f in ("parts.tsx", "index.tsx"):
        p = ep / f
        h.update(f.encode())
        h.update(p.read_bytes() if p.is_file() else b"")
    h.update(F.helpers(doc)["shared"].encode())         # specs/054: helper files' shared text (declarations: per shot)
    return h.hexdigest()[:12]


def sigs(doc: dict) -> dict:
    """{shot: sig} for every shot of the timeline."""
    code, base = F.shot_hashes(doc), common(doc)
    rows = F.ranges(doc, F.shots(doc))
    return {s: hashlib.sha256(f"{code.get(s, '')}|{a}|{b}|{base}".encode()).hexdigest()[:12] for s, a, b in rows}


def load(doc: dict) -> dict:
    p = path(doc)
    if not p.is_file():
        return {"schema": SCHEMA, "shots": {}}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except ValueError as e:
        raise F.RmError("bad", f"selfcheck.json cannot be read: {e}")
    d.setdefault("shots", {})
    return d


def save(doc: dict, d: dict) -> None:
    d["schema"], d["common"] = SCHEMA, common(doc)
    path(doc).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def init(doc: dict, by: str = "claude", now: dict = None) -> list:
    """Keep the shots whose sig still matches; a new or changed shot gets 11 empty points. Returns the shots to check."""
    d, now = load(doc), now or sigs(doc)
    shots, todo = {}, []
    for s, sig in now.items():
        old = d["shots"].get(s)
        if old and old.get("sig") == sig:
            shots[s] = old
        else:
            shots[s] = {"sig": sig, "at": None, "by": by, "points": {k: None for k in POINTS}, "notes": {}}
        if state(shots[s], sig)[0] != "pass":
            todo.append(s)
    d["shots"] = shots
    save(doc, d)
    return todo


def state(entry, sig: str) -> tuple:
    """(missing|stale|open|fail|pass, [failed point ids])."""
    if not entry:
        return "missing", []
    if entry.get("sig") != sig:
        return "stale", []
    pts = entry.get("points") or {}
    bad = [k for k in POINTS if pts.get(k) == "fail"]
    if bad:
        return "fail", bad
    if any(pts.get(k) != "pass" for k in POINTS):
        return "open", [k for k in POINTS if pts.get(k) != "pass"]
    return "pass", []


def status(doc: dict, shots=None, now: dict = None) -> list:
    """[(shot, state, points, notes)] for these shots (default: all)."""
    d, now = load(doc), now or sigs(doc)
    out = []
    for s in shots or list(now):
        if s not in now:
            raise F.RmError("bad", f"no shot {s} in the timeline")
        e = d["shots"].get(s)
        st, pts = state(e, now[s])
        out.append((s, st, pts, (e or {}).get("notes") or {}))
    return out


def _entry(doc: dict, d: dict, s: str, now: dict) -> dict:
    if s not in now:
        raise F.RmError("bad", f"no shot {s} in the timeline")
    e = d["shots"].get(s)
    if not e or e.get("sig") != now[s]:
        raise F.RmError("bad", f"{s} is not ready to mark (missing or changed): run remotion selfcheck {Path(doc['dir']).name} --init")
    return e


def set_point(doc: dict, s: str, point: str, value: str, note: str = "", by: str = "claude", now: dict = None) -> None:
    if point not in POINTS:
        raise F.RmError("bad", f"no point {point!r}; points: {', '.join(POINTS)}")
    if value not in ("pass", "fail"):
        raise F.RmError("bad", "value: pass or fail")
    d = load(doc)
    e = _entry(doc, d, s, now or sigs(doc))
    e["points"][point] = value
    if note:
        e.setdefault("notes", {})[point] = note
    elif value == "pass":
        (e.get("notes") or {}).pop(point, None)
    e["at"], e["by"] = time.strftime("%Y-%m-%dT%H:%M:%S"), by
    save(doc, d)


def pass_all(doc: dict, shots, by: str = "claude", now: dict = None) -> None:
    """Signatures are computed once for the whole list (specs/069: once per shot took hours on long films)."""
    d, now = load(doc), now or sigs(doc)
    want = list(now) if shots == ["all"] else shots
    for s in want:
        e = _entry(doc, d, s, now)
        e["points"] = {k: "pass" for k in POINTS}
        e["notes"] = {}
        e["at"], e["by"] = time.strftime("%Y-%m-%dT%H:%M:%S"), by
    save(doc, d)


def gate(doc: dict, shots=None) -> None:
    """Raise when a What If film's self-check does not pass for these shots (default: all). Other films pass."""
    if not is_whatif(doc):
        return
    bad = [(s, st, pts) for s, st, pts, _ in status(doc, shots) if st != "pass"]
    if bad:
        why = ", ".join(f"{s} {st}" + (f" {'/'.join(p)}" if st == "fail" else "") for s, st, p in bad)
        ch = chapter_of(doc)
        if ch:                                    # specs/049: a long episode names the chapters still open
            by = {}
            for s, _, _ in bad:
                by.setdefault(ch.get(s, "?"), []).append(s)
            why = "; ".join(f"{c}: {len(v)} shots ({', '.join(v[:6])}{'…' if len(v) > 6 else ''})" for c, v in by.items())
        raise F.RmError("check", f"self-check not passed: {why} → sh bin/studio remotion selfcheck "
                                 f"{Path(doc['dir']).name} (refs/look.md, step 5)")


def chapter_of(doc: dict) -> dict:
    """specs/049: {shot: chapter} of a long episode; {} for other films."""
    try:
        import longep
    except ImportError:
        return {}
    return longep.shot_chapters(doc)


def chapter_summary(doc: dict, rows: list) -> list:
    """[(chapter, passed, total, [open shots])] in chapter order, for a long episode's status lines."""
    ch = chapter_of(doc)
    if not ch:
        return []
    out = {}
    for s, st, _, _ in rows:
        c = ch.get(s, "?")
        e = out.setdefault(c, [0, 0, []])
        e[1] += 1
        if st == "pass":
            e[0] += 1
        else:
            e[2].append(s)
    return [(c, a, b, o) for c, (a, b, o) in out.items()]
