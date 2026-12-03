"""A long What If episode: one film, many chapters (specs/049).

A What If film whose episode.json has `chapters` is long. Around the wi/ steps, which run unchanged, this module:
- voice: reads each chapter as a sub-episode on the stage (.rm/src/episodes/<slug>--c03 → films/<f>/chapters/C03/…)
  with wi/voice.py, each chapter cached on its own; fixes eleven_v3's early sentence onsets by the sound's energy
  (research R3); joins the chapters into public/voice.wav, episode/words.json and episode/chapters.json (R4);
- chapters: which shots belong to which chapter (a shot is in the chapter holding the start of its first segment, R8);
- music: mood clips from ElevenLabs Music laid along the chapters as one bed in the sound library, so wi/sfx.py
  uses it as an ordinary music clip (R6);
- holds: shots that stand still for 3 s on the rendered picture (R7);
- report: the delivery report of a long episode (R9).
"""
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
import wave
from pathlib import Path

import numpy as np

import film as F

SR = 44100
CID = re.compile(r"C\d\d")
SPLIT_AT = 4500                     # eleven_v3 takes 5,000 characters a request (R2)
CHAPTER_GAP = 0.45                  # seconds between two chapters in the joined voice (R4)
FADE = 0.004
XFADE = 1.5                         # music crossfade at a mood change and at a loop (R6)
DEFAULT_V = {"id": "TX3LPaxmHKxFdv7VOQHJ", "model": "eleven_multilingual_v2",
             "settings": {"stability": 0.4, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}}
SENT_START = re.compile(r"[.!?…:;]")


def say(msg: str) -> None:
    print(msg, flush=True)


# ------------------------------------------------------------------ the episode and its chapters
def episode(doc: dict) -> dict:
    p = Path(doc["dir"]) / "episode" / "episode.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise F.RmError("bad", f"episode.json cannot be read: {e}")


def is_long(doc_or_ep: dict) -> bool:
    ep = doc_or_ep if "script" in doc_or_ep or "chapters" in doc_or_ep else episode(doc_or_ep)
    return bool(ep.get("chapters"))


def mood_of(ch: dict) -> str:
    if ch.get("mood"):
        return str(ch["mood"])
    b = int(ch.get("beat") or 1)
    return "fun" if b <= 3 else "dark" if b <= 6 else "climax"


def validate(ep: dict) -> list:
    """Errors of the chapters against data-model.md; [] when all is well."""
    errs, chs = [], ep.get("chapters") or []
    ids, last_beat = [], 0
    for i, c in enumerate(chs):
        cid = c.get("id")
        if not (isinstance(cid, str) and CID.fullmatch(cid)):
            errs.append(f"chapters[{i}].id {cid!r}: C and two digits (C01)")
        elif cid in ids:
            errs.append(f"chapter {cid} twice")
        ids.append(cid)
        b = c.get("beat")
        if not (isinstance(b, int) and 1 <= b <= 7):
            errs.append(f"chapter {cid}: beat {b!r} must be 1 to 7")
        elif b < last_beat:
            errs.append(f"chapter {cid}: beat {b} comes after beat {last_beat} (beats never go back)")
        else:
            last_beat = b
    seen, prev = set(), None
    for i, blk in enumerate(ep.get("script") or []):
        c = blk.get("chapter")
        if c not in ids:
            errs.append(f"script[{i}].chapter {c!r} is not a chapter")
            continue
        if c != prev:
            if c in seen:
                errs.append(f"script[{i}]: the blocks of {c} are not together")
            seen.add(c)
        prev = c
    for c in ids:
        if c and c not in seen:
            errs.append(f"chapter {c} has no script block")
    return errs


def check(ep: dict) -> None:
    errs = validate(ep)
    if errs:
        raise F.RmError("bad", "episode.json chapters: " + "; ".join(errs))


def chapters_file(doc: dict) -> Path:
    return Path(doc["dir"]) / "episode" / "chapters.json"


