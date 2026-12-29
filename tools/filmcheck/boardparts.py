"""The Board of a Remotion film in parts (specs/075): each part is reviewed, approved and gated on its own.

A film declares its parts in episode/episode.json → board.parts:
  "chapters"                                       every chapter is a part (id C01…, title from chapters.json)
  {"P1": "S1-S60", "P2": {"shots": "S61-S120", "title": "The rule"}, …}   runs of shots in timeline order

Every shot must sit in exactly one part. A film without board.parts has no parts: the Board works as before.

Per part:
  board/checks.json → parts.<id> = {round, sent_at, sent_fp}         the round sent for review
  checks.json → reviews.approved["board@<id>"] = {fingerprint, at, by, source}   the approval

A part's fingerprint covers its shot list, the source and the check results of each of its shots and their open notes,
so a change in another part never makes it "again".

A change that reaches a part's shots without changing their pictures (a comment or a new name in a shared file) keeps
the approval (FR-011): approving stores a small grey copy of every still of the part in board/.approved/<id>.json; when
the fingerprint later differs but every still is drawn again from the current source, its checks and open notes are as
approved, and each picture matches its copy, the approval moves to the new fingerprint."""
import hashlib
import json
from pathlib import Path

from filmcheck import board, picapprove, shotnotes

KEY = "board@{}"


