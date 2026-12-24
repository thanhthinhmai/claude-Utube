"""specs/083 T011: New film → Remotion passes the renderer to the job and the agent's `remotion new`; /me says whether
the fast path is ready without waiting for the GPU probe."""
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from helpers import PASSWORD, REPO, W, Studio

sys.path.insert(0, str(REPO / "tools" / "fframes"))
import ff  # noqa: E402


class RendererPrompt(unittest.TestCase):
    def test_agent_adds_the_flag(self):
        import agent
        inp = {"style": "whatif-classic", "seconds": 60, "film": "f", "idea": "i", "engine": "remotion"}
        self.assertNotIn("--renderer", agent.film_prompt(inp))
        p = agent.film_prompt({**inp, "renderer": "fframes"})
        self.assertIn("remotion new f --template whatif-classic --renderer fframes", p)
        self.assertIn("remotion new f --renderer fframes", p)
        p = agent.film_prompt({**inp, "renderer": "remotion", "workflow": "full"})
        self.assertIn("--renderer remotion", p)


class RendererApi(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        from studio import accounts, quotas
        quotas.update_settings({"quota_films_default": 10})
        accounts.add_user("m@x.test", PASSWORD)
        self.c = self.s.client()
        assert self.c.post("/api/v1/auth/login", json={"email": "m@x.test", "password": PASSWORD}, headers=W).status_code == 200
        self.style = self.c.get("/api/v1/library").json()["styles"][0]["slug"]

    def tearDown(self):
        self.s.close()

    def job(self, **extra):
        return self.c.post("/api/v1/jobs", json={"kind": "film", "style": self.style, "idea": "A fox", "seconds": 20,
                                                 **extra}, headers=W)

    def test_renderer_goes_into_the_job(self):
        from studio import jobs
        r = self.job(engine="remotion", renderer="fframes")
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(jobs.load(r.json()["id"])["input"]["renderer"], "fframes")
        r = self.job(engine="remotion", idea="A cat")
        self.assertNotIn("renderer", jobs.load(r.json()["id"])["input"])

    def test_renderer_only_for_remotion(self):
        self.assertEqual(self.job(engine="page", renderer="fframes").status_code, 422)
        self.assertEqual(self.job(engine="remotion", renderer="chrome").status_code, 422)

    def test_me_has_fframes(self):
        me = self.c.get("/api/v1/me").json()
        self.assertIn("fframes", me)
        self.assertEqual(set(me["fframes"]), {"ready", "gpu", "message"})


class PeekTest(unittest.TestCase):
    """ff.peek: the cached answer for pages, None until a check was made."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ffpeek-"))
        self.old = {k: os.environ.get(k) for k in ("STUDIO_FF_CONF", "STUDIO_FF_WIN_DIR", "STUDIO_FF_FAKE")}
        os.environ.update(STUDIO_FF_CONF=str(self.tmp / "fframes.json"), STUDIO_FF_WIN_DIR=str(self.tmp / "win"),
                          STUDIO_FF_FAKE=str(REPO / "tests" / "remotion" / "fffake.py"))
        (self.tmp / "win").mkdir()

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_peek(self):
        self.assertIsNone(ff.peek())
        ff.write_check({"usable": False, "parts": [{"name": "program", "ok": False, "info": "missing", "fix": "install"}]})
        p = ff.peek()
        self.assertEqual((p["renderer"], p["fresh"]), ("remotion", True))
        self.assertIn("program: missing → install", p["reason"])
        r = json.loads(ff.check_path().read_text()); r["at"] = time.time() - ff.CHECK_TTL - 5
        ff.check_path().write_text(json.dumps(r))
        self.assertFalse(ff.peek()["fresh"])


class RendererEdit(unittest.TestCase):
    """specs/083 T018/T020: op renderer-set and the job page's renderer block."""
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ffedit-"))
        self.old = {k: os.environ.get(k) for k in ("STUDIO_FF_CONF", "STUDIO_FF_WIN_DIR", "STUDIO_FF_FAKE")}
        win = self.tmp / "win"
        (win / "bin").mkdir(parents=True); (win / "fonts").mkdir()
        os.environ.update(STUDIO_FF_CONF=str(self.tmp / "fframes.json"), STUDIO_FF_WIN_DIR=str(win),
                          STUDIO_FF_FAKE=str(REPO / "tests" / "remotion" / "fffake.py"))
        self.win = win
        self.d = self.tmp / "film"
        (self.d / "episode").mkdir(parents=True)
        (self.d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": "film", "fps": 30}))
        sys.path.insert(0, str(REPO / "tools"))

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def ready(self):
        for f in ("studio-ff.exe", *ff.DLLS):
            (self.win / "bin" / f).write_bytes(b"x")
        fonts = [f"{fam.replace(' ', '')}-{w}.ttf" for fam, ws in ff.FONTS.items() for w in ws] + ff.alias_names()
        for f in fonts:
            (self.win / "fonts" / f).write_bytes(b"x")
        Path(os.environ["STUDIO_FF_CONF"]).write_text(json.dumps({"built": {"version": ff.VERSION, "src_hash": ff.src_hash()}}))

    def renderer(self):
        return json.loads((self.d / "film.json").read_text()).get("renderer")

    def test_switch_both_ways(self):
        from filmcheck import edit
        r = edit.run(self.d, "renderer-set", {"renderer": "fframes"})
        self.assertFalse(r["ok"])                                       # this machine cannot: refused
        self.assertIn("not usable", r["error"])
        self.assertIsNone(self.renderer())
        self.ready()
        base = edit._renderer_base(self.d)
        r = edit.run(self.d, "renderer-set", {"renderer": "fframes"}, base=base)
        self.assertTrue(r["ok"], r)
        self.assertEqual(self.renderer(), "fframes")
        self.assertIn("whole video", r["check"]["note"])
        self.assertEqual(r["stale"], [])
        r = edit.run(self.d, "renderer-set", {"renderer": "remotion"}, base=base)   # an old base: reload
        self.assertEqual(r["code"], 4)
        r = edit.run(self.d, "renderer-set", {"renderer": "remotion"})
        self.assertEqual(self.renderer(), "remotion")
        log = (self.d / ".check" / "edits.jsonl").read_text()
        self.assertIn('"op": "renderer-set"', log)

    def test_not_for_other_engines(self):
        from filmcheck import edit
        (self.d / "film.json").write_text(json.dumps({"engine": "ae"}))
        self.assertFalse(edit.run(self.d, "renderer-set", {"renderer": "remotion"})["ok"])

    def test_block(self):
        from studio import filmsteps
        self.ready()
        ff.write_check(ff.status())
        b = filmsteps.renderer_block(self.d)
        self.assertEqual((b["renderer"], b["fast_ready"], b["last"]), ("remotion", True, None))
        (self.d / "out").mkdir()
        (self.d / "out" / "build.json").write_text(json.dumps({"path": "fframes", "gpu": "RTX", "encoder": "nvenc",
                                                                "renderer": "gpu", "stages": {"svg": 1, "draw": 2}}))
        b = filmsteps.renderer_block(self.d)
        self.assertEqual((b["last"]["path"], b["last"]["gpu"], b["last"]["draw_s"]), ("fframes", "RTX", 3))
        (self.d / "film.json").write_text(json.dumps({"engine": "page"}))
        self.assertIsNone(filmsteps.renderer_block(self.d))

    def test_api_allows_the_op(self):
        from studio import actions
        self.assertEqual(actions.check_args("shots", "renderer-set", {"renderer": "fframes"}), {"renderer": "fframes"})


if __name__ == "__main__":
    unittest.main()
