"""Tier 0: check the voice right after it is made (specs/020 US3; FR-001 – FR-004; contracts/cli.md `qc voice`).

Reads lines.json, voices/words.json (written by the library's asr_check with the studio's model, `voice asr`) and
voices/dur.json. A pause of ≥ 0.8 s inside a line counts only when ffmpeg silencedetect on the line's file agrees (a
recogniser gap over a word it missed is not a pause). Text agreement: word similarity ≥ 0.92, numbers said in words
and written in digits count as the same. Does not run speech recognition itself."""
import json
import re
import unicodedata
import shutil
import subprocess
import time
from pathlib import Path

from filmcheck import rhythm, tiers

PAUSE, TAIL_DIFF, SIMILAR = 0.8, 0.5, 0.92
UNIT_SPOKEN = 0.9        # the recogniser folds a spoken "dollars" into "$104 billion": that word has no stamp of its own
SCALE = re.compile(r"^(?:thousand|million|billion|trillion)\W*$|^\.\d", re.I)


def currency_ends(ws: list, text: str) -> set:
    """Indexes of the last stamped word of each "$N [scale]" group when the script says "dollars": the spoken
    word "dollars" follows that word without a stamp, so the time after it is speech, not a pause or a tail."""
    if not re.search(r"\bdollars?\b", text, re.I):
        return set()
    out = set()
    for i, (w, _, _) in enumerate(ws):
        if re.match(r"^\W*\$\d", w):
            j = i
            while j + 1 < len(ws) and SCALE.match(ws[j + 1][0]):
                j += 1
            out.add(j)
    return out


SIL_DB, SIL_MIN = -40, 0.3        # a real silence inside the recogniser's gap confirms the pause (pet-swap l38: 0.43 s audible in a 0.80 s gap)


class VoiceError(Exception):
    """The voice cannot be checked (exit code 2)."""


NUM_WORDS = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                "seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million "
                "billion and point".split())


def _tokens(text: str, digits_as_number: bool) -> list:
    """Normalised words; a run of number words, or a written number, becomes one "#" (twenty-three thousand ↔ 23,000)."""
    out = []
    text = re.sub(r"(\d)\s*%", r"\1 percent", text)                 # the recogniser writes "eleven percent" as "11%"
    text = re.sub(r"\bo\s+['’]\s*clock\b", "o'clock", text, flags=re.I)   # it also writes "3 o 'clock"
    text = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))   # café = cafe
    for raw in re.split(r"[\s\-–—]+", text.lower()):
        w = rhythm.norm(raw)
        if not w:
            continue
        is_num = (digits_as_number and re.fullmatch(r"\d+(st|nd|rd|th|s)?", w)) or (w in NUM_WORDS and w != "and")
        if w == "and" and out and out[-1] == "#":
            continue
        if is_num:
            if not (out and out[-1] == "#"):
                out.append("#")
            continue
        out.append(w)
    return out


def similar(want: str, got: str) -> float:
    """Word similarity of the script line and what the recogniser heard (asr_check's 0.92 rule, word by word)."""
    import difflib
    return difflib.SequenceMatcher(None, _tokens(want, True), _tokens(got, True), autojunk=False).ratio()


def misheard(want: str, got: str) -> list:
    """[(script word, heard word)] where the recogniser heard one word as another (specs/023 FR-017). Numbers and
    accents are folded first (_tokens), so "16,000" = "sixteen thousand" and café = cafe are not flagged."""
    import difflib
    a, b = _tokens(want, True), _tokens(got, True)
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "replace" and i2 - i1 == j2 - j1:
            out += [(x, y) for x, y in zip(a[i1:i2], b[j1:j2]) if x != "#" and y != "#"]
    return out


def silences(wav: Path) -> list:
    """[(start, end)] of silences ≥ 0.3 s in a voice file (ffmpeg silencedetect at −40 dB)."""
    p = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(wav), "-af",
                        f"silencedetect=n={SIL_DB}dB:d={SIL_MIN}", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start:\s*([-\d.]+)", p.stderr)]
    en = [float(x) for x in re.findall(r"silence_end:\s*([-\d.]+)", p.stderr)]
    return [(max(0.0, s), e) for s, e in zip(st, en)]


