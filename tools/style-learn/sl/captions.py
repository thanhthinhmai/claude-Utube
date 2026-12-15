"""specs/067 US1: a reference video's captions, its bracketed sound markers, and its sentences on the Whisper word times.

    fetch(set, v, lang)       → (source, vtt text) from YouTube with yt-dlp, no video download; uploader before automatic
    parse_vtt(text)           → (words, rolling): every caption token once, with its start time (rolling auto cues merged)
    sentences(words)          → (sentences, markers): markers pulled out of the text, sentences split at . ? ! and >>
    align(sents, whisper)     → each sentence placed on words.json times, aligned true/false (research R2)
    captions_set(set, …)      → writes references/<set>/profile/<v>/captions.json (data-model.md)
"""
import datetime
import difflib
import html
import re
import shutil
import tempfile
from pathlib import Path

from . import refset
from .refset import StepError

TIME = re.compile(r"(?:(\d+):)?(\d{1,2}):(\d{2})[.,](\d{3})")
CUE = re.compile(r"^\s*(\S+)\s+-->\s+(\S+)")
TAG_T = re.compile(r"<(\d+:\d{2}:\d{2}[.,]\d{3}|\d{1,2}:\d{2}[.,]\d{3})>")
TAG = re.compile(r"</?[^>]*>")
MARK = re.compile(r"^\[([^\]]+)\]$")
SNAPSHOT_S = 0.05          # rolling auto captions: 10 ms cues only repeat the line just shown
WINDOW_S = 10.0            # alignment looks ± this around the caption time (R2)
MIN_SHARE = 0.5            # fewer matched words than this share → the sentence keeps its caption times


class NoWords(Exception):
    """words.json missing: exit 3."""


def secs(s: str) -> float:
    m = TIME.match(s.strip())
    if not m:
        raise ValueError(f"bad VTT time {s!r}")
    h, mi, se, ms = m.groups()
    return int(h or 0) * 3600 + int(mi) * 60 + int(se) + int(ms) / 1000


def cues(text: str):
    """[(start, end, [raw lines])] of a VTT file; header and NOTE/STYLE blocks skipped."""
    out = []
    for block in re.split(r"\n[ \t]*\n(?=[^\n]*-->|\s*$|NOTE|STYLE|\d+\n)", text.replace("\ufeff", "").replace("\r\n", "\n")):
        lines = block.splitlines()
        for i, ln in enumerate(lines):
            m = CUE.match(ln)
            if m:
                out.append((secs(m[1]), secs(m[2]), lines[i + 1:]))
                break
    return out


def _tokens(line: str, t0: float, t1: float):
    """Words of one caption line with start times: inline <hh:mm:ss.mmm> tags when present, else spread by characters."""
    if TAG_T.search(line):
        out, t = [], t0
        for part in re.split(r"(<\d[^>]*>)", line):
            m = TAG_T.fullmatch(part)
            if m:
                t = secs(m[1])
                continue
            for w in html.unescape(TAG.sub("", part)).split():
                out.append([w, t])
        return out
    words = html.unescape(TAG.sub("", line)).split()
    n = sum(len(w) + 1 for w in words) or 1
    out, c = [], 0
    for w in words:
        out.append([w, round(t0 + (t1 - t0) * c / n, 3)])
        c += len(w) + 1
    return out


def _clean(line: str) -> str:
    return " ".join(html.unescape(TAG.sub("", line)).split())


def parse_vtt(text: str):
    """→ (words [{w, t}], rolling). Rolling (YouTube automatic) cues carry the previous line on top and come with 10 ms
    snapshot cues; both repeats are dropped so each spoken word appears once. Uploader cues are taken as they are."""
    cs = cues(text)
    rolling = any("<c>" in ln or TAG_T.search(ln) for _, _, ls in cs for ln in ls)
    words, last = [], None
    for t0, t1, raw in cs:
        lines = [ln for ln in raw if _clean(ln)]
        if not lines:
            continue
        if rolling:
            if t1 - t0 < SNAPSHOT_S:
                continue
            if len(lines) >= 2 and _clean(lines[0]) == last:
                lines = lines[1:]
            elif len(lines) == 1 and _clean(lines[0]) == last and not TAG_T.search(lines[0]):
                continue
        if any(TAG_T.search(ln) for ln in lines):
            toks = [x for ln in lines for x in _tokens(ln, t0, t1)]
        else:           # plain cue: words spread over the cue by characters, all lines together
            toks = _tokens(" ".join(lines), t0, t1)
        words += [{"w": w, "t": round(t, 3)} for w, t in toks]
        last = _clean(lines[-1])
        if words:
            words[-1].setdefault("end", round(t1, 3))
            words[-1]["end"] = round(t1, 3)
    return words, rolling


