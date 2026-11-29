"""specs/042 US4: script beats of each whole reference video, aligned to its shots (`learn beats <set> --auto`).

One Opus call per video reads the time-stamped transcript (inside references/ only) and answers only where each beat
starts and its kind: hook, promise, escalation (one or more steps), turn, payoff, ending, end-card. No sentence comes
back and none is written. The tool then fills each beat's end, shots (the shots that start in it), length, words per
minute, pauses (gaps ≥ PAUSE s between words) and cuts per minute, and writes profile/beats.json in today's format
([{video, beats: [[kind, t0, t1], …], detail: [{kind, t0, t1, shots, wpm, pauses, cuts_per_min}, …]}]).
`beats_summary` gives the per-kind shares that STRUCTURE.md reports."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import refset
from .shots import shots_file

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmcheck import editor, models  # noqa: E402

KINDS = ["hook", "promise", "escalation", "turn", "payoff", "ending", "end-card"]
PAUSE = 0.6
SYSTEM = """You read the transcript of one narrated explainer video (time-stamped lines) and split it into its
structural beats. Kinds, in order: hook (the opening question or shock), promise (what the video will show),
escalation (each new step that raises the stakes; one or more, consecutive), turn (the point where things flip or
the cost appears), payoff (the answer or resolution), ending (the closing thought or call), end-card (outro after
the last narration, if any). Every video starts with a hook at 0. Answer only the start second and kind of each
beat, in time order. Never quote or paraphrase the transcript."""
SCHEMA = {"type": "object", "required": ["beats"], "properties": {"beats": {"type": "array", "minItems": 2, "items": {
    "type": "object", "required": ["kind", "t0"], "properties": {"kind": {"type": "string", "enum": KINDS},
                                                                   "t0": {"type": "number"}}}}}}


class BeatError(Exception):
    pass


def lines_of(words: list, gap: float = 1.2, most: int = 22) -> list:
    """Words grouped into short lines: [(t0, t1, text)]."""
    out, cur = [], []
    for w in words:
        if cur and (w["start"] - cur[-1]["end"] > gap or len(cur) >= most):
            out.append((cur[0]["start"], cur[-1]["end"], " ".join(x["word"] for x in cur)))
            cur = []
        cur.append(w)
    if cur:
        out.append((cur[0]["start"], cur[-1]["end"], " ".join(x["word"] for x in cur)))
    return out


def prompt(words: list, dur: float, shots: list) -> str:
    ls = "\n".join(f"[{a:.1f}–{b:.1f}] {t}" for a, b, t in lines_of(words))
    cuts = ", ".join(f"{r['t0']:.1f}" for r in shots[1:])
    return (f"Video length {dur:.1f} s. Cuts at: {cuts}\n\nTranscript:\n{ls}\n\n"
            "Return the beats (kind and start second) as JSON.")


def valid(ans, dur: float) -> list:
    bs = (ans or {}).get("beats") if isinstance(ans, dict) else None
    if not isinstance(bs, list) or not bs:
        return None
    out = []
    for b in bs:
        if not isinstance(b, dict) or b.get("kind") not in KINDS or not isinstance(b.get("t0"), (int, float)):
            return None
        out.append((b["kind"], max(0.0, min(float(b["t0"]), dur))))
    out.sort(key=lambda x: x[1])
    order = [KINDS.index(k) for k, _ in out]
    if order != sorted(order) or out[0][0] != "hook":
        return None
    if any(k == j and k != "escalation" for (k, _), (j, _) in zip(out, out[1:])):
        return None
    out[0] = ("hook", 0.0)
    return out


def ask(words: list, dur: float, shots: list, timeout: int = 900) -> tuple:
    env = {**os.environ}
    env.setdefault("XDG_CACHE_HOME", tempfile.gettempdir())
    models.helper_env(env)
    args = [editor.claude_bin(), "-p", "--system-prompt", SYSTEM, "--tools", "", "--json-schema", json.dumps(SCHEMA),
            "--output-format", "json", "--no-session-persistence", "--model", models.current()]
    for _ in range(2):
        try:
            p = subprocess.run(args, input=prompt(words, dur, shots), capture_output=True, text=True, timeout=timeout,
                               env=env)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise BeatError(f"the beat reader did not finish: {e}") from None
        try:
            out = json.loads(p.stdout or "{}")
        except ValueError:
            out = {}
        got = valid(out.get("structured_output"), dur)
        if got:
            return got, models.main_model(out, models.current())
    raise BeatError("the beat reader did not answer in the asked form (twice)")


def detail(starts: list, dur: float, words: list, shots: list) -> list:
    out = []
    for k, (kind, t0) in enumerate(starts):
        t1 = starts[k + 1][1] if k + 1 < len(starts) else dur
        if t1 - t0 <= 0:
            continue
        ws = [w for w in words if t0 <= w["start"] < t1]
        gaps = [b["start"] - a["end"] for a, b in zip(ws, ws[1:])]
        sh = [r["id"] for r in shots if t0 <= r["t0"] < t1]
        mins = (t1 - t0) / 60
        out.append({"kind": kind, "t0": round(t0, 2), "t1": round(t1, 2), "shots": sh,
                    "wpm": round(len(ws) / mins, 1) if mins else 0, "pauses": sum(g >= PAUSE for g in gaps),
                    "cuts_per_min": round(max(0, len(sh) - 1) / mins, 1) if mins else 0})
    return out


def beats_set(name: str, only=None, log=print) -> list:
    data = refset.load(name)
    f = refset.set_dir(name) / "profile" / "beats.json"
    old = {x["video"]: x for x in (json.loads(f.read_text(encoding="utf-8")) if f.exists() else [])}
    for v in data["videos"]:
        if only and v["id"] not in only:
            continue
        if not only and old.get(v["id"], {}).get("detail"):
            continue                                       # resume
        prof = refset.profile_dir(name, v["id"])
        wf, sf = prof / "words.json", shots_file(name, v["id"])
        if not wf.exists() or not sf.exists():
            log(f"! {v['id']}: no words.json or shots.json, skipped")
            continue
        words = refset.read_json(wf).get("words", [])
        shots = [r for r in refset.read_json(sf)["shots"]]
        dur = float(v.get("duration") or (shots[-1]["t1"] if shots else 0))
        starts, model = ask(words, dur, shots)
        det = detail(starts, dur, words, shots)
        old[v["id"]] = {"video": v["id"], "beats": [[b["kind"], b["t0"], b["t1"]] for b in det], "detail": det,
                        "model": model}
        f.write_text(json.dumps(list(old.values()), indent=1), encoding="utf-8")
        log(f"✓ {v['id']}: {len(det)} beats · {model}")
    return list(old.values())


def beats_summary(items: list) -> dict:
    """Per kind over the videos: share of length, shots per beat, wpm, cuts per minute (p25/p50/p75), count."""
    by = {}
    for it in items:
        det = it.get("detail") or []
        total = sum(b["t1"] - b["t0"] for b in det) or 1
        for b in det:
            x = by.setdefault(b["kind"], {"share": [], "shots": [], "wpm": [], "cuts_per_min": [], "videos": set()})
            x["share"].append((b["t1"] - b["t0"]) / total)
            x["shots"].append(len(b["shots"]))
            x["wpm"].append(b["wpm"])
            x["cuts_per_min"].append(b["cuts_per_min"])
            x["videos"].add(it["video"])
    out = {}
    for k in KINDS:
        if k not in by:
            continue
        x = by[k]
        out[k] = {"beats": len(x["share"]), "videos": len(x["videos"]),
                  **{m: [round(float(q), 3) for q in np.percentile(x[m], (25, 50, 75))]
                     for m in ("share", "shots", "wpm", "cuts_per_min")}}
    return out
