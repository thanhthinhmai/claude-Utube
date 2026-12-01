"""Which shot uses which part of the shared kit (specs/044 FR-012), like `ae uses`.
A shot uses a name when its block in shots.tsx (export const S12 … up to the next export) calls or renders it, directly
or through a helper defined at the top of shots.tsx."""
import re
from pathlib import Path

KIT = Path(__file__).resolve().parent / "kit"
EXPORT = re.compile(r"^export (?:const|function|type)\s+(\w+)", re.M)
SHOT = re.compile(r"^export const (S[0-9]{1,3}[a-z]?)\b", re.M)
WORD = re.compile(r"\b[A-Za-z_]\w*\b")


def kit_names(files=None) -> dict:
    """{name: kit file (relative)} for every name the kit exports."""
    out = {}
    for f in files or sorted(KIT.rglob("*.ts*")):
        for m in EXPORT.finditer(f.read_text(encoding="utf-8")):
            out.setdefault(m.group(1), str(f.relative_to(KIT)))
    return out


def blocks(src: str) -> tuple:
    """(head, {shot: block}): head = everything before the first shot (local helpers)."""
    hits = list(SHOT.finditer(src))
    if not hits:
        return src, {}
    out = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(src)
        out[m.group(1)] = src[m.start():end]
    return src[:hits[0].start()], out


def helpers(head: str) -> dict:
    """Local helpers of shots.tsx: {name: words used in its body}."""
    parts = re.split(r"^(?=const |function |export const (?!S\d))", head, flags=re.M)
    out = {}
    for p in parts:
        m = re.match(r"(?:export )?(?:const|function)\s+(\w+)", p)
        if m:
            out[m.group(1)] = set(WORD.findall(p)) - {m.group(1)}
    return out


def uses(shots_file: Path, names) -> dict:
    """{shot: sorted names of `names` it uses}."""
    names = set(names)
    head, bl = blocks(Path(shots_file).read_text(encoding="utf-8"))
    hp = helpers(head)

    def reach(words, seen):
        found = set(words) & names
        for w in set(words) & set(hp):
            if w not in seen:
                seen.add(w)
                found |= reach(hp[w], seen)
        return found

    return {s: sorted(reach(set(WORD.findall(b)), set())) for s, b in bl.items()}
