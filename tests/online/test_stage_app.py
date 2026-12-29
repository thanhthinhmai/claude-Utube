"""specs/087 T017, T021, T022: films with flat characters in 3D sets on the app: New film, /me, Settings → Blender, what Claude
is told, the pictures of a fix, and the time Blender draws not counted as Claude's."""
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from helpers import PASSWORD, REPO, W, Studio, film_job

READY = {"ready": True, "code": None, "message": None, "fix": None, "version": "5.2.5", "gpu": "Fake GPU"}
NONE = {"ready": False, "code": "no_blender", "message": "Blender was not found on this machine (/mnt/c/secret/blender.exe)", "fix": "install it",
        "version": None, "gpu": None}


class StageApp(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        self.addCleanup(self.s.close)
        from blender import draws
        from studio import accounts, quotas
        self.draws = draws
        quotas.update_settings({"quota_films_default": 10})
        self.box = Path(tempfile.mkdtemp(prefix="stageapp-"))
        self.addCleanup(shutil.rmtree, self.box, True)
        p = mock.patch.dict(os.environ, {"STUDIO_BLENDER_CONFIG": str(self.box / "b.json"), "STUDIO_BLENDER_FAKE": "1",
                                         "STUDIO_BLENDER_WORK": str(self.box / "work")})
        p.start()
        self.addCleanup(p.stop)
        accounts.add_user("own@x.test", PASSWORD, "admin")
        self.c = self.s.signup_verified("m@x.test")
        self.own = self.s.client()
        self.own.post("/api/v1/auth/login", json={"email": "own@x.test", "password": PASSWORD}, headers=W)

    def ready(self, v):
        p = mock.patch.object(self.draws, "ready", return_value=v)
        p.start()
        self.addCleanup(p.stop)

    # ---- New film
    def test_the_look_goes_into_the_job(self):
        from studio import jobs
        self.ready(READY)
        r = film_job(self.c, engine="remotion", look="stage", workflow="full")
        self.assertEqual(201, r.status_code, r.text)
        inp = jobs.load(r.json()["id"])["input"]
        self.assertEqual(("stage", "fframes"), (inp["look"], inp["renderer"]))
        self.assertNotIn("look", jobs.load(film_job(self.c, engine="remotion").json()["id"])["input"])
        self.assertEqual(422, film_job(self.c, engine="page", look="stage").status_code)
        self.assertEqual(422, film_job(self.c, engine="remotion", look="stage", renderer="remotion").status_code)
        self.assertEqual(422, film_job(self.c, engine="remotion", look="other").status_code)

    def test_no_job_that_is_sure_to_fail(self):
        from studio import jobs
        self.ready(NONE)
        n = len(jobs.all_jobs())
        r = film_job(self.c, engine="remotion", look="stage")
        self.assertEqual((409, "blender_not_ready"), (r.status_code, r.json()["error"]["code"]))
        self.assertIn("Blender was not found", r.json()["error"]["message"])
        self.assertNotIn("secret", r.text)
        self.assertEqual(n, len(jobs.all_jobs()))

    def test_me_answers_at_once_and_without_paths(self):
        self.ready(NONE)
        self.draws._READY.update(value=None, at=0)
        b = self.c.get("/api/v1/me").json()["blender"]
        self.assertEqual((False, {"ready", "version", "gpu", "message"}), (b["ready"], set(b)))
        self.assertIn("checking", b["message"])
        self.draws._READY.update(value=NONE, at=time.time())
        r = self.c.get("/api/v1/me")
        self.assertIn("not found", r.json()["blender"]["message"])
        self.assertNotIn("secret", r.text)
        self.draws._READY.update(value=None, at=0)

    def browse(self):
        import subprocess
        from helpers import Server
        NODE_MODULES = REPO / "lib" / "lemo-opuscar" / "node_modules"
        from studio.server import create_app
        web = Server(create_app())
        try:
            r = subprocess.run(["node", str(Path(__file__).with_name("browser_stage.cjs")), web.url, "own@x.test", PASSWORD,
                                *filter(None, [os.environ.get("STAGE_SHOT")])],
                               capture_output=True, text=True, timeout=90, env={**os.environ, "NODE_PATH": str(NODE_MODULES)})
        finally:
            web.close()
        if r.returncode == 77:
            self.skipTest("cannot start a browser")
        self.assertEqual(0, r.returncode, r.stderr)
        got = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual([], got["errors"])
        self.assertLessEqual(got["wide"], 360)
        return got

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_pages_in_a_browser(self):
        self.ready(READY)
        self.draws._READY.update(value=READY, at=time.time())
        self.addCleanup(self.draws._READY.update, value=None, at=0)
        got = self.browse()
        self.assertIn("Ready · Blender 5.2.5", got["state"])
        self.assertTrue(got["enabled"])
        self.assertIn(["fframes", True], [x[:2] for x in got["renderers"]])
        self.assertIn(["remotion", False, True], got["renderers"], "the other renderer cannot be chosen with 3D scenes")

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_pages_without_blender(self):
        self.ready(NONE)
        self.draws._READY.update(value=NONE, at=time.time())
        self.addCleanup(self.draws._READY.update, value=None, at=0)
        got = self.browse()
        self.assertFalse(got["enabled"])
        self.assertIn("Blender was not found", got["why"])

    # ---- Settings
    def test_settings_are_the_owners(self):
        for how, path in (("get", "/api/v1/admin/blender"), ("put", "/api/v1/admin/blender"), ("post", "/api/v1/admin/blender/test")):
            kw = {"json": {}} if how == "put" else {}
            self.assertEqual(403, getattr(self.c, how)(path, headers=W, **kw).status_code)
        self.ready(NONE)
        self.assertIn("exe", self.own.get("/api/v1/admin/blender").json())
        self.assertFalse(self.own.post("/api/v1/admin/blender/test", headers=W).json()["ready"])

    def test_choosing_blender(self):
        self.ready(READY)
        def put(**b):
            return self.own.put("/api/v1/admin/blender", json=b, headers=W)
        with mock.patch.dict(os.environ, {"RUNNER": "docker"}):
            self.assertEqual(409, put(exe="").status_code)
        with mock.patch.dict(os.environ, {"RUNNER": "local"}):
            good, liar, other = (self.box / n for n in ("a/blender.exe", "b/blender.exe", "calc.exe"))
            for p, text in ((good, "echo 'Blender 5.2.5'"), (liar, "echo hello"), (other, "echo 'Blender 5.2.5'")):
                p.parent.mkdir(exist_ok=True)
                p.write_text(f"#!/bin/sh\ntouch {p}.ran\n{text}\n")
                p.chmod(0o755)
            for bad in (liar, other, self.box / "none" / "blender.exe"):
                self.assertEqual(422, put(exe=str(bad)).status_code, bad)
            self.assertFalse(Path(f"{other}.ran").exists(), "a program of another name is never started")
            self.assertFalse((self.box / "b.json").exists(), "a wrong choice keeps nothing")
            with mock.patch.object(self.draws.config, "win_path", side_effect=lambda p: str(p)):
                r = put(exe=str(good), work=str(self.box / "w"))
                self.assertEqual((200, str(good), str(self.box / "w")), (r.status_code, r.json()["exe"], r.json()["work"]))
                self.assertEqual(422, put(work="not/whole").status_code)
            self.assertEqual("", put(exe="").json()["exe"], "empty: the found one again")

    # ---- what Claude is told
    def test_the_prompt(self):
        import agent
        inp = {"style": "whatif-classic", "seconds": 60, "film": "f", "idea": "i", "engine": "remotion", "workflow": "full"}
        plain = agent.film_prompt(inp)
        self.assertNotIn("--look stage", plain)
        self.assertNotIn("3D sets", plain)
        p = agent.film_prompt({**inp, "look": "stage", "renderer": "fframes"})
        self.assertIn("remotion new f --look stage`", p)
        self.assertNotIn("--template", p)
        self.assertIn("remotion stage f --check", " ".join(p.split()))
        self.assertIn("<Stage view={P.stage_S1} t={t} />", p)

    def test_notes_on_a_film_with_scenes(self):
        import agent
        import worker
        d = self.box / "films" / "f"
        (d / "episode").mkdir(parents=True)
        self.assertEqual("", worker.stage_words(d, "f", "j1"))
        with mock.patch.object(agent, "WORK", self.box):
            old = agent.remotion_fix_prompt({"film": "f", "notes": ["n1"]})
            (d / "episode" / "stage").mkdir()
            self.assertEqual(old, agent.remotion_fix_prompt({"film": "f", "notes": ["n1"]}))
            for n in ("S1", "S2"):
                (d / "episode" / "stage" / f"{n}.tsx").write_text("x")
            self.assertIn("remotion stage f --status", agent.remotion_fix_prompt({"film": "f", "notes": ["n1"]}))
        words = worker.stage_words(d, "f", "j1")
        self.assertIn("(2 scenes)", words)
        self.assertIn("job run j1 -- sh {STUDIO}/bin/studio remotion stage f <shots> --draft", words)
        self.assertEqual("", worker.stage_words(None, "f", "j1"))

    # ---- the pictures of a fix
    def test_a_fix_takes_its_pictures_home(self):
        import worker
        wf, lib = self.box / "wf", self.box / "lib"
        for d, key, text in ((lib, "aaaaaaaa", "old"), (wf, "bbbbbbbb", "new")):
            for shot, k in (("S1", key), ("S2", "cccccccc")):
                p = d / "public" / "plates" / "stage" / f"{shot}-{k}"
                p.mkdir(parents=True)
                (p / "0000.jpg").write_text(text if shot == "S1" else "same")
            (d / "public" / "plates" / "stage" / "index.json").write_text(text)
            (d / "blender" / "sets").mkdir(parents=True)
            (d / "blender" / "sets" / "room.py").write_text(f"# {text}\n")
        (self.box / "secret").write_text("s")
        (wf / "blender" / "sets" / "link.py").symlink_to(self.box / "secret")
        (wf / "blender" / "sets" / "bad.py").write_text("import os")
        os.mkfifo(wf / "public" / "plates" / "pipe")
        worker.put_plates(wf, lib)
        st = lib / "public" / "plates" / "stage"
        self.assertEqual(["S1-bbbbbbbb", "S2-cccccccc"], sorted(p.name for p in st.iterdir() if p.is_dir()))
        self.assertEqual(("new", "# new\n"), ((st / "index.json").read_text(), (lib / "blender" / "sets" / "room.py").read_text()))
        self.assertFalse((lib / "blender" / "sets" / "link.py").exists())
        self.assertFalse((lib / "blender" / "sets" / "bad.py").exists() or (lib / "public" / "plates" / "pipe").exists())
        flat = self.box / "flat"
        flat.mkdir()
        worker.put_plates(flat, lib)                       # a film without pictures changes nothing
        self.assertEqual(2, len([p for p in st.iterdir() if p.is_dir()]))

    # ---- time and space
    def test_blenders_time_is_not_claudes(self):
        import worker
        w = self.s.worker if hasattr(self.s, "worker") else worker.Worker()
        jid = film_job(self.c).json()["id"]
        run = worker.Run("h", time.time() - 3000)
        with mock.patch.object(w, "runs", {jid: run}), mock.patch.object(w, "runner") as r, mock.patch.object(w, "failed") as failed, \
                mock.patch.object(w, "run_limit", 3600), mock.patch.object(w, "watchdog", 1800), mock.patch.object(worker.proxy, "last_ok", return_value=0), \
                mock.patch.object(w, "drawing_jobs", return_value={jid}), mock.patch.object(worker.time, "time") as clock:
            r.poll.return_value = None
            t0 = run.started + 3000
            for k in range(20):                            # five hours of drawing
                clock.return_value = t0 + 900 * k
                w.check_runs()
            failed.assert_not_called()
            w.drawing_jobs.return_value = set()
            for k in range(20, 24):
                clock.return_value = t0 + 900 * k
                w.check_runs()
            self.assertTrue(failed.called, "then Claude's own silence counts again")

    def test_a_run_may_take_as_long_as_the_film_needs(self):                       # specs/089 US5
        import worker
        w = worker.Worker()
        jid = film_job(self.c).json()["id"]
        j = {"id": jid, "input": {"film": "long", "seconds": 30}}
        self.assertEqual(3900, w.run_limit_of(j), "the length asked for")
        self.assertEqual(3600, w.run_limit_of({"id": jid, "input": None}))
        p = w.work_dir(jid) / "films" / "long" / "episode" / "timeline.json"
        p.parent.mkdir(parents=True)
        for seconds, limit in ((60, 4200), (1740, 21000), (9000, 28800)):
            p.write_text(json.dumps({"total": 25 * seconds, "fps": 25}))
            self.assertEqual(limit, w.run_limit_of(j))
        p.write_text("{")
        self.assertEqual(3900, w.run_limit_of(j))
        with mock.patch.dict(os.environ, {"STUDIO_RUN_LIMIT_S": "120"}):
            self.assertEqual(120, worker.Worker().run_limit_of(j), "set by hand")
        p.write_text(json.dumps({"total": 25 * 1740, "fps": 25}))
        run = worker.Run("h", 0)
        from studio import jobs
        jobs.update(jid, lambda x: x["input"].__setitem__("film", "long"))
        with mock.patch.object(w, "runs", {jid: run}), mock.patch.object(w, "runner") as r, mock.patch.object(w, "failed") as failed, \
                mock.patch.object(w, "drawing_jobs", return_value=set()), mock.patch.object(worker.time, "time") as clock, \
                mock.patch.object(worker.proxy, "last_ok", side_effect=lambda *_: clock.return_value):
            r.poll.return_value = None
            clock.return_value = 20900
            w.check_runs()
            failed.assert_not_called()
            clock.return_value = 21100
            w.check_runs()
            self.assertIn("longer than 350 minutes", failed.call_args[0][1])
            self.assertIn("kept", failed.call_args[0][1])

    def test_tidy_keeps_what_is_not_mine(self):
        from studio import jobs
        w = self.s.worker
        jid = film_job(self.c).json()["id"]
        top = self.box / "work" / "app"
        s = self.draws.config.settings()
        for j in (jid, "gone-job-1"):
            self.draws.mark(s, {"job": j, "film": "st", "kind": "stage"})
        (top / "other-studio").mkdir()
        (top / "other-studio" / "studio.txt").write_text("/somewhere/else")
        (top / "no-mark").mkdir()
        w.work_dir(jid).mkdir(parents=True, exist_ok=True)
        w.tidy_drawn()
        self.assertEqual({jid, "other-studio", "no-mark"}, {p.name for p in top.iterdir()})
        jobs.update(jid, lambda x: x.__setitem__("status", "done"))
        w.tidy_drawn()
        self.assertEqual({"other-studio", "no-mark"}, {p.name for p in top.iterdir()})


if __name__ == "__main__":
    unittest.main()