def _bracket_runs(words):
    """Join tokens of one marker split over spaces ('[upbeat', 'music]') into one token."""
    out, buf = [], None
    for w in words:
        if buf is None and w["w"].startswith("[") and "]" not in w["w"]:
            buf = dict(w)
            continue
        if buf is not None:
            buf["w"] += " " + w["w"]
            if "]" in w["w"]:
                out.append(buf)
                buf = None
            continue
        out.append(w)
    if buf is not None:
        out.append(buf)
    return out


def sentences(words):
    """→ (sentences [{text, start, end}], markers [{kind, t}]). Caption times: a sentence ends at its next word's start."""
    words = _bracket_runs(words)
    sents, marks, cur = [], [], []

    def close(t_end):
        if cur:
            sents.append({"text": " ".join(x["w"] for x in cur), "start": cur[0]["t"], "end": round(t_end, 3)})
            cur.clear()

    for i, w in enumerate(words):
        tok = w["w"]
        nxt = words[i + 1]["t"] if i + 1 < len(words) else w.get("end", w["t"] + 0.5)
        m = MARK.match(tok)
        if m:
            marks.append({"kind": m[1].strip().lower(), "t": w["t"]})
            continue
        if tok in (">>", "&gt;&gt;", "-"):
            close(w["t"])
            continue
        cur.append(w)
        if re.search(r"[.?!][\"')\]]*$", tok) and not _abbrev(tok):
            close(max(nxt, w["t"]))
    close(words[-1].get("end", words[-1]["t"] + 0.5) if words else 0)
    return sents, marks


ABBR = {"mr.", "mrs.", "ms.", "dr.", "st.", "jr.", "sr.", "vs.", "mt."}


def _abbrev(tok: str) -> bool:
    return tok.lower() in ABBR


def norm(w: str) -> str:
    """Lowercase, punctuation and $ off, digit commas off: '$1,000,' → '1000'."""
    w = w.lower().replace("’", "'")
    w = re.sub(r"(?<=\d),(?=\d)", "", w)
    return re.sub(r"[^\w']+", "", w).strip("'")


def _ntoks(text: str):
    return [x for x in (norm(w) for w in text.split()) if x]


def align(sents, whisper):
    """Place each sentence on the Whisper words (words.json `words`): in order, ± WINDOW_S around the caption time,
    word sequence matched with difflib; stray single matches far from the rest are dropped. Returns new list."""
    ww = [(norm(w["word"]), w["start"], w["end"]) for w in whisper]
    keys = [k for k, _, _ in ww]
    out, cursor = [], 0
    for s in sents:
        toks = _ntoks(s["text"])
        res = dict(s, aligned=False)
        if toks and ww:
            lo = cursor                     # never before the words the previous sentence took
            while lo < len(ww) and ww[lo][1] < s["start"] - WINDOW_S:
                lo += 1
            hi = lo
            while hi < len(ww) and ww[hi][1] <= s["end"] + WINDOW_S:
                hi += 1
            sm = difflib.SequenceMatcher(None, toks, keys[lo:hi], autojunk=False)
            pairs = [(b.a + k, lo + b.b + k) for b in sm.get_matching_blocks() for k in range(b.size)]
            pairs = _keep_run(pairs)
            if pairs and len(pairs) / len(toks) >= MIN_SHARE:
                j0, j1 = pairs[0][1], pairs[-1][1]
                res.update(start=ww[j0][1], end=ww[j1][2], aligned=True)
                cursor = j1 + 1
        out.append(res)
    return out


def _keep_run(pairs):
    """Keep the matched pairs that sit together: grow from the longest consecutive stretch, accepting a neighbour pair
    when its Whisper gap is at most the caption gap + 3 words."""
    if not pairs:
        return []
    runs, cur = [], [pairs[0]]
    for p in pairs[1:]:
        if p[0] == cur[-1][0] + 1 and p[1] == cur[-1][1] + 1:
            cur.append(p)
        else:
            runs.append(cur)
            cur = [p]
    runs.append(cur)
    k = max(range(len(runs)), key=lambda i: len(runs[i]))
    keep = list(runs[k])
    for r in reversed(runs[:k]):
        if keep[0][1] - r[-1][1] <= keep[0][0] - r[-1][0] + 3:
            keep = r + keep
    for r in runs[k + 1:]:
        if r[0][1] - keep[-1][1] <= r[0][0] - keep[-1][0] + 3:
            keep = keep + r
    return keep


def place_markers(marks, sents_before, sents_after, whisper):
    """A marker keeps its caption time, moved by the same shift as the sentence next to it when that one was aligned
    (a marker has no words of its own)."""
    out = []
    for m in marks:
        shift = 0.0
        for b, a in zip(sents_before, sents_after):
            if a["aligned"] and b["start"] >= m["t"]:
                shift = a["start"] - b["start"]
                break
        t = m["t"] + shift if abs(shift) < WINDOW_S else m["t"]
        out.append({"kind": m["kind"], "t": round(max(0.0, t), 3)})
    return out


# ---------------------------------------------------------------- YouTube

