"""Set variety of a reference set (specs/064 US3, FR-007): `learn variety <set> [--window 146] [--write <style>]`.

Reads references/<set>/profile/v*/shots.json (the measured set id `set`, else the label `labels.a.place`) and
words.json. Per window of `window` seconds (the last window shorter than half is joined to the one before; a video
shorter than the window is one window), it measures:
  sets       distinct sets in the window
  top        the share of the window's time held by its most used set
  top3       the share held by its three most used sets
  max_visits the most times one set is come back to in the window (a visit = a run of shots on that set)
Per video: seconds between set changes (median) and sentences per set change.
Thresholds = median + 0.005, rounded to 2 places (set_share_max, set_top3_max). The design-repeat limit is a studio
rule (no reference label for it), written with "design_repeat_source": "studio".
Only numbers, the set name and counts are written: no channel name, no words (constitution, copyright)."""
import datetime
import json
import re
import statistics
from collections import Counter
from pathlib import Path

from sl import refset

WINDOW = 146.0
MIN_VIDEOS = 3
DESIGN_REPEAT = 3


def windows(dur: float, w: float) -> list:
    """[(a, b)] covering [0, dur): windows of w seconds; a last piece shorter than w/2 joins the one before."""
    if dur <= w:
        return [(0.0, dur)]
    out, a = [], 0.0
    while a < dur - 1e-9:
        out.append((a, min(a + w, dur)))
        a += w
    if len(out) > 1 and out[-1][1] - out[-1][0] < w / 2:
        last = out.pop()
        out[-1] = (out[-1][0], last[1])
    return out


def window_stats(rows: list, a: float, b: float) -> dict:
    """rows [{t0, t1, set}] → the window measures; time clipped to [a, b)."""
    held, seq = Counter(), []
    for r in rows:
        lo, hi = max(a, r["t0"]), min(b, r["t1"])
        if hi - lo <= 1e-9:
            continue
        held[r["set"]] += hi - lo
        if not seq or seq[-1] != r["set"]:
            seq.append(r["set"])
    total = sum(held.values()) or 1.0
    top = [v for _, v in held.most_common(3)]
    visits = Counter(seq)
    return {"sets": len(held), "top": round(top[0] / total, 4) if top else 0.0,
            "top3": round(sum(top) / total, 4) if top else 0.0, "max_visits": max(visits.values()) if visits else 0}


def _set_of(r: dict):
    s = r.get("set")
    if s:
        return str(s)
    p = ((r.get("labels") or {}).get("a") or {}).get("place")
    return str(p) if p else None


def _sentence_ends(words: list) -> int:
    return sum(1 for x in words if re.search(r"[.!?][\"')\]]*$", str(x.get("word") or x.get("w") or "").strip()))


def load_videos(set_name: str) -> tuple:
    """({video: rows}, {video: sentence count}, [skipped lines])."""
    prof = refset.set_dir(set_name) / "profile"
    vids, sents, skipped = {}, {}, []
    for f in sorted(prof.glob("v*/shots.json")):
        v = f.parent.name
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            skipped.append(f"{v}: shots.json cannot be read")
            continue
        rows = []
        for r in sorted(doc.get("shots") or [], key=lambda r: float(r.get("t0") or 0)):
            s = _set_of(r)
            if s is None:
                rows = None
                break
            rows.append({"t0": float(r["t0"]), "t1": float(r["t1"]), "set": s})
        if not rows:
            skipped.append(f"{v}: shots without a set label")
            continue
        vids[v] = rows
        try:
            w = json.loads((f.parent / "words.json").read_text(encoding="utf-8")).get("words") or []
            sents[v] = _sentence_ends(w)
        except (OSError, ValueError, AttributeError):
            sents[v] = None
    return vids, sents, skipped


def _q(xs: list) -> dict:
    xs = sorted(xs)
    if not xs:
        return {"median": None, "p25": None, "p75": None}
    if len(xs) == 1:
        return {"median": xs[0], "p25": xs[0], "p75": xs[0]}
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": round(statistics.median(xs), 4), "p25": round(q[0], 4), "p75": round(q[2], 4)}


