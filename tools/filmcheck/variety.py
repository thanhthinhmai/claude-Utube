"""Set variety of a long What If film (specs/064): qc plan rules per window and the script's anchors.

Thresholds come from my-styles/<film.json → template, or the film's style>/variety.json (written by
`learn variety <set> --write <style>`), else the What If default tools/remotion/variety.json (measured on the
long reference set). Per window of `window_s` seconds (a last piece shorter than half joins the one before; a film
shorter than the window is one window):
  set_share      the most used set holds more than set_share_max of the window's time   (block)
  set_top3       the three most used sets hold more than set_top3_max                   (block)
  set_count      fewer distinct sets than sets_min                                       (block)
  design_repeat  one shot design (episode.json → shots[].design) used more than design_repeat_max times (block)
  set_missing / design_missing  the plan does not name sets / designs                    (warn)
A window's set rules are keyed to its first shot (qc except <film> <first shot> set_share); design_repeat is keyed
per shot, and a shot excepted for it is not counted. Exceptions are the user's only (tiers.VARIETY_RULES).
anchors(): the script's `at` anchors per paragraph (script check, warnings only)."""
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = HERE.parents[0] / "remotion" / "variety.json"
SET_RULES = ("set_share", "set_top3", "set_count")
RULES = SET_RULES + ("design_repeat",)
FALLBACK = {"window_s": 146.0, "min_film_s": 60, "set_share_max": 0.21, "set_top3_max": 0.47, "sets_min": 12,
            "design_repeat_max": 3, "anchor_every": 2, "anchor_gap_max": 3}


