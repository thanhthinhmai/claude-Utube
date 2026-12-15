"""specs/067 US4: the narration's words with their frame inside each shot, and the check that a shot's key actions land
on their words (research R6). Standard library only: tools/filmcheck/plancheck.py loads this file by path.

episode/shot-words.json   {"S4": [{"w": "hand", "n": 1, "f": 8}, …]}   f = frame of the word's start in the shot (0-based),
                          n = occurrence of that word in the shot (1 = first)
episode.json → keys       {"S4": [{"word": "hand", "n": 1, "frame": 9, "what": "stack up"}]}
Rule rm_key_word: the key pose comes 0–4 frames after its word starts (else "move the key pose to frame word + 2");
rule rm_key_word_missing: the declared word is not said in that shot. A film without keys gets no issue."""
import json
import re
from pathlib import Path

LO, HI, AIM = 0, 4, 2
_PUNCT = re.compile(r"[^\w']+", re.U)


def norm(w: str) -> str:
    return _PUNCT.sub("", str(w or "").lower().replace("’", "'")).strip("'")


def _json(p: Path, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def shot_words(tl: dict, words: list) -> dict:
    """{shot: [{w, n, f}]} from a timeline (segments [a, b) in frames) and voice words ({w, s} seconds in the film)."""
    fps = float(tl.get("fps") or 30)
    segs = [(s["shot"], int(s["a"]), int(s["b"])) for s in tl.get("segments") or []]
    out = {sid: [] for sid, _, _ in segs}
    seen = {sid: {} for sid, _, _ in segs}
    for x in words or []:
        w = x.get("w", x.get("word"))
        s = x.get("s", x.get("start"))
        if w is None or s is None:
            continue
        fr = int(round(float(s) * fps))
        for sid, a, b in segs:
            if a <= fr < b:
                k = norm(w)
                seen[sid][k] = seen[sid].get(k, 0) + 1
                out[sid].append({"w": str(w).strip(), "n": seen[sid][k], "f": fr - a})
                break
    return out


def load(d: Path) -> tuple:
    """(timeline, words) of a film, or (None, None) when either is missing."""
    ep = Path(d) / "episode"
    tl, words = _json(ep / "timeline.json"), _json(ep / "words.json")
    if not isinstance(tl, dict) or not tl.get("segments") or not isinstance(words, list) or not words:
        return None, None
    return tl, words


def markdown(tl: dict, sw: dict) -> str:
    lens = {s["shot"]: s["b"] - s["a"] for s in tl.get("segments") or []}
    lines = {s["shot"]: s.get("line") or "" for s in tl.get("segments") or []}
    out = ["# Word frames inside each shot (frames from the shot's first frame, "
           f"{int(tl.get('fps') or 30)} fps)", "",
           "A key action shows its word: put its key pose 0–4 frames after the word's frame, and declare it in "
           "episode.json → keys (specs/067).", ""]
    for sid, ws in sw.items():
        out.append(f"## {sid}  (len {lens.get(sid, '?')} f)")
        if lines.get(sid):
            out.append(f"\"{lines[sid]}\"")
        out.append("")
        out.append(" · ".join(f"{x['w']}@{x['f']}" + (f"#{x['n']}" if x["n"] > 1 else "") for x in ws) or "(no words)")
        out.append("")
    return "\n".join(out)


def write(d: Path) -> Path:
    """episode/shot-words.json and shot-words.md; None when the film has no timeline or words yet."""
    tl, words = load(d)
    if tl is None:
        return None
    sw = shot_words(tl, words)
    ep = Path(d) / "episode"
    p = ep / "shot-words.json"
    p.write_text(json.dumps(sw, ensure_ascii=False, indent=1), encoding="utf-8")
    (ep / "shot-words.md").write_text(markdown(tl, sw), encoding="utf-8")
    return p


def declared(d: Path) -> dict:
    ep = _json(Path(d) / "episode" / "episode.json", {}) or {}
    k = ep.get("keys")
    return k if isinstance(k, dict) else {}


def check(keys: dict, sw: dict) -> list:
    """Issues [{rule, shot, word, n, frame, word_frame, to, text, fix}] of the declared key actions. Pure."""
    out = []
    for sid, acts in (keys or {}).items():
        for k in acts if isinstance(acts, list) else []:
            if not isinstance(k, dict) or not k.get("word"):
                continue
            word, n, frame = str(k["word"]), int(k.get("n") or 1), k.get("frame")
            what = f" ({k['what']})" if k.get("what") else ""
            hit = [x for x in sw.get(sid) or [] if norm(x["w"]) == norm(word)]
            if len(hit) < n or frame is None:
                said = " ".join(x["w"] for x in sw.get(sid) or [])
                why = (f"no frame given" if frame is None and len(hit) >= n else
                       f"\"{word}\"{' #' + str(n) if n > 1 else ''} is not said in {sid}")
                out.append({"rule": "rm_key_word_missing", "shot": sid, "word": word, "n": n, "frame": frame,
                            "word_frame": None, "to": None,
                            "text": f"{sid} key action{what} on \"{word}\": {why} (said: {said or 'nothing'})",
                            "fix": "declare the word the action shows (and its occurrence n), as in episode/shot-words.md"})
                continue
            wf = hit[n - 1]["f"]
            dv = int(frame) - wf
            if not (LO <= dv <= HI):
                to = wf + AIM
                out.append({"rule": "rm_key_word", "shot": sid, "word": word, "n": n, "frame": int(frame), "word_frame": wf,
                            "to": to, "text": f"{sid} key action{what} at frame {frame}, \"{word}\" starts at frame {wf} "
                                              f"({dv:+d}; must be 0–4 after the word)",
                            "fix": f"move the key pose to frame {to}"})
    return out


def check_film(d: Path) -> list:
    """The rule's issues for a film: nothing when it declares no keys (FR-018, FR-024)."""
    keys = declared(d)
    if not keys:
        return []
    tl, words = load(d)
    sw = shot_words(tl, words) if tl else {}
    return check(keys, sw)