def _ep(d: Path) -> dict:
    try:
        return json.loads((Path(d) / "episode" / "episode.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def declared(d: Path) -> bool:
    """True when the film asks for parts (a Remotion film with episode.json → board.parts)."""
    return board.engine(d) == "remotion" and bool((_ep(d).get("board") or {}).get("parts"))


def _span(order: list, text: str, pid: str) -> list:
    a, _, b = str(text).replace(" ", "").upper().partition("-")
    named = {s.upper(): s for s in order}                      # shots such as S9a too
    a, b = named.get(a, a), named.get(b or a, b or a)
    if a not in order or b not in order:
        raise board.BoardError(f"board.parts {pid}: no shot {a if a not in order else b} in the timeline", code="parts")
    i, j = order.index(a), order.index(b)
    if j < i:
        raise board.BoardError(f"board.parts {pid}: {a} comes after {b}", code="parts")
    return order[i:j + 1]


def parts(d: Path, doc: dict = None) -> dict:
    """{id: {"title", "shots"}} in film order; {} when the film has no parts. BoardError on a bad declaration."""
    d = Path(d)
    if not declared(d):
        return {}
    spec = _ep(d)["board"]["parts"]
    doc = doc or board.film(d)
    order = list(doc.get("shots") or [])
    out = {}
    if spec == "chapters":
        ch = board.chapters(doc)
        if not ch:
            raise board.BoardError("board.parts \"chapters\": this film has no chapters.json", code="parts")
        try:
            titles = {r["id"]: r.get("title", "") for r in json.loads((d / "episode" / "chapters.json").read_text(encoding="utf-8"))}
        except (OSError, ValueError, KeyError, TypeError):
            titles = {}
        for s in order:
            c = ch.get(s)
            if c:
                out.setdefault(c, {"title": titles.get(c, ""), "shots": []})["shots"].append(s)
    elif isinstance(spec, dict):
        for pid, v in spec.items():
            pid = str(pid).strip()
            if not pid or len(pid) > 40:
                raise board.BoardError("board.parts: a part id is 1–40 characters", code="parts")
            rng, title = (v.get("shots"), v.get("title", "")) if isinstance(v, dict) else (v, "")
            out[pid] = {"title": str(title or ""), "shots": _span(order, rng or "", pid)}
    else:
        raise board.BoardError('board.parts: "chapters" or {"P1": "S1-S60", …}', code="parts")
    seen = {}
    for pid, p in out.items():
        for s in p["shots"]:
            if s in seen:
                raise board.BoardError(f"board.parts: {s} is in {seen[s]} and in {pid}", code="parts")
            seen[s] = pid
    lost = [s for s in order if s not in seen]
    if lost:
        raise board.BoardError(f"board.parts: {len(lost)} shot(s) in no part: {', '.join(lost[:12])}"
                               f"{' …' if len(lost) > 12 else ''}", code="parts")
    return out


def part_of(d: Path, pp: dict = None) -> dict:
    """{shot: part id}."""
    pp = parts(d) if pp is None else pp
    return {s: pid for pid, p in pp.items() for s in p["shots"]}


def _get(d: Path, pid: str, pp: dict = None) -> list:
    pp = parts(d) if pp is None else pp
    if pid not in pp:
        raise board.BoardError(f"no part {pid} (parts: {', '.join(pp) or 'none'})", code="no_part")
    return pp[pid]["shots"]


def fingerprint(d: Path, pid: str, pp: dict = None, doc: dict = None) -> str:
    d = Path(d)
    shots = _get(d, pid, pp)
    doc = doc or board.film(d)
    b = board.load(d)
    h = hashlib.sha256(json.dumps(shots).encode())
    for s in shots:
        row = b["shots"].get(s) or {}
        h.update(json.dumps([s, board.src_sha(d, doc, s), row.get("src_sha"),
                             {k: v.get("ok") for k, v in sorted((row.get("items") or {}).items())}],
                            sort_keys=True).encode())
    opn = {s: [[n.get("id"), n.get("text")] for n in ns] for s, ns in board.open_notes(d).items() if s in shots}
    if opn:
        h.update(json.dumps(opn, sort_keys=True).encode())
    return h.hexdigest()[:16]


def _aux(d: Path, shots: list, b: dict) -> str:
    """The part's checks and open notes without the source: what must be as approved for the pictures to decide."""
    h = hashlib.sha256(json.dumps(shots).encode())
    for s in shots:
        row = b["shots"].get(s) or {}
        h.update(json.dumps([s, {k: v.get("ok") for k, v in sorted((row.get("items") or {}).items())}],
                            sort_keys=True).encode())
    opn = {s: [[n.get("id"), n.get("text")] for n in ns] for s, ns in board.open_notes(d).items() if s in shots}
    h.update(json.dumps(opn, sort_keys=True).encode())
    return h.hexdigest()[:16]


SCALE, TOL_MAX, TOL_MEAN = picapprove.SCALE, picapprove.TOL_MAX, picapprove.TOL_MEAN
_thumb, same_picture = picapprove.thumb, picapprove.same_picture      # specs/076 R5: moved to picapprove


def _pics_path(d: Path, pid: str) -> Path:
    return board.bdir(d) / ".approved" / f"{picapprove.safe(pid)}.json"


def _pics(d: Path, shots: list, b: dict, doc: dict = None) -> dict:
    """{shot: still path}; with doc, None for a still not drawn from the current source."""
    out = {}
    for s in shots:
        row = b["shots"].get(s) or {}
        ok = row.get("still") and (doc is None or row.get("src_sha") == board.src_sha(d, doc, s))
        out[s] = Path(d) / row["still"] if ok else None
    return out


def _snapshot(d: Path, pid: str, shots: list, b: dict) -> None:
    picapprove.snapshot(_pics_path(d, pid), {s: p for s, p in _pics(d, shots, b).items() if p}, _aux(d, shots, b))


def _carry(d: Path, pid: str, shots: list, doc: dict, b: dict, fp: str) -> bool:
    """True when the approved part still looks the same (FR-011): the approval then moves to fingerprint fp."""
    return picapprove.carry(d, KEY.format(pid), _pics_path(d, pid), _pics(d, shots, b, doc), _aux(d, shots, b), fp)


def problems(d: Path, pid: str, pp: dict = None, allw: list = None) -> list:
    """Why this part cannot be sent or approved; problems of other parts never count."""
    shots = set(_get(d, pid, pp))
    return [w for w in (board.problems(d) if allw is None else allw) if w.split(":", 1)[0] in shots]


def _approved(d: Path) -> dict:
    from filmcheck import points
    return points.load(d)["approved"]


def state(d: Path, pid: str, pp: dict = None, doc: dict = None) -> str:
    """not_reached (no flipbook yet) · ready (not sent) · waiting (sent, unchanged) · approved · stale (approved, changed since)."""
    d = Path(d)
    shots = _get(d, pid, pp)
    b = board.load(d)
    fp = fingerprint(d, pid, pp, doc)
    a = _approved(d).get(KEY.format(pid))
    if a:
        if a.get("fingerprint") == fp:
            return "approved"
        if _carry(d, pid, shots, doc or board.film(d), b, fp):
            return "approved"
        # approved before, changed since: "waiting" once it was sent again as it is now (a resent round), else stale
        return "waiting" if ((b.get("parts") or {}).get(pid) or {}).get("sent_fp") == fp else "stale"
    if not any((b["shots"].get(s) or {}).get("still") for s in shots):
        return "not_reached"
    sent = (b.get("parts") or {}).get(pid) or {}
    return "waiting" if sent.get("sent_fp") == fp else "ready"


def send(d: Path, pid: str) -> dict:
    d = Path(d)
    pp = parts(d)
    why = problems(d, pid, pp)
    if why:
        raise board.BoardError(f"part {pid} cannot be sent: " + "; ".join(why[:6]))
    fp = fingerprint(d, pid, pp)
    with shotnotes.locked(board.cpath(d)):
        b = board.load(d)
        row = (b.setdefault("parts", {})).setdefault(pid, {})
        row["round"] = int(row.get("round") or 0) + 1
        row["sent_at"], row["sent_fp"] = board.now(), fp
        board.save(d, b)
    board._history(d, {"part": pid, "round": row["round"], "sent": True})
    return row


def approve(d: Path, pid: str, base: str = None, source: str = "chat", by: str = "local", pp: dict = None) -> tuple:
    """(code, reasons): 0 approved · 1 the part has problems · 4 base is not the part's current fingerprint."""
    from filmcheck import points
    d = Path(d)
    pp = parts(d) if pp is None else pp
    fp = fingerprint(d, pid, pp)
    if base is not None and base != fp:
        return 4, [f"part {pid} changed since it was shown: reload"]
    why = problems(d, pid, pp)
    if why:
        return 1, why

    def f(rv):
        rv["approved"][KEY.format(pid)] = {"fingerprint": fp, "at": points.now(), "by": by or "local", "source": source}
    points._save(d, f)
    _snapshot(d, pid, _get(d, pid, pp), board.load(d))
    return 0, []


def approve_clean(d: Path, source: str = "chat", by: str = "local") -> tuple:
    """Approving the whole Board of a film in parts approves every part that can be (spec edge case)."""
    pp = parts(d)
    done, why = [], []
    for pid in pp:
        if state(d, pid, pp) == "approved":
            continue
        code, w = approve(d, pid, None, source, by, pp)
        if code:
            why += [f"{pid}: {x}" for x in w[:3]]
        else:
            done.append(pid)
    return done, why


def overall(d: Path, pending: bool = False) -> str:
    """The Board point's state for a film in parts: approved when every part is."""
    try:
        pp = parts(d)
    except board.BoardError:
        return "ready"
    doc = board.film(d)
    st = [state(d, pid, pp, doc) for pid in pp]
    if st and all(s == "approved" for s in st):
        return "approved"
    if pending:
        return "waiting"
    if "stale" in st:
        return "stale"
    return "not_reached" if all(s == "not_reached" for s in st) else "ready"


def gate(d: Path, shots=None) -> list:
    """[] when video may be made of these shots (None = the whole film); else one reason per part that waits."""
    d = Path(d)
    try:
        pp = parts(d)
    except board.BoardError as e:
        return [e.message]
    want = list(pp) if shots is None else sorted({part_of(d, pp).get(s) for s in shots} - {None},
                                                 key=list(pp).index)
    doc = board.film(d)
    why = []
    for pid in want:
        st = state(d, pid, pp, doc)
        if st == "approved":
            continue
        what = {"stale": "changed since it was approved", "not_reached": "has no flipbooks yet"}.get(st, "is not approved")
        why.append(f"part {pid} {what} (approve it on the job page, or in the chat: sh bin/studio point approve "
                   f"{d.name} board --part {pid} --source chat)")
    return why


def summary(d: Path) -> list:
    """[{id, title, shots, state, block, remind, open_notes, approved_at, round}] for status and the app."""
    d = Path(d)
    pp = parts(d)
    if not pp:
        return []
    doc = board.film(d)
    s = board.summary(d)
    b = board.load(d)
    ap = _approved(d)
    allw = board.problems(d)
    out = []
    try:                                           # specs/076 FR-021: shots whose shared action is not approved yet
        from filmcheck import rmactions
        waiting = rmactions.unapproved_shots(d, [x for p in pp.values() for x in p["shots"]])
    except Exception:                              # noqa: BLE001 - a broken actions list shows on the Actions step
        waiting = {}
    for pid, p in pp.items():
        rows = [s["shots"].get(x) or {} for x in p["shots"]]
        a = ap.get(KEY.format(pid)) or {}
        out.append({"id": pid, "title": p["title"], "shots": p["shots"], "state": state(d, pid, pp, doc),
                    "fingerprint": fingerprint(d, pid, pp, doc),
                    "block": sum(1 for r in rows if r.get("block")),
                    "remind": sum(1 for r in rows if not r.get("block") and r.get("remind")),
                    "open_notes": sum(s["open_notes"].get(x, 0) for x in p["shots"]),
                    "problems": len(problems(d, pid, pp, allw)),
                    "approved_at": a.get("at"), "round": ((b.get("parts") or {}).get(pid) or {}).get("round", 0),
                    "actions_waiting": {x: waiting[x] for x in p["shots"] if x in waiting}})
    return out


# ---------- specs/076 R6: the default parts of a film ----------
SPLIT_S, SPLIT_SHOTS = 120, 35         # a chapter over 2 min, or well over ~30 shots (C01 of coin-flip: 31 stays whole), is split
RUN_MIN, RUN_MAX = 45, 90              # a film without chapters: runs of 45–90 s


def _set_of(d: Path, doc: dict) -> dict:
    """{shot: its set}: the first …Set component the shot reaches (the same reach as the shot hashes), or ""."""
    F, _ = board._rm()
    rm = doc["rm"]
    h = F.helpers(rm)
    p = rm["dir"] / "episode" / "shots.tsx"
    src = p.read_text(encoding="utf-8") if p.is_file() else ""
    import re
    hits = list(re.finditer(r"^export const (S[0-9]{1,3}[a-z]?)\b", src, re.M))
    out = {}
    for i, m in enumerate(hits):
        block = src[m.start():hits[i + 1].start() if i + 1 < len(hits) else len(src)]
        names = [n for n in F._reach(block, h) if n.endswith("Set") and n[:1].isupper()]
        out[m.group(1)] = names[0] if len(names) == 1 else ",".join(sorted(names))
    return out


def _split(run: list, secs: dict, sets: dict, max_s: float, max_n: int) -> list:
    """Split a run of shots at the set change nearest its middle until every piece fits."""
    total = sum(secs[s] for s in run)
    if total <= max_s and len(run) <= max_n or len(run) < 2:
        return [run]
    mid, acc, best = total / 2, 0.0, None
    for i in range(1, len(run)):
        acc += secs[run[i - 1]]
        score = abs(acc - mid) + (0 if sets.get(run[i]) != sets.get(run[i - 1]) else total)   # set changes first
        if best is None or score < best[0]:
            best = (score, i)
    i = best[1]
    return _split(run[:i], secs, sets, max_s, max_n) + _split(run[i:], secs, sets, max_s, max_n)


def propose(d: Path) -> dict:
    """{part id: {"title", "shots": "S1-S31", "seconds", "count"}} by the owner's sizes (2026-12-18): chapters, a chapter
    over 2 min or 30 shots split at the set change nearest its middle; no chapters → runs of 45–90 s at set changes."""
    d = Path(d)
    doc = board.film(d)
    F, _ = board._rm()
    rows = F.ranges(doc["rm"], doc["shots"])
    fps = doc["fps"]
    secs = {s: (b - a) / fps for s, a, b in rows}
    sets = _set_of(d, doc)
    ch = board.chapters(doc)
    runs = []
    if ch:
        try:
            titles = {r["id"]: r.get("title", "") for r in json.loads((d / "episode" / "chapters.json").read_text(encoding="utf-8"))}
        except (OSError, ValueError, KeyError, TypeError):
            titles = {}
        cur = None
        for s in doc["shots"]:
            c = ch.get(s) or (cur[0] if cur else "C00")
            if not cur or cur[0] != c:
                cur = [c, []]
                runs.append(cur)
            cur[1].append(s)
        out = {}
        for c, shots in runs:
            pieces = _split(shots, secs, sets, SPLIT_S, SPLIT_SHOTS)
            for i, p in enumerate(pieces):
                pid = c if len(pieces) == 1 else f"{c}{'abcdefghij'[i]}"
                out[pid] = {"title": titles.get(c, ""), "shots": p}
    else:
        pieces = _split(list(doc["shots"]), secs, sets, RUN_MAX, SPLIT_SHOTS)
        out, merged = {}, []
        for p in pieces:                     # a piece shorter than RUN_MIN joins the one before it when that still fits
            if merged and sum(secs[s] for s in p) < RUN_MIN and sum(secs[s] for s in merged[-1] + p) <= RUN_MAX:
                merged[-1] = merged[-1] + p
            else:
                merged.append(p)
        out = {f"P{i + 1}": {"title": "", "shots": p} for i, p in enumerate(merged)}
    return {pid: {"title": v["title"], "shots": f"{v['shots'][0]}-{v['shots'][-1]}", "count": len(v["shots"]),
                  "seconds": round(sum(secs[s] for s in v["shots"]), 1)} for pid, v in out.items()}


def write_parts(d: Path, prop: dict, force: bool = False) -> None:
    """Store a proposal in episode.json → board.parts; refused while a part is approved (unless force)."""
    d = Path(d)
    if not force and any(k.startswith("board@") for k in _approved(d)):
        raise board.BoardError("a part is approved: changing the parts would drop its approval (add --force)", code="parts")
    p = d / "episode" / "episode.json"
    ep = json.loads(p.read_text(encoding="utf-8"))
    ep.setdefault("board", {})["parts"] = {pid: ({"shots": v["shots"], "title": v["title"]} if v.get("title") else v["shots"])
                                           for pid, v in prop.items()}
    p.write_text(json.dumps(ep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
