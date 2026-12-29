"""Accounts, sessions, one-time links, rate limits and isolation between customers (T012; FR-001–004, FR-025, SC-003)."""
import unittest

from helpers import PASSWORD, W, OnlineProject, account_id


class Accounts(unittest.TestCase):
    def setUp(self):
        self.p = OnlineProject()

    def tearDown(self):
        self.p.close()

    def post(self, c, path, body):
        return c.post("/api/v1" + path, json=body, headers=W)

    def test_signup_verify_login_logout(self):
        from studio import accounts
        from studio.store import StudioError
        c = self.p.client()
        self.assertEqual(c.get("/api/v1/me").status_code, 401)
        r = self.post(c, "/auth/signup", {"email": "a@example.com", "password": PASSWORD, "accept_terms": True})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (403, "signup_closed"))      # 008 FR-111
        with self.assertRaises(StudioError) as e:
            accounts.signup("A@Example.com", "short", True)
        self.assertEqual(e.exception.code, "weak_password")
        accounts.signup("A@Example.com", PASSWORD, True)          # an unverified account (from 007) still verifies
        with self.assertRaises(StudioError) as e:
            accounts.signup("a@example.com", PASSWORD, True)
        self.assertEqual(e.exception.code, "email_taken")
        token = self.p.last_link("a@example.com", "verify")
        self.assertEqual(self.post(c, "/auth/login", {"email": "a@example.com", "password": "wrong password!"}).json()["error"]["code"], "bad_login")
        self.assertEqual(self.post(c, "/auth/login", {"email": "nobody@example.com", "password": "wrong password!"}).json()["error"]["code"], "bad_login")
        self.assertEqual(self.post(c, "/auth/login", {"email": "a@example.com", "password": PASSWORD}).status_code, 200)
        me = c.get("/api/v1/me").json()
        self.assertEqual((me["email"], me["verified"], me["role"]), ("a@example.com", False, "customer"))
        self.assertEqual(me["quota"]["films"], {"used": 0, "limit": 2})
        self.assertRegex(me["quota"]["resets_at"], r"-\d\d-01T00:00:00\+07:00$")
        self.assertEqual(self.post(c, "/auth/verify", {"token": token}).status_code, 200)
        self.assertEqual(self.post(c, "/auth/verify", {"token": token}).status_code, 410)      # used once
        self.assertTrue(c.get("/api/v1/me").json()["verified"])
        cookie = c.cookies.get("studio_session")
        self.assertTrue(cookie)
        self.assertEqual(c.post("/api/v1/auth/logout", headers=W).status_code, 204)
        c.cookies.set("studio_session", cookie)                                              # old cookie is dead
        self.assertEqual(c.get("/api/v1/me").status_code, 401)

    def test_expired_link(self):
        from studio import store
        from studio import accounts
        c = self.p.client()
        accounts.signup("b@example.com", PASSWORD, True)
        token = self.p.last_link("b@example.com", "verify")
        real = store.clock
        try:
            store.clock = lambda: real() + 25 * 3600
            self.assertEqual(self.post(c, "/auth/verify", {"token": token}).status_code, 410)
        finally:
            store.clock = real

    def code(self, c, email, password=PASSWORD):
        return self.post(c, "/auth/login", {"email": email, "password": password}).status_code

    def test_no_reset_by_mail(self):                                     # specs/090 FR-001
        self.p.signup_verified("c@example.com")
        self.assertEqual(self.post(self.p.client(), "/auth/forgot", {"email": "c@example.com"}).status_code, 405)
        self.assertEqual(self.post(self.p.client(), "/auth/reset", {"token": "x", "password": PASSWORD}).status_code, 405)
        from studio import mail
        mail.queue("c@example.com", "account_deleted")                   # a reset mail still waiting from before: skipped
        from studio import db
        with db.tx() as con:
            con.execute("UPDATE outbox SET template = 'reset'")
        self.assertEqual(self.p.flush_mail(), [])

    def test_reset_password_command(self):                               # FR-009
        import os
        import subprocess
        from helpers import REPO
        from studio import accounts
        accounts.signup("own@example.com", PASSWORD, True, role="admin", verified=True)
        member = self.p.signup_verified("mem@example.com")
        c, new = self.p.client(), "a brand new password"
        self.assertEqual(self.code(c, "own@example.com"), 200)
        for _ in range(5):
            self.code(self.p.client(), "own@example.com", "wrong password!")
        self.assertEqual(self.code(self.p.client(), "own@example.com"), 429)
        env = {k: v for k, v in os.environ.items() if k not in ("STUDIO_MODE", "STUDIO_DATA")}
        env["STUDIO_ADMIN_PASSWORD"] = new
        cli = [str(REPO / "tools" / ".venv" / "bin" / "python"), str(REPO / "tools" / "studio" / "studio_cli.py"),
               "app", "reset-password", "--data", str(self.p.data)]
        run = lambda *a, **e: subprocess.run([*cli, *a], env={**env, **e}, capture_output=True, text=True)   # noqa: E731
        self.assertEqual(run(STUDIO_ADMIN_PASSWORD="short").returncode, 1)
        self.assertEqual(run("nobody@example.com").returncode, 1)
        self.assertEqual(run(STUDIO_JOB="j1").returncode, 1)              # not for a job's agent
        gone = self.p.data / "nothing here"
        self.assertEqual(run("--data", str(gone)).returncode, 1)
        self.assertFalse(gone.exists())
        self.assertEqual(c.get("/api/v1/me").status_code, 200)            # nothing changed so far
        r = run()                                                         # no email: the only owner
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(new, r.stdout + r.stderr)
        self.assertEqual(c.get("/api/v1/me").status_code, 401)
        self.assertEqual(member.get("/api/v1/me").status_code, 200)
        self.assertEqual(self.code(self.p.client(), "own@example.com", new), 200)     # the lock is gone too
        self.assertEqual(run("Mem@Example.com").returncode, 0)
        self.assertEqual(self.code(self.p.client(), "mem@example.com", new), 200)
        accounts.add_user("own2@example.com", PASSWORD, "admin")
        self.assertEqual(run().returncode, 2)                             # two owners: say which

    def test_own_password_keeps_this_browser(self):                      # FR-004
        a, b = self.p.signup_verified("p@example.com"), self.p.client()
        self.code(b, "p@example.com")
        r = a.put("/api/v1/me", json={"password": "a brand new password", "old_password": PASSWORD}, headers=W)
        self.assertEqual(r.status_code, 200)
        self.assertEqual((a.get("/api/v1/me").status_code, b.get("/api/v1/me").status_code), (200, 401))

    def test_session_is_renewed_while_used(self):                        # FR-003
        from studio import store
        c, idle = self.p.signup_verified("s@example.com"), self.p.client()
        self.code(idle, "s@example.com")
        real, day = store.clock, 86400
        jar = {"Cookie": f"studio_session={c.cookies['studio_session']}"}
        fresh = self.p.client()
        try:
            store.clock = lambda: real() + 20 * day
            r = fresh.get("/api/v1/me", headers=jar)
            self.assertEqual(r.status_code, 200)
            self.assertIn("Max-Age=2592000", r.headers["set-cookie"])
            store.clock = lambda: real() + 45 * day
            self.assertEqual(fresh.get("/api/v1/me", headers=jar).status_code, 200)
            self.assertEqual(idle.get("/api/v1/me").status_code, 401)
        finally:
            store.clock = real

    def test_one_repeated_character_is_weak(self):                       # FR-008
        c = self.p.signup_verified("w@example.com")
        r = c.put("/api/v1/me", json={"password": "a" * 12, "old_password": PASSWORD}, headers=W)
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (422, "weak_password"))

    def test_signup_closed_and_locked(self):
        from studio import db
        c = self.p.signup_verified("d@example.com")
        self.assertNotIn("signup_open", db.settings())
        r = self.post(self.p.client(), "/auth/signup", {"email": "e@example.com", "password": PASSWORD, "accept_terms": True})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (403, "signup_closed"))
        with db.tx() as con:
            con.execute("UPDATE accounts SET locked_at = '2026-01-01T00:00:00+00:00' WHERE email = 'd@example.com'")
        self.assertEqual(c.get("/api/v1/me").json()["error"]["code"], "locked")
        self.assertEqual(self.post(self.p.client(), "/auth/login", {"email": "d@example.com", "password": PASSWORD}).json()["error"]["code"], "locked")

    def test_only_failures_count(self):                                  # FR-002
        from studio import store
        self.p.signup_verified("x@example.com")
        self.assertEqual([self.code(self.p.client(), "x@example.com") for _ in range(11)], [200] * 11)
        bad = lambda n: [self.code(self.p.client(), "x@example.com", "wrong password!") for _ in range(n)]   # noqa: E731
        self.assertEqual(bad(4), [401] * 4)
        self.assertEqual(self.code(self.p.client(), "x@example.com"), 200)        # clears the four of the email
        from studio import ratelimit
        ratelimit.clear("login_ip")                                               # the address keeps them: next test
        self.assertEqual(bad(5), [401] * 5)
        r = self.post(self.p.client(), "/auth/login", {"email": "X@example.com", "password": PASSWORD})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (429, "rate_limited"))
        self.assertEqual(int(r.headers["retry-after"]), r.json()["error"]["retry_after"])
        self.assertTrue(880 < r.json()["error"]["retry_after"] <= 901)
        real = store.clock
        try:
            store.clock = lambda: real() + 901
            self.assertEqual(self.code(self.p.client(), "x@example.com"), 200)
        finally:
            store.clock = real

    def test_one_address_is_limited_too(self):
        c = self.p.client()
        self.assertEqual([self.code(c, f"n{i}@example.com", "wrong password!") for i in range(6)], [401] * 5 + [429])

    def test_each_client_computer_has_its_own_address(self):             # the desktop gateway sends X-Forwarded-For
        import httpx
        from helpers import Server
        from studio.server import create_app
        web = Server(create_app())
        try:
            def code(ip):
                return httpx.post(f"{web.url}/api/v1/auth/login", json={"email": f"{ip}@example.com", "password": "wrong password!"},
                                  headers={**W, "X-Forwarded-For": ip}).status_code
            self.assertEqual([code("10.0.0.5") for _ in range(6)], [401] * 5 + [429])
            self.assertEqual(code("10.0.0.6"), 401)
        finally:
            web.close()

    def test_csrf(self):
        c = self.p.client()
        body = {"email": "f@example.com", "password": PASSWORD}
        self.assertEqual(c.post("/api/v1/auth/login", json=body).json()["error"]["code"], "csrf")
        self.assertEqual(c.post("/api/v1/auth/login", json=body, headers={**W, "Origin": "https://evil.test"}).json()["error"]["code"], "csrf")
        self.assertEqual(c.post("/api/v1/auth/login", json=body, headers={**W, "Origin": "https://studio.test"}).json()["error"]["code"], "bad_login")

    def test_health_hides_paths(self):
        h = self.p.client().get("/api/v1/health").json()
        self.assertEqual(h["mode"], "online")
        self.assertNotIn("root", h)

    def test_admin_create(self):
        import os
        import subprocess
        from helpers import REPO
        env = dict(os.environ, STUDIO_ADMIN_PASSWORD=PASSWORD)
        cli = [str(REPO / "tools" / ".venv" / "bin" / "python"), str(REPO / "tools" / "studio" / "studio_cli.py"), "admin", "create", "Boss@Example.com"]
        r = subprocess.run(cli, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(subprocess.run(cli[:-1] + ["other@example.com"], env=env, capture_output=True, text=True).returncode, 1)  # only one admin
        c = self.p.client()
        self.post(c, "/auth/login", {"email": "boss@example.com", "password": PASSWORD})
        me = c.get("/api/v1/me").json()
        self.assertEqual((me["role"], me["verified"]), ("admin", True))
        local = dict(env, STUDIO_MODE="local")
        self.assertEqual(subprocess.run(cli, env=local, capture_output=True, text=True).returncode, 1)

    def test_delete_account(self):
        c = self.p.signup_verified("g@example.com")
        self.assertEqual(c.request("DELETE", "/api/v1/me", json={"password": "wrong password!"}, headers=W).status_code, 401)
        self.assertEqual(c.request("DELETE", "/api/v1/me", json={"password": PASSWORD}, headers=W).status_code, 202)
        self.assertEqual(c.get("/api/v1/me").status_code, 401)
        self.assertEqual(self.post(self.p.client(), "/auth/login", {"email": "g@example.com", "password": PASSWORD}).status_code, 401)
        self.assertTrue(any("being deleted" in p.read_text() for p in self.p.flush_mail()))


class TwoCustomers(unittest.TestCase):
    """SC-003: no customer sees or downloads another customer's data, on every phase-1 path."""

    def setUp(self):
        self.p = OnlineProject()
        self.a = self.p.signup_verified("alice@example.com")
        self.b = self.p.signup_verified("bob@example.com")
        self.p.copy_fixtures_to(account_id(self.a))          # only Alice has a film, a set and a style
        from studio import jobs, reviews
        self.job = jobs.create("learn", "alice job", owner=account_id(self.a))
        self.rid = None
        from studio import store
        with store.as_account(account_id(self.a)):
            self.rid = reviews.create(self.job["id"], "style-2", "demo-set", "# Alice summary")["id"]

    def tearDown(self):
        self.p.close()

    PATHS = ["/films/demo-film", "/films/demo-film/video", "/films/demo-film/poster", "/films/demo-film/subtitles.vtt",
             "/sets/demo-set", "/sets/demo-set/sheets", "/sets/demo-set/sheets/v01_0000.jpg", "/sets/demo-set/proof/ref.jpg",
             "/styles/demo-style", "/styles/demo-style/styleframe"]

    def test_isolation(self):
        api = "/api/v1"
        for path in self.PATHS + [f"/jobs/{self.job['id']}", f"/reviews/{self.rid}"]:
            self.assertEqual(self.a.get(api + path).status_code, 200, path)
            self.assertEqual(self.b.get(api + path).status_code, 404, path)
        for path, key in (("/jobs", "jobs"), ("/reviews", "reviews"), ("/films", "films"), ("/sets", "sets"), ("/styles", "styles")):
            self.assertGreater(len(self.a.get(api + path).json()[key]), 0, path)
            self.assertEqual(self.b.get(api + path).json()[key], [], path)
        r = self.b.post(f"{api}/reviews/{self.rid}/decision", json={"value": "approve"}, headers=W)
        self.assertEqual(r.status_code, 404)
        self.assertEqual(self.a.post(f"{api}/reviews/{self.rid}/decision", json={"value": "approve"}, headers=W).status_code, 201)
        self.assertEqual(self.b.get(api + "/library").status_code, 200)       # the shared library is for everyone
        for c in (self.a, self.b):
            c.cookies.clear()
            for path in self.PATHS:
                self.assertEqual(c.get(api + path).status_code, 401, path)


if __name__ == "__main__":
    unittest.main()
