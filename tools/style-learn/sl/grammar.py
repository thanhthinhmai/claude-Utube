"""The cutting grammar of a reference set (specs/043 R6, FR-006/FR-013): `learn grammar <set> [--write <style>]`.

Reads references/<set>/profile/v*/shots.json (the two-pass labels joined into scale, scale_end, angle, framing, place)
and measures, per cut between two labelled shots of one video:
  step_share       size steps on the 5-level order huge–wide–med–cu–ecu (insert left out): "0", "1", "2", "3+"
  direction_share  tighter / looser / same
  run_p95, run_max same-size runs
  angle_share      eye / ots / high / top / low;  high_by_size: share of high cameras per size
  framing_share    single / two / group / crowd / none
  open_share       the size of the first shot of each visit to a place (a scene opener)
  end              the last shot of each video: length over the video's median, pull share (ends looser)
  pairs            "size|height|framing>size|height|framing" → {n, p (given the first state), evidence (≤ 5 cuts)}
  step_evidence, open_evidence  ≤ 5 reference cuts / shots per value
Evidence ids are "v01:S004>v01:S005" (cuts) or "v01:S004" (shots), the ids of my-styles/<style>/camera/ frames."""
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from sl import refset

ORDER = ("huge", "wide", "med", "cu", "ecu")
EVIDENCE_N = 5


def _height(r: dict):
    a = r.get("angle")
    if a in ("high", "top", "low"):
        return a
    if a == "ots":
        return "eye"
    h = r.get("cam_height")
    return h if h in ("eye", "high", "top", "low") else ("eye" if a == "eye" else None)


def _step_key(a: str, b: str):
    if a not in ORDER or b not in ORDER:
        return None
    s = abs(ORDER.index(b) - ORDER.index(a))
    return str(s) if s < 3 else "3+"


def _key(r: dict) -> str:
    return f"{r['scale']}|{_height(r) or 'eye'}|{'ots' if r.get('angle') == 'ots' else (r.get('framing') or 'none')}"


def load_rows(set_name: str) -> dict:
    """{video: [rows ordered by t0]} with the label fields; rows without a scale stay (they break runs and pairs)."""
    prof = refset.set_dir(set_name) / "profile"
    out = {}
    for f in sorted(prof.glob("v*/shots.json")):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        rows = sorted(doc.get("shots") or [], key=lambda r: float(r.get("t0") or 0))
        out[f.parent.name] = rows
    return out


def _share(c: Counter) -> dict:
    n = sum(c.values())
    return {k: round(v / n, 4) for k, v in c.most_common()} if n else {}