def _read(p: Path):
    try:
        doc = json.loads(Path(p).read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def thresholds(d: Path) -> dict:
    """{…limits, "source": <path label>}: the film's style variety.json, else the What If default."""
    from filmcheck import stylerefs
    d = Path(d)
    slugs = []
    film = _read(d / "film.json") or {}
    for k in ("template", "style"):
        if isinstance(film.get(k), str) and film[k]:
            slugs.append(film[k])
    try:
        s = stylerefs.slug_of(d)
        if s:
            slugs.append(s)
    except Exception:                            # noqa: BLE001 — no style is fine
        pass
    for slug in dict.fromkeys(slugs):
        p = stylerefs.style_dir(d, slug) / "variety.json"
        doc = _read(p)
        if doc:
            return {**FALLBACK, **doc, "source": f"my-styles/{slug}/variety.json"}
    doc = _read(DEFAULT)
    if doc:
        return {**FALLBACK, **doc, "source": "tools/remotion/variety.json"}
    return {**FALLBACK, "source": "built-in"}


def windows(dur: float, w: float) -> list:
    if dur <= w:
        return [(0.0, float(dur))]
    out, a = [], 0.0
    while a < dur - 1e-9:
        out.append((a, min(a + w, float(dur))))
        a += w
    if len(out) > 1 and out[-1][1] - out[-1][0] < w / 2:
        last = out.pop()
        out[-1] = (out[-1][0], last[1])
    return out


def _issue(rule, ref, at, measure, limit, text, fix, severity="block"):
    from filmcheck import rhythm
    return rhythm._issue(rule, ref, at, measure, limit, text, fix, severity)


def _in(shots, a, b):
    return [(s, min(b, s["t1"]) - max(a, s["t0"])) for s in shots if min(b, s["t1"]) - max(a, s["t0"]) > 1e-6]


def rules(d: Path, shots: list, dur: float, exc=()) -> tuple:
    """(issues, measures). Only for a What If film of at least min_film_s seconds; [] otherwise."""
    lim = thresholds(d)
    if not shots or dur < float(lim["min_film_s"]):
        return [], {}
    excepted = {(e.get("shot"), e.get("rule")) for e in exc or []}
    w = float(lim["window_s"])
    issues, per = [], []
    for a, b in windows(dur, w):
        inside = _in(shots, a, b)
        if not inside:
            continue
        first = inside[0][0]
        held = Counter()
        for s, t in inside:
            held[s.get("set") or "?"] += t
        total = sum(held.values())
        top = held.most_common(3)
        share, share3 = top[0][1] / total, sum(v for _, v in top) / total
        span = f"{a:.0f}–{b:.0f} s"
        per.append({"window": [round(a, 2), round(b, 2)], "first": first["id"], "sets": len(held),
                    "top": round(share, 3), "top_set": top[0][0], "top3": round(share3, 3)})
        on_top = [s["id"] for s, _ in inside if (s.get("set") or "?") == top[0][0]]
        if share > lim["set_share_max"] + 1e-9:
            issues.append(_issue("set_share", first["id"], a, round(share, 3), f"≤ {lim['set_share_max']:g}",
                                 f"window {span}: set {top[0][0]!r} holds {share:.0%} of the time "
                                 f"(shots {', '.join(on_top)})",
                                 "move some of these shots to the place, time or object their sentence names (a new set)"))
        if share3 > lim["set_top3_max"] + 1e-9:
            issues.append(_issue("set_top3", first["id"], a, round(share3, 3), f"≤ {lim['set_top3_max']:g}",
                                 f"window {span}: the three most used sets ({', '.join(repr(k) for k, _ in top)}) hold "
                                 f"{share3:.0%} of the time",
                                 "give sentences their own place: a new room, street, time of day or object close-up"))
        if len(held) < int(lim.get("sets_min") or 0):
            issues.append(_issue("set_count", first["id"], a, len(held), f"≥ {lim['sets_min']}",
                                 f"window {span}: only {len(held)} sets", "add sets that follow the narration"))
        by_design = defaultdict(list)
        for s, _ in inside:
            if s.get("design") and (s["id"], "design_repeat") not in excepted:
                by_design[s["design"]].append(s)
        for k, ss in by_design.items():
            if len(ss) > int(lim["design_repeat_max"]):
                over = ss[int(lim["design_repeat_max"])]
                issues.append(_issue("design_repeat", over["id"], over["t0"], len(ss), f"≤ {lim['design_repeat_max']}",
                                     f"window {span}: design {k!r} used {len(ss)} times "
                                     f"(shots {', '.join(s['id'] for s in ss)})",
                                     "change the design: another card form (bar, map, clock, icon row), another "
                                     "object or angle for the close-up"))
    missing = [s["id"] for s in shots if not s.get("set_named")]
    if missing:
        issues.append(_issue("set_missing", missing[0], None, len(missing), "0",
                             f"{len(missing)} shot(s) have no set in episode.json → shots (set from the shot size): "
                             f"{', '.join(missing[:12])}{' …' if len(missing) > 12 else ''}",
                             "name each shot's set (the place its sentence is in)", severity="warn"))
    nodesign = [s["id"] for s in shots if not s.get("design")]
    if len(nodesign) * 2 > len(shots):
        issues.append(_issue("design_missing", nodesign[0], None, len(nodesign), f"≤ {len(shots) // 2}",
                             f"{len(nodesign)} of {len(shots)} shots have no design in episode.json → shots",
                             "give each shot a design (cu:phone, card:bar, schematic …)", severity="warn"))
    return issues, {"variety": {"source": lim["source"], "window_s": w, "windows": per}}


# ---------------------------------------------------------------- the script's anchors (US2)
def _sentences(text: str) -> list:
    """[(start, end)] character spans of the sentences of a paragraph."""
    out, a = [], 0
    for m in re.finditer(r"[.!?]+[\"')\]]*(?=\s|$)", text):
        b = m.end()
        if text[a:b].strip():
            out.append((a, b))
        a = b
    if text[a:].strip():
        out.append((a, len(text)))
    return out


def anchors(script: list, lim: dict = None) -> list:
    """Warnings for the script's paragraphs ([{beat, text, at: [...]}, …] from episode.json → script)."""
    lim = {**FALLBACK, **(lim or {})}
    paras = [p for p in script or [] if isinstance(p, dict) and (p.get("text") or "").strip()]
    if not paras:
        return []
    if not any(p.get("at") for p in paras):
        return [{"rule": "script_anchors", "severity": "warn", "ref": "script",
                 "text": "no paragraph lists its anchors (at: the words that name a new place, time or object)",
                 "fix": "add at: [...] to each paragraph of episode.json → script, words copied from the text"}]
    out, prev = [], None
    for i, p in enumerate(paras):
        text = p["text"]
        low = text.lower()
        spans = _sentences(text)
        ref = p.get("beat") or p.get("chapter") or f"P{i + 1}"
        hit = [False] * len(spans)
        new = 0
        for a in p.get("at") or []:
            k = low.find(str(a).lower().strip())
            if not str(a).strip() or k < 0:
                out.append({"rule": "script_anchor_missing", "severity": "warn", "ref": ref,
                            "text": f"{ref}: anchor {a!r} is not in the text", "fix": "copy the anchor's words from the text"})
                continue
            j = next((n for n, (x, y) in enumerate(spans) if x <= k < y), None)
            if j is not None:
                hit[j] = True
            if str(a).lower().strip() != prev:
                new += 1
            prev = str(a).lower().strip()
        need = math.ceil(len(spans) / float(lim["anchor_every"]))
        if new < need:
            out.append({"rule": "script_anchors", "severity": "warn", "ref": ref, "measure": new, "limit": f"≥ {need}",
                        "text": f"{ref}: {new} new anchor(s) for {len(spans)} sentences (target one every "
                                f"{lim['anchor_every']:g} sentences)",
                        "fix": "name a concrete place, time or object in more sentences; jump in story time"})
        run, start = 0, None
        for n, h in enumerate(hit + [True]):
            if not h:
                run, start = run + 1, start if start is not None else n
                continue
            if run > int(lim["anchor_gap_max"]):
                first = text[spans[start][0]:spans[start][1]].strip()
                out.append({"rule": "script_anchors", "severity": "warn", "ref": ref, "measure": run,
                            "limit": f"≤ {lim['anchor_gap_max']}",
                            "text": f"{ref}: {run} sentences in a row with no anchor, from {first[:60]!r}",
                            "fix": "give one of these sentences a place, a time or an object"})
            run, start = 0, None
    return out
