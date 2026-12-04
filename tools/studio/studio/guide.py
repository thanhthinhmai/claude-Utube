"""The Guide (specs/057): Vietnamese articles in docs/guide/NN-<slug>.md, read by people in the app and by agents in
the repo. Title = the first "# " line, summary = the first paragraph after it. Links "NN-slug.md" between articles
become app links "#/guide/NN-slug" when shown in the app."""
import re
from pathlib import Path

from . import resources
from .store import StudioError

DIR = Path(__file__).resolve().parents[3] / "docs" / "guide"
SLUG = re.compile(r"^\d\d-[a-z0-9-]+$")
LINK = re.compile(r'href="(\d\d-[a-z0-9-]+)\.md(#[^"]*)?"')


def _parse(text: str) -> tuple:
    """(title, summary, body without the title line)."""
    lines = text.splitlines()
    i = next((n for n, x in enumerate(lines) if x.startswith("# ")), None)
    if i is None:
        return "", "", text
    title, rest = lines[i][2:].strip(), lines[i + 1:]
    para = []
    for x in rest:
        if x.strip():
            para.append(x.strip())
        elif para:
            break
    return title, " ".join(para), "\n".join(rest)


def _file(slug: str) -> Path:
    f = DIR / f"{slug}.md"
    if not SLUG.match(slug or "") or not f.is_file():
        raise StudioError("not_found", f"không có bài hướng dẫn \"{slug}\"", 404)
    return f


def articles() -> list:
    out = []
    for f in sorted(DIR.glob("*.md")):
        if SLUG.match(f.stem):
            title, summary, _ = _parse(f.read_text(encoding="utf-8"))
            out.append({"slug": f.stem, "title": title or f.stem, "summary": summary})
    return out


def article(slug: str) -> dict:
    title, summary, body = _parse(_file(slug).read_text(encoding="utf-8"))
    html = LINK.sub(lambda m: f'href="#/guide/{m.group(1)}"', resources.to_html(body))
    return {"slug": slug, "title": title or slug, "summary": summary, "html": html}