def learn(set_name: str, window: float = WINDOW) -> dict:
    vids, sents, skipped = load_videos(set_name)
    if len(vids) < MIN_VIDEOS:
        raise ValueError(f"only {len(vids)} video(s) with set labels in {set_name} (need {MIN_VIDEOS}): "
                         + "; ".join(skipped))
    per_video, wins = [], []
    for v, rows in vids.items():
        dur = rows[-1]["t1"]
        ws = [dict(window_stats(rows, a, b), video=v, a=round(a, 2), b=round(b, 2)) for a, b in windows(dur, window)]
        wins += ws
        seq = [rows[0]]
        for r in rows[1:]:
            if r["set"] != seq[-1]["set"]:
                seq.append(r)
        gaps = [b["t0"] - a["t0"] for a, b in zip(seq, seq[1:])]
        changes = max(1, len(seq) - 1)
        per_video.append({"video": v, "seconds": round(dur, 1), "shots": len(rows), "sets": len({r["set"] for r in rows}),
                          "change_s": round(statistics.median(gaps), 2) if gaps else None,
                          "sentences_per_change": round(sents[v] / changes, 2) if sents.get(v) else None})
    keys = ("sets", "top", "top3", "max_visits")
    stats = {k: _q([w[k] for w in wins]) for k in keys}
    stats["change_s"] = _q([p["change_s"] for p in per_video if p["change_s"] is not None])
    stats["sentences_per_change"] = _q([p["sentences_per_change"] for p in per_video if p["sentences_per_change"]])
    return {"set": set_name, "window_s": window, "videos": len(vids), "windows": len(wins), "skipped": skipped,
            "stats": stats, "per_video": per_video}


def thresholds(g: dict) -> dict:
    """variety.json: the limits qc plan reads (specs/064 FR-007), with the evidence."""
    st = g["stats"]
    lim = lambda x: round(x + 0.005, 2)          # noqa: E731
    return {"window_s": g["window_s"], "min_film_s": 60, "set_share_max": lim(st["top"]["median"]),
            "set_top3_max": lim(st["top3"]["median"]), "sets_min": round(st["sets"]["p25"]),
            "design_repeat_max": DESIGN_REPEAT, "design_repeat_source": "studio", "anchor_every": 2, "anchor_gap_max": 3,
            "evidence": {"set": g["set"], "videos": g["videos"], "windows": g["windows"],
                         "measured": datetime.date.today().isoformat(),
                         **{k: {q: v[q] for q in ("median", "p25", "p75")} for k, v in st.items()}}}


def lines(g: dict) -> list:
    st = g["stats"]
    pct = lambda x: f"{x * 100:.1f} %" if x is not None else "-"     # noqa: E731
    out = [f"Set variety of {g['set']}: {g['videos']} video(s), {g['windows']} window(s) of {g['window_s']:g} s"]
    for k, name, f in (("sets", "sets per window", lambda x: f"{x:g}"), ("top", "most used set", pct),
                       ("top3", "three most used sets", pct), ("max_visits", "most visits to one set", lambda x: f"{x:g}"),
                       ("change_s", "seconds per set change", lambda x: f"{x:.2f}"),
                       ("sentences_per_change", "sentences per set change", lambda x: f"{x:.2f}")):
        q = st[k]
        if q["median"] is None:
            out.append(f"  {name}: -")
            continue
        out.append(f"  {name}: median {f(q['median'])} (p25 {f(q['p25'])}, p75 {f(q['p75'])})")
    for p in g["per_video"]:
        out.append(f"  {p['video']}: {p['seconds']:g} s, {p['shots']} shots, {p['sets']} sets, change every "
                   f"{p['change_s']} s, {p['sentences_per_change']} sentences per change")
    for s in g["skipped"]:
        out.append(f"  skipped {s}")
    return out


def write(g: dict, dest: Path) -> Path:
    p = Path(dest) / "variety.json"
    refset.write_json(p, thresholds(g))
    return p
