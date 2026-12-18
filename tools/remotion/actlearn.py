"""specs/072 FR-012: measure the acting of a reference set the same way `remotion acting` measures a film.

`remotion acting-learn <set> [--videos v01,v02] [--n 60]` labels up to n reference shots (spread evenly over the
videos, shots ≥ 1 s) on 24-frame sheets with the same independent labeler, and writes
references/<set>/profile/acting.json:
  rates             median / p25 / p75 of mouth, face, pose, total changes per second (most active character)
  by_kind           the same medians for shots with words heard (talk) and without (quiet)
  narration_mouth_share  of the sheets with words heard and a visible character, the share where a mouth moves
                         at least twice (2 s)
  narration_default 'hero' when that share is ≥ 0.30 (mouths move with the words), else 'off'
"""
import json
import time
from pathlib import Path

import refdata
from acting import label, rate, sheet
from strip import ref_video


def _q(xs: list, q: float):
    xs = sorted(xs)
    if not xs:
        return None
    return xs[min(len(xs) - 1, int(q * (len(xs) - 1) + 0.5))]


def learn(name: str, videos=None, n: int = 60) -> dict:
    vids = videos or [v["id"] for v in refdata.videos(name)]
    cand = []
    for v in vids:
        for s in refdata.shots(name, v).values():
            if float(s["t1"]) - float(s["t0"]) >= 1.0:
                cand.append((v, s))
    if not cand:
        raise refdata.RefError(f"references/{name}: no shot of 1 s or more", f"sh bin/studio learn run {name}")
    step = max(1, len(cand) // max(1, n))
    pick = cand[::step][:n]
    d = refdata.profile(name) / "acting"
    d.mkdir(parents=True, exist_ok=True)
    items, meta = [], {}
    words = {v: refdata.words(name, v) or [] for v in vids}
    for v, s in pick:
        t0, t1 = float(s["t0"]), max(float(s["t0"]) + 0.1, float(s["t1"]) - 0.1)
        p = d / f"ref-{v}_{s['id']}.jpg"
        if not p.is_file():
            sheet(ref_video(name, v), t0, t1, p)
        dur = min(2.0, t1 - t0)
        a = max(t0, (t0 + t1) / 2 - dur / 2)
        heard = sum(1 for w in words[v] if a <= float(w.get("start", w.get("s", -1))) < a + dur)
        items.append((f"{v}:{s['id']}", str(p)))
        meta[f"{v}:{s['id']}"] = {"words": heard, "set": s.get("set"), "scale": s.get("scale")}
    lab = label(items)
    rows = {}
    for i, _ in items:
        r = rate(lab.get(i, []))
        rows[i] = {**r, **meta[i]}
    keys = ("mouth", "face", "pose", "total")
    seen = [r for r in rows.values() if r["n"]]
    talk = [r for r in seen if r["words"] >= 2]
    quiet = [r for r in seen if r["words"] < 2]
    share = round(sum(1 for r in talk if r["mouth"] * 2 >= 2) / len(talk), 2) if talk else 0.0
    out = {
        "set": name, "videos": vids, "shots_measured": len(rows), "with_character": len(seen),
        "rates": {k: {"median": _q([r[k] for r in seen], 0.5), "p25": _q([r[k] for r in seen], 0.25),
                      "p75": _q([r[k] for r in seen], 0.75)} for k in keys},
        "by_kind": {"talk": {k: _q([r[k] for r in talk], 0.5) for k in keys}, "quiet": {k: _q([r[k] for r in quiet], 0.5) for k in keys}},
        "narration_mouth_share": share,
        "narration_default": "hero" if share >= 0.30 else "off",
        "measured_at": time.strftime("%Y-%m-%d"),
        "shots": rows,
    }
    (refdata.profile(name) / "acting.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out