def _issue(rule, ref, at, measure, limit, text="", fix="", severity="block"):
    return {"tier": "voice", "ref": ref, "at": round(at, 2) if at is not None else None, "rule": rule, "severity": severity,
            "measure": measure, "limit": limit, "text": text, "fix": fix, "excepted": None}


def run_remotion(d: Path) -> dict:
    """specs/044 FR-017: a Remotion film has one public/voice.wav and episode/words.json ({w, s, e, p, b}, b = the
    script beat of episode/episode.json). Each beat must have words that say its text, without a long pause inside."""
    t0 = time.time()
    try:
        words = json.loads((d / "episode" / "words.json").read_text(encoding="utf-8"))
        script = json.loads((d / "episode" / "episode.json").read_text(encoding="utf-8")).get("script") or []
    except (OSError, ValueError) as e:
        raise VoiceError(f"episode/words.json or episode/episode.json cannot be read: {e} "
                         "(run: sh bin/studio remotion wi <film> voice)") from None
    issues, skipped, m = [], [], {"lines": 0, "pauses": []}
    if not (d / "public" / "voice.wav").is_file():
        issues.append(_issue("asr_mismatch", "voice", 0.0, "no public/voice.wav", "the voice",
                             fix="sh bin/studio remotion wi <film> voice"))
    if isinstance(words, list) and words and not any(isinstance(w, dict) and "b" in w for w in words):
        from filmcheck import rmfilm               # a long episode joins its chapters' words without beats (specs/049):
        words = rmfilm._beats_by_count(words, script)   # the same split narration.json uses
    by = {}
    for w in words if isinstance(words, list) else []:
        if isinstance(w, dict) and "b" in w:
            by.setdefault(int(w["b"]), []).append(w)
    for b, row in enumerate(script):
        text = (row.get("text") if isinstance(row, dict) else str(row)) or ""
        lid = f"b{b:03d}"
        m["lines"] += 1
        ws = by.get(b) or []
        if not ws:
            issues.append(_issue("asr_mismatch", lid, 0.0, "no words", "the line's text",
                                 fix="sh bin/studio remotion wi <film> voice"))
            continue
        said = re.sub(r"\s+([,.!?;:%])", r"\1", " ".join(f"{x['w']}{x.get('p') or ''}" for x in ws))
        sim = round(similar(text, said), 3)
        m["similarity_min"] = min(m.get("similarity_min", 1.0), sim)
        if sim < SIMILAR:
            issues.append(_issue("asr_mismatch", lid, float(ws[0]["s"]), sim, SIMILAR, text=said[:40],
                                 fix="sh bin/studio remotion wi <film> voice"))
        for a, c in zip(ws, ws[1:]):
            gap = float(c["s"]) - float(a["e"])
            if gap >= PAUSE - 1e-9:
                m["pauses"].append({"line": lid, "at": round(float(a["e"]), 2), "length": round(gap, 2)})
                issues.append(_issue("pause_in_line", lid, float(a["e"]), round(gap, 2), PAUSE,
                                     fix="split the line in episode.json or make its voice again (long pauses belong between beats)"))
    tiers.apply_exceptions(issues, tiers.load_exceptions(d))
    res = tiers.result("voice", issues, m, skipped, time.time() - t0, tiers.fingerprint(d, "voice"))
    tiers.save_tier(d, "voice", res)
    return res