def _pick(tracks: dict, lang: str, auto: bool):
    if not tracks:
        return None
    order = ([f"{lang}-orig", lang] if auto else [lang]) + [k for k in tracks if k.split("-")[0] == lang]
    for k in order:
        if k in tracks and any(f.get("ext") == "vtt" for f in tracks[k]):
            return k
    return None


def fetch(url: str, lang: str, log=print):
    """→ (source 'uploader'|'automatic', lang key, vtt text) or (None, None, why). Raises ImportError without yt-dlp."""
    import yt_dlp
    base = {"quiet": True, "no_warnings": True, "skip_download": True, "noprogress": True}
    try:
        with yt_dlp.YoutubeDL(base) as y:
            info = y.extract_info(url, download=False)
    except Exception as e:  # network blocked, video gone, …
        return None, None, f"không đọc được trang video ({str(e).splitlines()[0][:160]})"
    for src, field, auto in (("uploader", "subtitles", False), ("automatic", "automatic_captions", True)):
        key = _pick(info.get(field) or {}, lang, auto)
        if not key:
            continue
        tmp = Path(tempfile.mkdtemp(prefix="captions."))
        try:
            opts = dict(base, outtmpl=str(tmp / "cap"), subtitlesformat="vtt", subtitleslangs=[key],
                        writesubtitles=not auto, writeautomaticsub=auto)
            with yt_dlp.YoutubeDL(opts) as y:
                y.download([url])
            got = sorted(tmp.glob("cap*.vtt"))
            if got:
                return src, key, got[0].read_text(encoding="utf-8")
        except Exception as e:
            log(f"! {src} {key}: {str(e).splitlines()[0][:160]}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return None, None, f"video không có phụ đề tiếng {lang}"


# ---------------------------------------------------------------- the step

def build(vtt: str, whisper_words, source: str, lang: str) -> dict:
    words, rolling = parse_vtt(vtt)
    sents, marks = sentences(words)
    placed = align(sents, whisper_words)
    return {"source": source, "lang": lang, "rolling": rolling,
            "sentences": [{"text": s["text"], "start": round(s["start"], 3), "end": round(s["end"], 3),
                           "aligned": s["aligned"]} for s in placed],
            "markers": place_markers(marks, sents, placed, whisper_words),
            "made": datetime.datetime.now().isoformat(timespec="seconds")}


def captions_set(name: str, videos=None, lang=None, vtt_file=None, log=print) -> int:
    """→ exit code: 0 all have captions · 1 some have none (captions.json with source none) · 3 words.json missing."""
    data = refset.load(name)
    vids = [v for v in data["videos"] if not videos or v["id"] in videos]
    if not vids:
        raise StepError(f"không có video nào khớp {videos} trong bộ {name}")
    if vtt_file and len(vids) != 1:
        raise StepError("--vtt chỉ dùng cho một video: thêm --videos vNN")
    code = 0
    for v in vids:
        prof = refset.profile_dir(name, v["id"])
        wp = prof / "words.json"
        if not wp.exists():
            log(f"✗ {v['id']}: chưa có words.json. Chạy trước: sh bin/studio learn transcribe {name}")
            return 3
        wj = refset.read_json(wp)
        lg = lang or wj.get("language") or "en"
        if vtt_file:
            text = Path(vtt_file).read_text(encoding="utf-8")
            source = "automatic" if parse_vtt(text)[1] else "uploader"
            key = lg
        else:
            url = v.get("origin") or (f"https://www.youtube.com/watch?v={v['source_id']}" if v.get("source_id") else None)
            if not url:
                source, key, text = None, None, "video đưa vào bằng tệp, không có link YouTube"
            else:
                log(f"… phụ đề {v['id']} ({lg}) ← {url}")
                try:
                    source, key, text = fetch(url, lg, log)
                except ImportError:
                    log("✗ chưa cài yt-dlp. Chạy: sh bin/studio deps learn --extra (hoặc dùng --vtt FILE)")
                    return 3
        if not source:
            refset.write_json(prof / "captions.json", {"source": "none", "lang": lg, "why": text, "sentences": [],
                                                       "markers": [], "made": datetime.datetime.now().isoformat(timespec="seconds")})
            log(f"! {v['id']}: không có phụ đề ({text}); bước lines sẽ chia câu từ words.json, không có marker")
            code = 1
            continue
        (prof / f"captions.{key}.vtt").write_text(text, encoding="utf-8")
        cap = build(text, wj.get("words") or [], source, key)
        refset.write_json(prof / "captions.json", cap)
        n_al = sum(s["aligned"] for s in cap["sentences"])
        kinds = {}
        for m in cap["markers"]:
            kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
        log(f"✓ {v['id']}: phụ đề {source} ({key}), {len(cap['sentences'])} câu ({n_al} đặt được trên words.json), "
            f"{len(cap['markers'])} marker" + (f": {', '.join(f'{k} {n}' for k, n in sorted(kinds.items()))}" if kinds else ""))
    return code
