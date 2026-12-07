"""The Guide (specs/057, 059): eight Vietnamese articles in docs/guide/, shown in the app and read by agents; links between
articles work in the files and in the app; every studio command they name exists; nothing outside the folder is read."""
import os
import re
import unittest
from pathlib import Path

from helpers import PASSWORD, W, Studio

REPO = Path(__file__).resolve().parents[2]
GUIDE = REPO / "docs" / "guide"
ORDER = ["01-bat-dau", "02-lam-viec-voi-agent", "03-dung-app", "04-hoc-kenh-moi", "05-lam-mot-video",
         "06-video-remotion", "07-quy-trinh-thousand-days", "08-cap-nhat-app"]


def commands() -> set:
    """Top-level commands of bin/studio: the words of its main `case "$1"` arms."""
    src = (REPO / "bin" / "studio").read_text(encoding="utf-8")
    main = src[src.rindex('case "${1:-}" in'):] if 'case "${1:-}" in' in src else src
    words = set()
    for line in main.splitlines():
        m = re.match(r"\s*([a-z][a-z0-9 |-]*)\)", line)
        if m:
            words |= {w.strip() for w in m.group(1).split("|") if w.strip()}
    return words


class GuideFiles(unittest.TestCase):
    def test_articles_in_order_with_title_and_summary(self):
        from studio import guide
        got = guide.articles()
        self.assertEqual([a["slug"] for a in got], ORDER)
        for a in got:
            self.assertTrue(a["title"], a["slug"])
            self.assertGreaterEqual(len(a["summary"]), 40, a["slug"])

    def test_links_between_articles_resolve(self):
        for f in sorted(GUIDE.glob("*.md")):
            for target in re.findall(r"\]\((\d\d-[a-z0-9-]+\.md)(?:#[^)]*)?\)", f.read_text(encoding="utf-8")):
                self.assertTrue((GUIDE / target).is_file(), f"{f.name} → {target}")

    def test_every_named_command_exists(self):
        known = commands()
        self.assertIn("remotion", known)                      # the parser itself works
        for f in sorted(GUIDE.glob("*.md")):
            for word in re.findall(r"sh bin/studio ([a-z][a-z0-9-]*)", f.read_text(encoding="utf-8")):
                self.assertIn(word, known, f"{f.name}: sh bin/studio {word}")

    def test_thousand_days_figures(self):
        text = (GUIDE / "07-quy-trinh-thousand-days.md").read_text(encoding="utf-8")
        for figure in ("16 chương", "187 shot", "544,7 s", "4,23", "−14,4 LUFS", "bunker-days"):
            self.assertIn(figure, text)

    def test_article_html_links_and_safety(self):
        from studio import guide
        a = guide.article("01-bat-dau")
        self.assertIn('href="#/guide/06-video-remotion"', a["html"])
        self.assertNotIn(".md\"", a["html"])
        self.assertNotIn("<h1", a["html"])                    # the title is shown by the page, not twice
        for bad in ("../CLAUDE", "01-bat-dau.md", "x", "", "01-BAT-DAU"):
            with self.assertRaises(Exception, msg=bad):
                guide.article(bad)


class GuideApi(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        from studio import accounts
        accounts.signup("boss@x.test", PASSWORD, True, role="admin", verified=True)
        self.c = self.s.client()
        self.c.post("/api/v1/auth/login", json={"email": "boss@x.test", "password": PASSWORD}, headers=W)

    def tearDown(self):
        self.s.close()

    def test_list_and_read(self):
        r = self.c.get("/api/v1/guide")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([a["slug"] for a in r.json()["articles"]], ORDER)
        r = self.c.get("/api/v1/guide/06-video-remotion")
        self.assertEqual(r.status_code, 200)
        self.assertIn("<table>", r.json()["html"])
        self.assertIn("<pre><code>", r.json()["html"])
        self.assertEqual(self.c.get("/api/v1/guide/99-none").json()["error"]["code"], "not_found")
        self.assertEqual(self.c.get("/api/v1/guide/..%2FCLAUDE").status_code, 404)

    def test_needs_sign_in(self):
        c = self.s.client()
        c.cookies.clear()
        self.assertEqual(c.get("/api/v1/guide").status_code, 401)

    def test_with_a_token(self):
        from studio import accounts, tokens
        m = accounts.add_user("m@x.test", PASSWORD)
        _, secret = tokens.create(accounts.get(m["id"]), "agent")
        c = self.s.client()
        c.cookies.clear()
        r = c.get("/api/v1/guide/02-lam-viec-voi-agent", headers={"Authorization": f"Bearer {secret}"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("MCP", r.json()["html"])

    def test_local_mode(self):
        from studio.server import create_app
        from fastapi.testclient import TestClient
        old = os.environ.pop("STUDIO_MODE")
        try:
            r = TestClient(create_app(), base_url="http://localhost").get("/api/v1/guide")
        finally:
            os.environ["STUDIO_MODE"] = old
        self.assertEqual(len(r.json()["articles"]), len(ORDER))


class GuideUi(unittest.TestCase):
    def test_menu_route_and_page(self):
        web = REPO / "tools/studio/studio/web"
        html, js = (web / "index.html").read_text(encoding="utf-8"), (web / "app.js").read_text(encoding="utf-8")
        self.assertIn('href="#/guide" data-nav="guide"', html)
        self.assertIn("pageGuide", js)
        self.assertIn("#\\/guide", js)


if __name__ == "__main__":
    unittest.main()