def run(film_dir: Path, lib=None, lang="en") -> dict:
    t0 = time.time()
    d = Path(film_dir)
    from filmcheck import rmfilm
    if rmfilm.is_remotion(d):
        return run_remotion(d)
    try:
        rows = json.loads((d / "lines.json").read_text(encoding="utf-8"))
        words = json.loads((d / "voices" / "words.json").read_text(encoding="utf-8"))
        durs = json.loads((d / "voices" / "dur.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise VoiceError(f"lines.json, voices/words.json or voices/dur.json cannot be read: {e} "
                         "(run: sh bin/studio voice asr <film>)") from None
    have_ffmpeg = bool(shutil.which("ffmpeg"))
    issues, skipped, m = [], [], {"lines": 0, "pauses": []}
    for r in rows:
        if not isinstance(r, dict) or not r.get("id"):
            continue
        lid, text = r["id"], r.get("text", "")
        recorded = bool(r.get("recorded"))
        redo = "check the recording" if recorded else f"regenerate {lid}"
        m["lines"] += 1
        if lid not in words or not words[lid]:
            issues.append(_issue("asr_mismatch", lid, 0.0, "no words", "the line's text", fix=redo))
            continue
        length = float(durs.get(lid, 0)) or None
        ws = rhythm.clamp_words(words[lid], length)                                  # FR-004
        said = re.sub(r"\s+([,.!?;:%])", r"\1", " ".join(w for w, _, _ in ws))   # "23 ,000" → "23,000"
        sim = round(similar(r.get("asr") or text, said), 3)   # the line's own "asr" text, as asr_check.py reads it
        m["similarity_min"] = min(m.get("similarity_min", 1.0), sim)
        if sim < SIMILAR:
            issues.append(_issue("asr_mismatch", lid, 0.0, sim, SIMILAR, text=said[:40], fix=redo))
        for want_w, heard_w in misheard(r.get("asr") or text, said):             # FR-017: a word read wrongly
            issues.append(_issue("mispronounced", lid, 0.0, heard_w, want_w, text=f"\"{want_w}\" heard as \"{heard_w}\"",
                                 fix=f"add \"say\" to line {lid} with a spelling the voice reads right, then: sh bin/studio voice make <film>",
                                 severity="warn"))
        cur = currency_ends(ws, text)                    # the script says "dollars"; the recogniser wrote "$"
        if length is not None:
            diff = abs(float(words[lid][-1][2]) - length)
            if len(ws) - 1 in cur:                     # the line ends on "... billion dollars"
                diff = max(0.0, diff - UNIT_SPOKEN)
            if diff > TAIL_DIFF:
                issues.append(_issue("tail_mismatch", lid, length, round(diff, 2), TAIL_DIFF,
                                     fix=f"{redo} (the file and its last word disagree)"))
        gaps = [(a[2] + (UNIT_SPOKEN if k in cur else 0.0), b[1]) for k, (a, b) in enumerate(zip(ws, ws[1:]))
                if b[1] - a[2] - (UNIT_SPOKEN if k in cur else 0.0) >= PAUSE - 1e-9]
        if gaps:
            wav = d / "voices" / f"{lid}.wav"
            sil = silences(wav) if have_ffmpeg and wav.is_file() else None
            if sil is None:
                skipped.append(f"{lid}: no audio check of its pauses (no ffmpeg or no {wav.name})")
            for a, b in gaps:
                if sil is not None and not any(min(b, e) - max(a, s) >= SIL_MIN - 0.02 for s, e in sil):
                    continue
                m["pauses"].append({"line": lid, "at": round(a, 2), "length": round(b - a, 2)})
                issues.append(_issue("pause_in_line", lid, a, round(b - a, 2), PAUSE,
                                     fix=redo + " (long pauses belong between paragraphs)"))
    from filmcheck import steps                          # specs/026 FR-007: the voice says the passed script
    why = steps.voice_problem(d) if (d / "SCRIPT.md").is_file() else None
    if why and "do not say" in why:
        issues.append(_issue("script_mismatch", "lines", 0.0, why, "the words of SCRIPT.md",
                             fix="rebuild lines.json from SCRIPT.md, then: sh bin/studio voice make <film> --changed"))
    tiers.apply_exceptions(issues, tiers.load_exceptions(d))
    res = tiers.result("voice", issues, m, skipped, time.time() - t0, tiers.fingerprint(d, "voice"))
    tiers.save_tier(d, "voice", res)
    return res