def _pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def measure(videos: dict) -> dict:
    steps, dirs = Counter(), Counter()
    step_ev = defaultdict(list)
    runs = []
    angles, framings = Counter(), Counter()
    by_size_h = defaultdict(Counter)
    opens, open_ev = Counter(), defaultdict(list)
    pairs = defaultdict(Counter)
    pair_ev = defaultdict(list)
    ends_ratio, ends_pull = [], 0
    n_shots = n_cuts = 0
    for vid, rows in videos.items():
        lab = [r for r in rows if r.get("scale")]
        n_shots += len(lab)
        for r in lab:
            if r.get("angle"):
                angles[r["angle"]] += 1
            if r.get("framing"):
                framings[r["framing"]] += 1
            h = _height(r)
            if h:
                by_size_h[r["scale"]][h] += 1
        prev_place = None
        for r in rows:
            pl = r.get("place") or r.get("set")
            if pl and pl != prev_place and r.get("scale"):
                opens[r["scale"]] += 1
                if len(open_ev[r["scale"]]) < EVIDENCE_N:
                    open_ev[r["scale"]].append(f"{vid}:{r['id']}")
            if pl:
                prev_place = pl
        run, run_size = 0, None
        for a, b in zip(rows, rows[1:]):
            sa, sb = a.get("scale"), b.get("scale")
            if not sa or not sb:
                continue
            ev = f"{vid}:{a['id']}>{vid}:{b['id']}"
            k = _step_key(sa, sb)
            if k is not None:
                n_cuts += 1
                steps[k] += 1
                if len(step_ev[k]) < EVIDENCE_N:
                    step_ev[k].append(ev)
                d = ORDER.index(sb) - ORDER.index(sa)
                dirs["same" if d == 0 else ("tighter" if d > 0 else "looser")] += 1
            pk = f"{_key(a)}>{_key(b)}"
            pairs[_key(a)][_key(b)] += 1
            if len(pair_ev[pk]) < EVIDENCE_N:
                pair_ev[pk].append(ev)
        for r in rows:
            s = r.get("scale")
            if s in ORDER and s == run_size:
                run += 1
            else:
                if run:
                    runs.append(run)
                run, run_size = (1, s) if s in ORDER else (0, None)
        if run:
            runs.append(run)
        durs = [float(r["t1"]) - float(r["t0"]) for r in rows if r.get("t1") is not None]
        if rows and durs:
            last = rows[-1]
            med = statistics.median(durs)
            if med > 0:
                ends_ratio.append((float(last["t1"]) - float(last["t0"])) / med)
            se, s = last.get("scale_end"), last.get("scale")
            if s in ORDER and se in ORDER and ORDER.index(se) < ORDER.index(s):
                ends_pull += 1
    pairs_out = {}
    for a, cs in pairs.items():
        tot = sum(cs.values())
        for b, n in cs.items():
            pairs_out[f"{a}>{b}"] = {"n": n, "p": round(n / tot, 4), "evidence": pair_ev[f"{a}>{b}"]}
    high_by = {}
    for s, c in by_size_h.items():
        t = sum(c.values())
        if t:
            high_by[s] = round((c["high"] + c["top"]) / t, 4)
    return {"version": 1, "shots": n_shots, "cuts": n_cuts, "videos": len(videos),
            "step_share": _share(steps), "direction_share": _share(dirs),
            "run_p95": _pct(runs, 0.95), "run_max": max(runs) if runs else None,
            "angle_share": _share(angles), "high_by_size": high_by, "framing_share": _share(framings),
            "open_share": _share(opens),
            "end": {"dur_over_median": round(statistics.median(ends_ratio), 3) if ends_ratio else None,
                    "pull_share": round(ends_pull / len(videos), 3) if videos else None},
            "pairs": pairs_out, "step_evidence": dict(step_ev), "open_evidence": dict(open_ev)}


def learn(set_name: str) -> dict:
    vids = load_rows(set_name)
    if not vids:
        raise refset.UsageError(f"references/{set_name}/profile/v*/shots.json: none (learn shots + learn label first)")
    g = measure(vids)
    if not g["cuts"]:
        raise refset.UsageError(f"references/{set_name}: no labelled cuts (learn label {set_name})")
    g["source_set"] = set_name
    return g


def lines(g: dict) -> list:
    st = g["step_share"]
    out = [f"Grammar of {g.get('source_set')}: {g['videos']} video(s), {g['shots']} labelled shot(s), {g['cuts']} cut(s)",
           "  size steps: " + " · ".join(f"{k}: {st.get(k, 0) * 100:.1f} %" for k in ("0", "1", "2", "3+")),
           "  direction: " + " · ".join(f"{k} {v * 100:.1f} %" for k, v in g["direction_share"].items()),
           f"  same-size runs: p95 {g['run_p95']}, longest {g['run_max']}",
           "  angle: " + " · ".join(f"{k} {v * 100:.1f} %" for k, v in g["angle_share"].items()),
           "  high by size: " + " · ".join(f"{k} {v * 100:.0f} %" for k, v in g["high_by_size"].items()),
           "  opens: " + " · ".join(f"{k} {v * 100:.1f} %" for k, v in g["open_share"].items()),
           f"  last shot: {g['end']['dur_over_median']}× the median length, {g['end']['pull_share'] * 100:.0f} % pull out",
           f"  pairs: {len(g['pairs'])} kinds of cut"]
    return out


def write(g: dict, style_dir: Path) -> Path:
    p = Path(style_dir) / "grammar.json"
    refset.write_json(p, g)
    return p
