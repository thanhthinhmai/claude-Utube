"""The written API docs (specs/056): every operation grouped and described, the intro covers the rules an agent needs,
paid calls marked, the readable page keeps the token, and docs cannot drift from the routes."""
import os
import unittest
from pathlib import Path

from helpers import PASSWORD, W, Studio

REPO = Path(__file__).resolve().parents[2]
INTRO_TOPICS = ["/api/v1", "{\"error\"", "Authorization: Bearer", "studio_session", "admin", "token_forbidden",
                "poll", "Idempotency-Key", "/uploads/tickets", "/api/mcp"]


def boss():
    """The studio's one admin (made on first use; the tests of this class share one studio)."""
    from studio import accounts
    if not any(u["email"] == "boss@x.test" for u in accounts.users()):
        accounts.signup("boss@x.test", PASSWORD, True, role="admin", verified=True)
    return accounts.get(next(u["id"] for u in accounts.users() if u["email"] == "boss@x.test"))


def ops(spec: dict) -> set:
    return {f"{m.upper()} {p}" for p, o in spec.get("paths", {}).items() for m in o}


class ApiDocs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.openapi.utils import get_openapi
        from studio import apidocs
        from studio.server import create_app
        cls.apidocs = apidocs
        cls.s = Studio()                                   # online mode
        app = create_app()
        cls.online = app.openapi()
        cls.code = ops(get_openapi(title="x", version="0", routes=app.routes))
        cls.client = cls.s.client()
        old = os.environ.pop("STUDIO_MODE")
        try:
            local = create_app()
            cls.local = local.openapi()
            cls.code |= ops(get_openapi(title="x", version="0", routes=local.routes))
        finally:
            os.environ["STUDIO_MODE"] = old
        cls.written = {k: (f, doc) for f, part in apidocs.parts() for k, doc in part["operations"].items()}

    @classmethod
    def tearDownClass(cls):
        cls.s.close()

    def test_every_served_operation_is_written(self):
        missing = sorted((ops(self.online) | ops(self.local)) - set(self.written))
        self.assertEqual(missing, [], "not documented in tools/studio/studio/apidocs/")

    def test_nothing_written_for_a_route_that_is_gone(self):
        self.assertEqual(sorted(set(self.written) - self.code), [], "documented but not in the code")

    def test_every_part_parses_and_has_a_group(self):
        files = sorted(p.name for p in self.apidocs.DIR.glob("*.json"))
        self.assertEqual(files, [f for f, _ in self.apidocs.parts()], "a part file does not parse")
        for f, part in self.apidocs.parts():
            self.assertTrue(part["tag"]["name"] and part["tag"]["description"], f)
            for k, doc in part["operations"].items():
                self.assertIn(doc.get("access"), self.apidocs.ACCESS, f"{f}: {k}")

    def test_every_operation_grouped_summarised_described(self):
        for spec in (self.online, self.local):
            names = [t["name"] for t in spec["tags"]]
            for p, o in spec["paths"].items():
                for m, op in o.items():
                    k = f"{m.upper()} {p}"
                    self.assertEqual(len(op.get("tags", [])), 1, k)
                    self.assertIn(op["tags"][0], names, k)
                    self.assertTrue(op.get("summary"), k)
                    self.assertGreaterEqual(len(self.written[k][1]["description"]), 40, k)

    def test_groups_in_menu_order(self):
        names = [t["name"] for t in self.online["tags"]]
        self.assertEqual(names[:3], ["Jobs", "Reviews", "Films"])
        self.assertEqual(names[-2:], ["System", "Guide"])

    def test_intro_covers_the_rules(self):
        text = self.online["info"]["description"]
        for t in INTRO_TOPICS:
            self.assertIn(t, text)
        self.assertEqual(set(self.online["components"]["securitySchemes"]), {"token", "session"})

    def test_paid_calls_marked(self):
        op = self.online["paths"]["/api/v1/jobs"]["post"]
        self.assertTrue(op.get("x-paid"))
        self.assertTrue(op["summary"].startswith("[Paid]"))
        self.assertIn("Idempotency-Key", [p["name"] for p in op["parameters"]])
        self.assertIn("409", op["responses"])
        for k, (_, doc) in self.written.items():
            m, _, p = k.partition(" ")
            if doc.get("paid") and p in self.online["paths"]:
                self.assertTrue(self.online["paths"][p][m.lower()].get("x-paid"), k)

    def test_token_forbidden_paths_stay_out(self):
        self.assertFalse([k for k in ops(self.online) if any(f in k for f in ("/me/tokens", "/admin/users", "/admin/accounts",
                                                                             "/admin/claude"))])
        self.assertNotIn("Users", [t["name"] for t in self.online["tags"]])    # no served operation left in it

    def test_owner_token_cannot_manage_accounts(self):
        from studio import tokens
        owner = boss()
        _, secret = tokens.create(owner, "agent", role="admin")
        c = self.s.client()
        c.cookies.clear()
        h = {"Authorization": f"Bearer {secret}"}
        for method, path in (("get", "/api/v1/admin/accounts"), ("put", f"/api/v1/admin/accounts/{owner['id']}")):
            r = getattr(c, method)(path, headers=h, **({"json": {"locked": True}} if method == "put" else {}))
            self.assertEqual((r.status_code, r.json()["error"]["code"]), (403, "token_forbidden"), path)
        self.assertEqual(c.get("/api/v1/admin/settings", headers=h).status_code, 200)   # other owner routes still open

    def test_readable_page_keeps_token_and_filters(self):
        boss()
        c = self.s.client()
        self.assertEqual(c.post("/api/v1/auth/login", json={"email": "boss@x.test", "password": PASSWORD},
                                headers=W).status_code, 200)
        r = c.get("/api/v1/docs")
        self.assertEqual(r.status_code, 200)
        for t in ('"persistAuthorization": true', '"filter": true', '"deepLinking": true', "/api/v1/openapi.json"):
            self.assertIn(t, r.text)
        spec = c.get("/api/v1/openapi.json").json()
        self.assertEqual(spec["tags"][0]["name"], "Jobs")

    def test_app_menu_links_the_docs(self):
        html = (REPO / "tools/studio/studio/web/index.html").read_text(encoding="utf-8")
        link = next(x for x in html.split("<a ") if 'href="/api/v1/docs"' in x)
        self.assertIn('target="_blank"', link)
        self.assertNotIn("local-only", link)                  # the desktop app runs online mode: show it there too


if __name__ == "__main__":
    unittest.main()