def chapter_ranges(doc: dict) -> dict:
    """{cid: {"s", "e", "shots": [...], "beat", "title", "mood"}} from episode/chapters.json and the timeline."""
    p = chapters_file(doc)
    if not p.is_file():
        raise F.RmError("bad", f"no {p.name} yet: run sh bin/studio remotion wi {Path(doc['dir']).name} voice")
    rows = json.loads(p.read_text(encoding="utf-8"))
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    out = {r["id"]: {**r, "shots": []} for r in rows}
    first = {}
    for g in tl.get("segments") or []:
        first.setdefault(g["shot"], g["a"] / fps)
    for s in [x["id"] for x in tl.get("shots") or []]:
        if s not in first:
            continue
        out[chapter_at(rows, first[s])]["shots"].append(s)
    return out


def chapter_at(rows: list, t: float) -> str:
    """The chapter holding second t: the last one starting at or before it (a gap belongs to the chapter before)."""
    cid = rows[0]["id"]
    for r in rows:
        if r["s"] <= t + 1e-6:
            cid = r["id"]
    return cid


def shot_chapters(doc: dict) -> dict:
    """{shot: cid} for a long episode with chapters.json; {} otherwise."""
    try:
        if not is_long(doc) or not chapters_file(doc).is_file():
            return {}
        return {s: c for c, r in chapter_ranges(doc).items() for s in r["shots"]}
    except F.RmError:
        return {}


def chapter_shots(doc: dict, cids) -> list:
    rng = chapter_ranges(doc)
    bad = [c for c in cids if c not in rng]
    if bad:
        raise F.RmError("bad", f"no chapter {', '.join(bad)}; chapters: {', '.join(rng)}")
    return [s for c in cids for s in rng[c]["shots"]]


# ------------------------------------------------------------------ voice by chapter (US2)
def voice_settings(ep: dict) -> dict:
    v = json.loads(json.dumps(DEFAULT_V))
    v.update(ep.get("voice") or {})
    return v


def text_of(blocks: list) -> str:
    return " ".join(b["text"].strip() for b in blocks)


def voice_sig(text: str, v: dict) -> str:
    """The cache sign wi/voice.py keeps in out/voice_meta.json."""
    return hashlib.sha1(json.dumps([text, v], sort_keys=True).encode()).hexdigest()[:12]


def split_long(blocks: list, limit: int = SPLIT_AT) -> list:
    """A chapter's blocks as parts of ≤ limit characters, cut between sentences (R2). One part when it fits."""
    if len(text_of(blocks)) <= limit:
        return [blocks]
    sents = [s for s in re.split(r"(?<=[.!?…])\s+", text_of(blocks)) if s]
    parts, cur = [], ""
    for s in sents:
        if cur and len(cur) + 1 + len(s) > limit:
            parts.append(cur)
            cur = s
        else:
            cur = f"{cur} {s}".strip()
    if cur:
        parts.append(cur)
    return [[{"text": p}] for p in parts]


def units(doc: dict, ep=None) -> list:
    """The pieces the voice is read in: one per chapter, or a, b, … for a chapter over the limit."""
    ep = ep or episode(doc)
    check(ep)
    v, film = voice_settings(ep), Path(doc["dir"])
    out = []
    for ch in ep["chapters"]:
        blocks = [b for b in ep["script"] if b.get("chapter") == ch["id"]]
        parts = split_long(blocks)
        for i, part in enumerate(parts):
            uid = ch["id"] + ("" if len(parts) == 1 else "abcdefghij"[i])
            text = text_of(part)
            d = film / "chapters" / uid
            out.append({"uid": uid, "cid": ch["id"], "dir": d, "slug": f"{doc['slug']}--{uid.lower()}",
                        "script": part, "chars": len(text), "sig": voice_sig(text, v), "last": i == len(parts) - 1})
    return out


