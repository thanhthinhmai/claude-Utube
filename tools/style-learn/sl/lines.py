"""specs/067 US1: the sentences said over each reference shot and the markers inside it (research R3).

    from_words(words)        → sentences from words.json alone (split at . ? ! and pauses ≥ PAUSE_S), no markers
    per_shot(shots, s, m)    → {shot id: {t0, t1, said, also, markers}}
    lines_set(set, videos)   → writes references/<set>/profile/<v>/lines.json
"""
import re

from . import refset
from .refset import StepError

PAUSE_S = 0.6        # words-only fallback: a pause this long ends a sentence
ALSO_S = 0.3         # a sentence is also named in another shot it overlaps by at least this


def from_words(words):
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end = re.search(r"[.?!][\"')\]]*$", w["word"].strip()) or nxt is None or nxt["start"] - w["end"] >= PAUSE_S
        if end:
            out.append({"text": " ".join(x["word"].strip() for x in cur), "start": cur[0]["start"], "end": cur[-1]["end"]})
            cur = []
    return out


def _ov(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def per_shot(shots, sents, markers):
    out = {s["id"]: {"t0": s["t0"], "t1": s["t1"], "said": [], "also": [], "markers": []} for s in shots}
    for se in sents:
        a0, a1 = se["start"], max(se["end"], se["start"])
        ovs = [(_ov(a0, a1, s["t0"], s["t1"]), s["id"]) for s in shots]
        best = max(ovs, default=(0, None))
        if best[0] <= 0:      # zero-length or between shots: the shot holding its start
            hold = next((s["id"] for s in shots if s["t0"] <= a0 < s["t1"]), None)
            if hold:
                out[hold]["said"].append(se["text"])
            continue
        out[best[1]]["said"].append(se["text"])
        for o, sid in ovs:
            if sid != best[1] and o >= ALSO_S:
                out[sid]["also"].append(se["text"])
    for m in markers:
        hold = next((s["id"] for s in shots if s["t0"] <= m["t"] < s["t1"]), None)
        if hold is None and shots and m["t"] >= shots[-1]["t1"]:
            hold = shots[-1]["id"]
        if hold:
            out[hold]["markers"].append({"kind": m["kind"], "t": m["t"]})
    return out


def lines_set(name: str, videos=None, log=print) -> int:
    """→ exit code: 0 written · 3 shots.json or words.json missing (the command that makes it is named)."""
    data = refset.load(name)
    vids = [v for v in data["videos"] if not videos or v["id"] in videos]
    if not vids:
        raise StepError(f"không có video nào khớp {videos} trong bộ {name}")
    for v in vids:
        prof = refset.profile_dir(name, v["id"])
        if not (prof / "shots.json").exists():
            log(f"✗ {v['id']}: chưa có shots.json. Chạy trước: sh bin/studio learn shots {name}")
            return 3
        if not (prof / "words.json").exists():
            log(f"✗ {v['id']}: chưa có words.json. Chạy trước: sh bin/studio learn transcribe {name}")
            return 3
        shots = refset.read_json(prof / "shots.json")["shots"]
        cp = prof / "captions.json"
        cap = refset.read_json(cp) if cp.exists() else None
        if cap and cap.get("source") != "none" and cap.get("sentences"):
            sents, marks, src = cap["sentences"], cap.get("markers") or [], f"phụ đề {cap['source']}"
        else:
            sents = from_words(refset.read_json(prof / "words.json").get("words") or [])
            marks, src = [], "words.json (không có phụ đề" + ("" if cap else f"; chạy sh bin/studio learn captions {name}") + ")"
        out = per_shot(shots, sents, marks)
        refset.write_json(prof / "lines.json", out)
        n_said = sum(1 for x in out.values() if x["said"] or x["also"])
        log(f"✓ {v['id']}: lines.json, {len(out)} shot ({n_said} có lời), {len(sents)} câu, {len(marks)} marker, từ {src}")
    return 0
