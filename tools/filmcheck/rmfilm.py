"""Remotion films (specs/044 T029, T030): the shot list, the plan input and the narration the tiers read.

A Remotion film keeps its shots in episode/timeline.json (frames [a, b)) and its word times in episode/words.json
({w, s, e, p, b}: seconds in the film, b = the script beat). The tiers read the same shapes as for a page film:
  - shots [{id, t0, t1, set}] in seconds;
  - narration.json + .check/rm-words.json (one line per script beat, words relative to the line).
Frames for tier 2 are drawn by `sh bin/studio remotion frames` (tools/remotion/cli.py).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


PLAN_V = 2                                       # specs/064: shots carry set_named and design


def is_remotion(d: Path) -> bool:
    try:
        return json.loads((Path(d) / "film.json").read_text(encoding="utf-8")).get("engine") == "remotion"
    except (OSError, ValueError, AttributeError):
        return False


def timeline(d: Path) -> dict:
    return json.loads((Path(d) / "episode" / "timeline.json").read_text(encoding="utf-8"))


def shots(d: Path) -> list:
    tl = timeline(d)
    fps = float(tl.get("fps") or 30)
    meta = {s.get("id"): s for s in tl.get("shots") or [] if isinstance(s, dict)}
    try:                                         # specs/064: set and design as planned in episode.json → shots
        ep = json.loads((Path(d) / "episode" / "episode.json").read_text(encoding="utf-8")).get("shots") or []
        plan = {s.get("id"): s for s in ep if isinstance(s, dict)}
    except (OSError, ValueError, AttributeError):
        plan = {}

    def row(s):
        m, p = meta.get(s["shot"]) or {}, plan.get(s["shot"]) or {}
        r = {"id": s["shot"], "t0": round(s["a"] / fps, 4), "t1": round(s["b"] / fps, 4),
             "set": str(p.get("set") or m.get("set") or m.get("size") or p.get("size") or "")}
        if p.get("set") or m.get("set"):
            r["set_named"] = True
        if p.get("design") or m.get("design"):
            r["design"] = str(p.get("design") or m.get("design"))
        return r
    return [row(s) for s in tl["segments"]]


def marks(d: Path) -> list:
    """[[t0, t1, set, id]] as window.SHOTS / out/shots.json."""
    return [[s["t0"], s["t1"], s["set"], s["id"]] for s in shots(d)]


def _beats_by_count(words: list, script: list) -> list:
    """Words without a beat index (wi voice.py writes none): give each script beat as many words as its text has."""
    counts = [len(re.sub(r"[^\w\s']", " ", (b.get("text") or "") if isinstance(b, dict) else "").split()) for b in script]
    out, k = [], 0
    for b, n in enumerate(counts):
        for w in words[k:k + n]:
            out.append(dict(w, b=b))
        k += n
    last = max(len(counts) - 1, 0)
    out += [dict(w, b=last) for w in words[k:]]
    return out


def write_narration(d: Path) -> bool:
    """narration.json from episode/words.json (one line per script beat). False when there are no words yet."""
    d = Path(d)
    src = d / "episode" / "words.json"
    try:
        words = json.loads(src.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not words:
        return False
    try:
        script = json.loads((d / "episode" / "episode.json").read_text(encoding="utf-8")).get("script") or []
    except (OSError, ValueError):
        script = []
    if not any("b" in w for w in words):
        words = _beats_by_count(words, script)
    lines, per, order = [], {}, []
    for w in words:
        b = int(w.get("b") or 0)
        if b not in per:
            per[b] = []
            order.append(b)
        per[b].append(w)
    for b in order:
        ws = per[b]
        at = float(ws[0]["s"])
        lid = f"b{b:03d}"
        beat = script[b].get("beat") if b < len(script) and isinstance(script[b], dict) else None
        lines.append({"id": lid, "at": round(at, 3), "para": beat or f"beat {b + 1}",
                      "words": [[x["w"], round(float(x["s"]) - at, 3), round(float(x["e"]) - at, 3)] for x in ws],
                      "text": script[b].get("text") if beat else None})
    chk = d / ".check"
    chk.mkdir(exist_ok=True)
    (chk / "rm-words.json").write_text(json.dumps({ln["id"]: ln["words"] for ln in lines}), encoding="utf-8")
    (chk / "rm-lines.json").write_text(json.dumps([{"id": ln["id"], "text": ln["text"]} for ln in lines if ln["text"]],
                                                  ensure_ascii=False), encoding="utf-8")
    nar = {"source": "episode/words.json", "words_file": ".check/rm-words.json", "lines_file": ".check/rm-lines.json",
           "lines": [{"id": ln["id"], "at": ln["at"], "para": ln["para"]} for ln in lines]}
    p = d / "narration.json"
    new = json.dumps(nar, ensure_ascii=False, indent=1)
    if not p.is_file() or p.read_text(encoding="utf-8") != new:
        p.write_text(new, encoding="utf-8")
    return True


def plan_input(d: Path, fp: str) -> dict:
    tl = timeline(d)
    dur = tl["total"] / float(tl.get("fps") or 30)
    write_narration(d)
    return {"fingerprint": fp, "dur": dur, "shots": shots(d), "cues": None, "cues_from": "timeline.json", "cards": [],
            "cards_from": "timeline.json", "warnings": [], "cast": {}, "craft": None, "engine": "remotion",
            "plan_v": PLAN_V}


def frames(d: Path, job: dict) -> dict:
    """Draw the tier-2 frames with Remotion (or cut them from the current raw video). {mode, renderer, frames, motion}."""
    jf = Path(d) / ".check" / "rm-frames-job.json"
    jf.write_text(json.dumps(job), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "remotion" / "cli.py"), "frames", str(Path(d).resolve()), str(jf)],
                       capture_output=True, text=True)
    jf.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:] or f"remotion frames exited {r.returncode}")
    return json.loads(r.stdout.strip().splitlines()[-1])


def state(d: Path) -> dict:
    """specs/050 US4: {reuse_key, shot_hashes, mode: video|still, frames_gen} of a Remotion film (remotion state)."""
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "remotion" / "cli.py"), "state", str(Path(d).resolve())],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[-400:] or f"remotion state exited {r.returncode}")
    return json.loads(r.stdout.strip().splitlines()[-1])