def cached(u: dict) -> bool:
    d = u["dir"]
    try:
        meta = json.loads((d / "out" / "voice_meta.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return meta.get("sig") == u["sig"] and (d / "public" / "voice_raw.mp3").is_file() and (d / "out" / "words_raw.json").is_file()


def voice_plan(doc: dict) -> list:
    """Write each piece's sub-episode (chapters/<uid>/episode/episode.json) and return the pieces, each with
    `cached` (no characters to read) and `chars`."""
    ep = episode(doc)
    us = units(doc, ep)
    gaps = {k: v for k, v in (ep.get("gaps") or {}).items() if k != "chapter"}
    for u in us:
        for sub in ("episode", "public", "out"):
            (u["dir"] / sub).mkdir(parents=True, exist_ok=True)
        sub = {"id": u["uid"], "slug": u["slug"], "script": [{"text": b["text"]} for b in u["script"]],
               "voice": ep.get("voice") or {}, "gaps": gaps}
        p = u["dir"] / "episode" / "episode.json"
        text = json.dumps(sub, indent=1, ensure_ascii=False) + "\n"
        if not p.is_file() or p.read_text(encoding="utf-8") != text:
            p.write_text(text, encoding="utf-8")
        u["cached"] = cached(u)
    return us


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1, f"{path}: 16-bit mono expected"
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32767


def write_wav(path: Path, x: np.ndarray, sr: int = SR) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def onset_in(x: np.ndarray, s: float, e: float, floor_db: float = -35.0, peak=None) -> float:
    """The first 10 ms frame in [s, e) whose level is above floor_db against the peak; s when none is."""
    peak = peak if peak is not None else max(1e-9, float(np.abs(x).max()))
    hop = int(0.010 * SR)
    a, b = int(s * SR), min(len(x), int(e * SR))
    for i in range(a, max(a, b - hop + 1), hop):
        rms = float(np.sqrt(np.mean(x[i:i + hop] ** 2)))
        if 20 * np.log10(max(rms, 1e-12) / peak) > floor_db:
            return round(i / SR, 3)
    return s


def fix_onsets(d: Path, audio=None) -> int:
    """eleven_v3 counts the silence before a sentence's first word into that word (R3): move the start of every
    sentence's first word to where its sound begins, in out/words_raw.json. The original is kept in
    words_raw.orig.json; out/onset.json holds the voice sign, so a reading is fixed once. Returns words moved
    (0 when already fixed)."""
    d = Path(d)
    meta = json.loads((d / "out" / "voice_meta.json").read_text(encoding="utf-8"))
    mark = d / "out" / "onset.json"
    try:
        if json.loads(mark.read_text(encoding="utf-8")).get("sig") == meta.get("sig"):
            return 0
    except (OSError, ValueError):
        pass
    raw = d / "out" / "words_raw.json"
    words = json.loads(raw.read_text(encoding="utf-8"))
    (d / "out" / "words_raw.orig.json").write_text(json.dumps(words, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    x = audio if audio is not None else decode(d / "public" / "voice_raw.mp3")
    peak = max(1e-9, float(np.abs(x).max()))
    moved = 0
    for i, w in enumerate(words):
        if i and not SENT_START.search(words[i - 1].get("p") or ""):
            continue
        t = onset_in(x, w["s"], w["e"], peak=peak)
        if t > w["s"] + 1e-3:
            w["s"] = t
            moved += 1
    raw.write_text(json.dumps(words, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    mark.write_text(json.dumps({"sig": meta.get("sig"), "moved": moved}) + "\n")
    return moved


def join(doc: dict, us=None) -> list:
    """The chapters' tightened voices into one: public/voice.wav, episode/words.json, episode/chapters.json (R4).
    Returns the chapters.json rows."""
    ep = episode(doc)
    us = us or units(doc, ep)
    gap = float((ep.get("gaps") or {}).get("chapter", CHAPTER_GAP))
    sent = float((ep.get("gaps") or {}).get("sentence", 0.3))
    fade = int(FADE * SR)
    parts, words, spans, t = [], [], {}, 0.0
    for i, u in enumerate(us):
        x = read_wav(u["dir"] / "public" / "voice.wav").copy()
        if len(x) > 2 * fade:
            x[:fade] *= np.linspace(0, 1, fade)
            x[-fade:] *= np.linspace(1, 0, fade)
        if i:
            pause = gap if us[i - 1]["cid"] != u["cid"] else sent
            parts.append(np.zeros(int(round(pause * SR))))
            t += round(pause * SR) / SR
        for w in json.loads((u["dir"] / "episode" / "words.json").read_text(encoding="utf-8")):
            words.append({**w, "s": round(w["s"] + t, 3), "e": round(w["e"] + t, 3)})
        s0 = t
        parts.append(x)
        t += len(x) / SR
        sp = spans.setdefault(u["cid"], [s0, t])
        sp[1] = t
    film = Path(doc["dir"])
    (film / "public").mkdir(exist_ok=True)
    write_wav(film / "public" / "voice.wav", np.concatenate(parts) if parts else np.zeros(1))
    (film / "episode" / "words.json").write_text(json.dumps(words, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = [{"id": c["id"], "beat": c["beat"], "title": c.get("title", ""), "mood": mood_of(c),
             "s": round(spans[c["id"]][0], 3), "e": round(spans[c["id"]][1], 3)} for c in ep["chapters"]]
    chapters_file(doc).write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return rows


def log_cost(doc: dict, step: str, chapter: str = "", chars: int = 0, seconds: float = 0) -> None:
    p = Path(doc["dir"]) / "out" / "costs-long.json"
    p.parent.mkdir(exist_ok=True)
    try:
        rows = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        rows = []
    rows.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "step": step, "chapter": chapter, "chars": chars,
                 "seconds": seconds})
    p.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def voice(doc: dict, yes: bool, only, run) -> int:
    """wi voice of a long episode (contracts/cli.md). run(sub_slug) runs wi/voice.py for one piece on the stage.
    0 joined · 1 needs --yes or pieces left · 3 the service failed (pieces read so far are kept)."""
    us = voice_plan(doc)
    only = set(only or [])
    bad = only - {u["cid"] for u in us}
    if bad:
        raise F.RmError("bad", f"no chapter {', '.join(sorted(bad))}")
    todo = [u for u in us if not u["cached"] and (not only or u["cid"] in only)]
    for u in us:
        say(f"{u['uid']} " + ("cached" if u["cached"] else f"{u['chars']} chars to read" if u in todo else
                              f"{u['chars']} chars, not read (--only)"))
    total = sum(u["chars"] for u in todo)
    say(f"total: {total} characters to ElevenLabs in {len(todo)} of {len(us)} chapters"
        + (f" (about {total} credits)" if total else ""))
    if todo and not yes:
        say("→ add --yes after the user agrees to spend these characters")
        return 1
    for u in todo:
        run(u["slug"])
        if not cached(u):
            left = [x["uid"] for x in todo if not cached(x)]
            say(f"✗ ElevenLabs failed on {u['uid']}; chapters still to read: {', '.join(left)} (the others are kept)")
            return 3
        log_cost(doc, "voice", u["uid"], u["chars"])
    missing = [u["uid"] for u in us if not cached(u)]
    if missing:
        say(f"✗ not read yet: {', '.join(missing)}; nothing joined")
        return 1
    for u in us:
        moved = fix_onsets(u["dir"])                    # before the check: voice.py may stop before voice.wav
        if moved or not (u["dir"] / "public" / "voice.wav").is_file():
            run(u["slug"])                              # cached: only tightens the pauses again, no characters
    rows = join(doc, us)
    for r in rows:
        say(f"{r['id']} beat {r['beat']} {r['e'] - r['s']:.1f} s ({r['s']:.1f}–{r['e']:.1f})")
    say(f"✓ voice {rows[-1]['e']:.1f} s in {len(rows)} chapters → public/voice.wav, episode/words.json, episode/chapters.json")
    return 0


# ------------------------------------------------------------------ mood music (US5)
def lib_dir() -> Path:
    import stage
    d = stage.data_dir() / "remotion" / "sfx"
    d.mkdir(parents=True, exist_ok=True)
    return d


def clip_path(name: str, prompt: str, secs) -> Path:
    """The path wi/wi.py clip_path gives, so wi/sfx.py finds the clip in the library."""
    return lib_dir() / f"{name}-{hashlib.sha1(f'{prompt}|{secs}'.encode()).hexdigest()[:8]}.mp3"


def mood_clips(ep: dict) -> dict:
    """{mood: (prompt, secs, path)} for sound.moods."""
    return {m: (p, s, clip_path(f"mood_{m}", p, s)) for m, (p, s) in ((ep.get("sound") or {}).get("moods") or {}).items()}


def pieces(rows: list, start: float, dur: float) -> list:
    """[(mood, a, b)] in film seconds from `start` to `dur`, consecutive chapters of one mood merged."""
    out = []
    for i, r in enumerate(rows):
        a = max(start, r["s"] if i else 0.0)
        b = rows[i + 1]["s"] if i + 1 < len(rows) else dur
        b = min(b, dur)
        if b <= a:
            continue
        if out and out[-1][0] == r["mood"]:
            out[-1] = (r["mood"], out[-1][1], b)
        else:
            out.append((r["mood"], a, b))
    return out


def _take(clip: np.ndarray, ptr: int, n: int, xf: int):
    """n samples of a clip from ptr, looping with a crossfade of xf samples. Returns (samples, new ptr, loops)."""
    out, loops = [], 0
    while n > 0:
        if len(clip) - ptr <= xf:
            ptr, loops = 0, loops + 1
        k = min(n, len(clip) - ptr)
        if k == len(clip) - ptr and n > k:            # loop: the clip's tail fades into its head
            chunk = clip[ptr:].copy()
            ramp = np.linspace(0, 1, xf)
            chunk[-xf:] = chunk[-xf:] * (1 - ramp) + clip[:xf] * ramp
            out.append(chunk)
            n -= len(chunk)
            ptr, loops = xf, loops + 1
        else:
            out.append(clip[ptr:ptr + k])
            n -= k
            ptr += k
    return (np.concatenate(out) if out else np.zeros(0)), ptr, loops


def bed(rows: list, clips: dict, start: float, dur: float, xfade: float = XFADE):
    """The music bed from film second `start` to `dur` (R6): each run of chapters takes its mood's clip from where
    that mood stopped last time; a crossfade at each mood change. Returns (samples, plan) where plan rows are
    {mood, a, b, from, loops}."""
    xf = int(xfade * SR)
    total = int(round((dur - start) * SR))
    y = np.zeros(total + xf)
    ptrs, plan = {}, []
    for i, (mood, a, b) in enumerate(pieces(rows, start, dur)):
        clip = clips[mood]
        ia, ib = int(round((a - start) * SR)), int(round((b - start) * SR))
        lead = xf if i else 0
        p0 = ptrs.get(mood, 0)
        seg, ptrs[mood], loops = _take(clip, p0, ib - ia + lead + xf, xf)
        seg = seg.copy()
        if lead:
            seg[:lead] *= np.linspace(0, 1, lead)
        seg[-xf:] *= np.linspace(1, 0, xf)
        o = ia - lead
        y[o:o + len(seg)] += seg[: len(y) - o]
        ptrs[mood] = max(0, ptrs[mood] - xf)            # the faded tail was barely heard: the next run starts there
        plan.append({"mood": mood, "a": round(a, 3), "b": round(b, 3), "from": round(p0 / SR, 3), "loops": loops})
    if total > xf:
        y[total - xf:total] *= np.linspace(1, 0, xf)
    return y[:total], plan


def bed_sig(plan: list, clips: dict, start: float, dur: float) -> str:
    return hashlib.sha1(json.dumps([plan, sorted((m, str(p)) for m, p in clips.items()), round(start, 3), round(dur, 3)],
                                   sort_keys=True).encode()).hexdigest()[:12]


def music_start(doc: dict, ep: dict) -> float:
    """Where wi/sfx.py lays the music: sound.music.from as a shot id, f:<frame> or s:<seconds>; 0 otherwise."""
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    cue = str(((ep.get("sound") or {}).get("music") or {}).get("from") or "").strip()
    if not cue:
        return 0.0
    if cue.startswith("f:"):
        return float(cue[2:]) / fps
    if cue.startswith("s:"):
        return float(cue[2:])
    m = re.fullmatch(r"(S\d+)(?:#(\d+))?([+-]\d+)?", cue)
    if m:
        segs = [g for g in tl.get("segments") or [] if g["shot"] == m.group(1)]
        nth = int(m.group(2) or 1)
        if len(segs) >= nth:
            return (segs[nth - 1]["a"] + int(m.group(3) or 0)) / fps
    raise F.RmError("bad", f"sound.music.from {cue!r}: use a shot id, f:<frame> or s:<seconds> in a long episode")


def api_key():
    """The ElevenLabs key by name only, from the environment or the nearest .env (never printed)."""
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    for d in [F.ROOT, *F.ROOT.parents]:
        p = d / ".env"
        if p.is_file():
            for line in p.read_bytes().decode("utf-8-sig", errors="ignore").splitlines():
                if line.strip().startswith("ELEVENLABS_API_KEY="):
                    return line.split("=", 1)[1].strip().strip('"').strip("'")
    return None


def _post(path: str, body: dict, timeout: int = 600) -> bytes:
    key = api_key()
    if not key:
        raise F.RmError("bad", "no ELEVENLABS_API_KEY in the environment or .env")
    req = urllib.request.Request("https://api.elevenlabs.io" + path, data=json.dumps(body).encode(),
                                 headers={"xi-api-key": key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def generate_mood(prompt: str, secs: float, fallback: bool = False) -> bytes:
    """One mood clip: ElevenLabs Music (/v1/music); with fallback, three 30 s sound-generation clips joined."""
    if not fallback:
        return _post("/v1/music?output_format=mp3_44100_128",
                     {"prompt": prompt, "music_length_ms": int(round(secs * 1000)), "model_id": "music_v1"})
    tmp = []
    for i in range(3):
        tmp.append(_post("/v1/sound-generation?output_format=mp3_44100_128",
                         {"text": f"{prompt}, part {i + 1} of 3, seamless music loop", "duration_seconds": 30,
                          "prompt_influence": 0.4}))
    return b"".join(tmp)


def music(doc: dict, dry: bool = False, paid: bool = False, fallback: bool = False, gen=None) -> int:
    """wi music (contracts/cli.md): list the moods, generate the missing ones (paid), build the bed into the library
    and point sound.music.clip at it. 0 bed ready · 1 clips missing and no paid run · 2 bad input · 3 refused."""
    ep = episode(doc)
    check(ep)
    clips = mood_clips(ep)
    if not clips:
        raise F.RmError("bad", "episode.json sound.moods is empty: {\"fun\": [\"prompt\", 90], …} (data-model.md)")
    rows = json.loads(chapters_file(doc).read_text(encoding="utf-8")) if chapters_file(doc).is_file() else []
    if not rows:
        raise F.RmError("bad", "no episode/chapters.json yet: run wi voice first")
    need = sorted({r["mood"] for r in rows})
    lack = [m for m in need if m not in clips]
    if lack:
        raise F.RmError("bad", f"chapters use moods with no sound.moods entry: {', '.join(lack)}")
    missing = [m for m in need if not clips[m][2].is_file()]
    for m in need:
        p, s, path = clips[m]
        say(f"{m}: {s} s " + ("in the library" if path.is_file() else "to generate"))
    secs = sum(clips[m][1] for m in missing)
    say(f"{len(missing)} mood clips to generate, {secs} s of music" + (" (ElevenLabs Music)" if missing else ""))
    if dry:
        return 0
    if missing and not paid:
        say("→ set STUDIO_RM_PAID=1 after the user agrees to these credits")
        return 1
    gen = gen or generate_mood
    for m in missing:
        p, s, path = clips[m]
        try:
            data = gen(p, s, fallback)
        except urllib.error.HTTPError as e:
            say(f"✗ ElevenLabs refused the music for {m} (HTTP {e.code}); "
                + ("" if fallback else "the Music API may need a paid plan: rerun with --fallback (sound generation, 3 × 30 s)"))
            return 3
        except urllib.error.URLError as e:
            say(f"✗ ElevenLabs could not be reached: {e.reason}")
            return 3
        tmp = path.with_suffix(".part.mp3")
        tmp.write_bytes(data)
        tmp.replace(path)
        log_cost(doc, "music", m, 0, s)
        say(f"  generated {m} ({s} s)")
    return build_bed(doc, ep, rows, clips)


def build_bed(doc: dict, ep: dict, rows: list, clips: dict) -> int:
    tl = doc["timeline"]
    dur = tl["total"] / (tl.get("fps") or 30) + 0.4
    start = music_start(doc, ep)
    audio = {m: decode(clips[m][2]) for m in {r["mood"] for r in rows}}
    audio = {m: x / max(1e-9, float(np.abs(x).max())) for m, x in audio.items()}
    y, plan = bed(rows, audio, start, dur)
    sig = bed_sig(plan, {m: clips[m][2].name for m in audio}, start, dur)
    name, prompt, secs = f"bed_{doc['slug']}", f"bed {sig}", round(dur - start, 2)
    out = clip_path(name, prompt, secs)
    if not out.is_file():
        wav = out.with_suffix(".wav")
        write_wav(wav, y * 0.98)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-b:a", "192k", str(out)], check=True)
        wav.unlink()
    p = Path(doc["dir"]) / "episode" / "episode.json"
    ep = json.loads(p.read_text(encoding="utf-8"))
    snd = ep.setdefault("sound", {})
    clips_ = snd.setdefault("clips", {})
    for k in [k for k in clips_ if k.startswith("bed_") and k != name]:
        clips_.pop(k)
    clips_[name] = [prompt, secs]
    snd.setdefault("music", {})["clip"] = name
    p.write_text(json.dumps(ep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (Path(doc["dir"]) / "out").mkdir(exist_ok=True)
    (Path(doc["dir"]) / "out" / "bed.json").write_text(json.dumps({"sig": sig, "clip": name, "plan": plan}, indent=1) + "\n")
    for r in plan:
        say(f"  {r['a']:7.1f}–{r['b']:7.1f} s {r['mood']} (from {r['from']:.1f} s of the clip"
            + (f", loops {r['loops']}" if r["loops"] else "") + ")")
    say(f"✓ music bed {secs} s → library clip {name}; sound.music.clip set")
    return 0


# ------------------------------------------------------------------ holds (US6)
def still_windows(diffs, fps: float = 4, win: float = 3.0, thr: float = 0.6) -> list:
    """[(start s, length s)] of runs where the picture hardly changes (every frame-to-frame diff < thr) for ≥ win s.
    diffs[i] is the change from frame i to frame i+1."""
    out, run0 = [], None
    for i, d in enumerate(list(diffs) + [thr + 1]):
        if d < thr:
            if run0 is None:
                run0 = i
        elif run0 is not None:
            length = (i - run0) / fps
            if length >= win - 1e-9:
                out.append((round(run0 / fps, 2), round(length, 2)))
            run0 = None
    return out


def frame_diffs(video: Path, fps: int = 4, w: int = 160, h: int = 90) -> list:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"fps={fps},scale={w}:{h},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)
    return [float(np.mean(np.abs(fr[i + 1] - fr[i]))) for i in range(len(fr) - 1)]


def holds(doc: dict, video=None) -> list:
    """[(shot, start s, length s)] of 3 s stills on the rendered picture, one row per still run."""
    video = Path(video or F.raw(doc))
    if not video.is_file():
        raise F.RmError("bad", f"no picture yet: {video}")
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    segs = [(g["a"] / fps, g["b"] / fps, g["shot"]) for g in tl.get("segments") or []]
    out = []
    for t, length in still_windows(frame_diffs(video)):
        shot = next((s for a, b, s in segs if a - 1e-6 <= t + 0.25 < b), segs[-1][2] if segs else "?")
        out.append((shot, t, length))
    return out


# ------------------------------------------------------------------ board by chapter (US4)
def _font(size: int):
    from PIL import ImageFont
    for c in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "C:/Windows/Fonts/arialbd.ttf"):
        if Path(c).is_file():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def board(doc: dict, cid: str) -> Path:
    """out/board-<cid>.jpg: the board stills of one chapter's shots, four to a row, with shot, time and words."""
    from PIL import Image, ImageDraw
    rng = chapter_ranges(doc)
    if cid not in rng:
        raise F.RmError("bad", f"no chapter {cid}; chapters: {', '.join(rng)}")
    r = rng[cid]
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    first = {}
    for g in tl.get("segments") or []:
        first.setdefault(g["shot"], (g["a"] / fps, g["b"] / fps))
    words = []
    wp = Path(doc["dir"]) / "episode" / "words.json"
    if wp.is_file():
        words = json.loads(wp.read_text(encoding="utf-8"))
    src = Path(doc["dir"]) / "out" / "board"
    W, H, CAP, PAD, COLS = 480, 270, 70, 14, 4
    n = max(1, len(r["shots"]))
    rows = (n + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * W + (COLS + 1) * PAD, rows * (H + CAP + PAD) + PAD + 60), (20, 17, 26))
    d = ImageDraw.Draw(sheet)
    head, body = _font(26), _font(17)
    d.text((PAD, 16), f"{cid} · beat {r['beat']} · {r.get('title', '')} · {r['mood']} · {r['s']:.1f}–{r['e']:.1f} s · "
                      f"{len(r['shots'])} shots", font=head, fill=(246, 239, 227))
    missing = []
    for i, s in enumerate(r["shots"]):
        x, y = PAD + (i % COLS) * (W + PAD), 60 + PAD + (i // COLS) * (H + CAP + PAD)
        p = src / f"{s}.png"
        if p.is_file():
            im = Image.open(p).convert("RGB")
            im.thumbnail((W, H))
            sheet.paste(im, (x, y))
        else:
            missing.append(s)
            d.rectangle([x, y, x + W, y + H], outline=(120, 100, 100))
        a, b = first.get(s, (0, 0))
        said = " ".join(w["w"] for w in words if a - 1e-6 <= w["s"] < b)
        d.text((x, y + H + 4), f"{s}  {a:.1f} s  ({b - a:.1f} s)", font=body, fill=(246, 239, 227))
        d.text((x, y + H + 28), said[:58], font=body, fill=(190, 180, 170))
    out = Path(doc["dir"]) / "out" / f"board-{cid}.jpg"
    sheet.save(out, quality=88)
    if missing:
        say(f"! no still for {', '.join(missing)}: run remotion wi {Path(doc['dir']).name} stills --chapter {cid}")
    return out


# ------------------------------------------------------------------ the delivery report (US1)
def report(doc: dict) -> dict:
    """out/report-long.json (R9): length, cuts per minute in the opening and after it, chapters, shots, voice
    characters, music seconds, credits."""
    from filmcheck import rhythm
    ep = episode(doc)
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    dur = tl["total"] / fps
    open_s = float(rhythm.WHATIF_LONG["open_s"])
    starts = sorted({g["a"] / fps for g in tl.get("segments") or []})
    cuts = [t for t in starts if t > 1e-6]
    o_end = min(open_s, dur)
    opening = len([c for c in cuts if c < o_end]) / max(o_end / 60, 1e-6)
    rest = len([c for c in cuts if c >= o_end]) / max((dur - o_end) / 60, 1e-6) if dur > o_end else 0.0
    try:
        costs = json.loads((Path(doc["dir"]) / "out" / "costs-long.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        costs = []
    moods = (ep.get("sound") or {}).get("moods") or {}
    rep = {"seconds": round(dur, 1), "opening_cuts_per_min": round(opening, 1), "rest_cuts_per_min": round(rest, 1),
           "chapters": len(ep.get("chapters") or []), "shots": len(tl.get("shots") or []),
           "voice_chars": sum(len(text_of([b])) for b in ep.get("script") or []) + max(0, len(ep.get("script") or []) - 1),
           "music_seconds": sum(float(s) for _, s in moods.values()),
           "credits": {"voice_chars_read": sum(c.get("chars", 0) for c in costs if c.get("step") == "voice"),
                       "music_seconds_generated": sum(c.get("seconds", 0) for c in costs if c.get("step") == "music")}}
    out = Path(doc["dir"]) / "out" / "report-long.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(rep, indent=1) + "\n")
    return rep
