"""Block channel names, people, titles and verbatim lines from style files (research.md §12, FR-015, FR-021)."""
import re
import sys
import unicodedata
from pathlib import Path

from . import refset

NGRAM = 6
TOKEN = re.compile(r"[a-z0-9]+|[぀-ヿ㐀-䶿一-鿿]")


def norm(s: str) -> str:
    s = (s or "").replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def tokens(s: str) -> list:
    return TOKEN.findall(norm(s))


GENERIC = {"the", "a", "an", "of", "and", "official", "channel", "tv", "studio", "studios", "media", "kenh", "vlog"}


def deny_terms(data: dict) -> list:
    """Each term as a token sequence: channel, handle, titles, and the user's own list.
    Channel names of 3+ words also block every 2-word piece, so "Mèo Lười Night" is caught for "Mèo Lười Studio"."""
    raw, names_ = list(data.get("deny", [])), []
    for v in data.get("videos", []):
        raw += [v.get("channel"), v.get("title"), v.get("handle")]
        names_.append(v.get("channel"))
    terms = []

    def add(tk):
        if tk and len("".join(tk)) >= 3 and tk not in terms:
            terms.append(tk)
    for t in raw:
        add(tokens(t or ""))
    for n in names_:
        tk = tokens(n or "")
        if len(tk) >= 3:
            for i in range(len(tk) - 1):
                if not set(tk[i:i + 2]) <= GENERIC:
                    add(tk[i:i + 2])
    return terms


def proper_nouns(name: str) -> list:
    """Capitalised words inside sentences (not at their start) that occur twice or more in the transcripts:
    likely names of people or characters, so they are blocked too (FR-015)."""
    counts, lower = {}, {}
    for f in (refset.set_dir(name) / "profile").glob("*/words.json"):
        words = [w.get("word", "").strip() for w in refset.read_json(f).get("words", [])]
        for i, w in enumerate(words):
            core = w.strip("\"'“”‘’()[],;:.!?")
            if core[:1].islower():
                k = tuple(tokens(core))
                lower[k] = lower.get(k, 0) + 1
            if i == 0 or not core[:1].isupper() or core == "I" or len(core) < 3:
                continue
            if words[i - 1].rstrip("\"'”’)").endswith((".", "!", "?")):
                continue                              # start of a sentence: capitalised anyway
            tk = tokens(core)
            if tk:
                counts[tuple(tk)] = counts.get(tuple(tk), 0) + 1
    # a word that is mostly written in lower case ("The" after a quote) is an ordinary word, not a name
    return [list(k) for k, n in counts.items() if n >= 2 and lower.get(k, 0) < n]


def lower_words(name: str) -> set:
    """Words the transcripts also write in lower case ("miss" beside "Miss"): an ordinary word there too."""
    out = set()
    for f in (refset.set_dir(name) / "profile").glob("*/words.json"):
        for w in refset.read_json(f).get("words", []):
            core = w.get("word", "").strip().strip("\"'“”‘’()[],;:.!?")
            if core[:1].islower():
                out.add(tuple(tokens(core)))
    return out


def transcript_grams(name: str) -> set:
    grams = set()
    pdir = refset.set_dir(name) / "profile"
    for f in pdir.glob("*/words.json"):
        tk = []
        for w in refset.read_json(f).get("words", []):
            tk += tokens(w.get("word", ""))
        grams.update(tuple(tk[i:i + NGRAM]) for i in range(len(tk) - NGRAM + 1))
    return grams


def _name_like(raw: str, ordinary: bool) -> bool:
    """A written word that can be a name from the transcripts: without accents (the Vietnamese "máy" is not the
    name "May"), and capitalised when the transcripts also use the word in lower case ("miss" is not "Miss")."""
    return norm(raw) == raw.lower() and (raw[:1].isupper() or not ordinary)


def _scan(text: str, terms: list, grams: set, proper: list = (), ordinary: set = frozenset()) -> list:
    """[(line, phrase, reason)] over the whole text, so a quote split across lines is still caught.
    proper: names guessed from the transcripts; they match only name-like written words (_name_like)."""
    seq = []
    for ln, line in enumerate(text.splitlines(), 1):
        for raw in re.findall(r"\w+", line):
            seq += [(t, ln, raw) for t in tokens(raw)]
    words = [t for t, _, _ in seq]
    found, seen, covered = [], set(), set()
    proper = [list(t) for t in proper if list(t) not in terms]
    terms = sorted([(t, False) for t in terms] + [(t, True) for t in proper], key=lambda x: len(x[0]), reverse=True)
    for i in range(len(words)):
        for tk, pn in terms:                              # report the longest match only
            span = set(range(i, i + len(tk)))
            if pn and not all(_name_like(seq[j][2], tuple(tk) in ordinary) for j in span if j < len(seq)):
                continue
            if words[i:i + len(tk)] == tk and not span & covered:
                covered |= span
                found.append((seq[i][1], " ".join(tk), "tên kênh, tiêu đề hoặc tên bị cấm"))
        g = tuple(words[i:i + NGRAM])
        if len(g) == NGRAM and g in grams and (seq[i][1], g) not in seen:
            seen.add((seq[i][1], g))
            found.append((seq[i][1], " ".join(g), f"trùng {NGRAM} từ liên tiếp với lời thoại gốc"))
    return found


def _context(name: str):
    data = refset.load(name)
    terms = deny_terms(data)
    return terms, (proper_nouns(name), lower_words(name)), transcript_grams(name)


def check_files(name: str, files) -> list:
    terms, proper, grams = _context(name)
    out = []
    for f in files:
        f = Path(f)
        for ln, phrase, why in _scan(f.read_text(encoding="utf-8", errors="replace"), terms, grams, *proper):
            out.append({"file": str(f), "line": ln, "phrase": phrase, "reason": why})
    return out


def check_strings(name: str, strings) -> list:
    terms, proper, grams = _context(name)
    return [{"file": "(tên)", "line": 1, "phrase": p, "reason": r}
            for s in strings if s for _, p, r in _scan(s.replace("-", " "), terms + [t for t in proper[0] if t not in terms], grams)]


def report(violations) -> None:
    for v in violations:
        print(f"{v['file']}:{v['line']}: \"{v['phrase']}\" ({v['reason']})", file=sys.stderr)


def cli(name: str, files) -> int:
    v = check_files(name, files)
    if v:
        report(v)
        print(f"✗ {len(v)} vi phạm: sửa rồi chạy lại.", file=sys.stderr)
        return 1
    print("✓ không có tên kênh, tiêu đề hay câu thoại nguyên văn.")
    return 0
