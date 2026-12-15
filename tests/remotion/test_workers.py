"""specs/069: video parts drawn by several browsers at once (setting, env, clamp, run_parallel, split), and the self-check
computing shot signatures once per command, whatever the number of shots."""
import json
import os
import unittest
from pathlib import Path
from unittest import mock

from rmfake import FakeEngine, make_film, F

import engine  # noqa: E402
import selfcheck as SC  # noqa: E402

HERE = Path(__file__).resolve().parents[2]


class WorkersTest(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("STUDIO_RM_WORKERS", None)

    def tearDown(self):
        self.env.stop()

    def with_config(self, data):
        tmp = Path(self.enterContext(__import__("tempfile").TemporaryDirectory()))
        (tmp / ".studio").mkdir()
        (tmp / ".studio" / "config.json").write_text(json.dumps(data))
        return mock.patch.object(engine, "ROOT", tmp)

    def test_default_config_env_clamp(self):
        with self.with_config({}):
            self.assertEqual(engine.workers(), engine.DEFAULT_WORKERS)
        with self.with_config({"render_workers": 2}):
            self.assertEqual(engine.workers(), 2)
            os.environ["STUDIO_RM_WORKERS"] = "4"
            self.assertEqual(engine.workers(), 4)                 # env wins for one run
            os.environ["STUDIO_RM_WORKERS"] = "40"
            self.assertEqual(engine.workers(), engine.MAX_WORKERS)
            os.environ["STUDIO_RM_WORKERS"] = "0"
            self.assertEqual(engine.workers(), 1)
            os.environ["STUDIO_RM_WORKERS"] = "x"
            self.assertEqual(engine.workers(), engine.DEFAULT_WORKERS)

    def test_run_parallel_bundles_first_then_runs_all(self):
        calls, active, peak = [], [0], [0]
        import threading
        import time
        lock = threading.Lock()

        def fake_run(doc, jobs, br=None, on_line=None, comp=None):
            with lock:
                calls.append([j["out"] for j in jobs])
                active[0] += 1
                peak[0] = max(peak[0], active[0])
            time.sleep(0.05)
            for j in jobs:
                on_line and on_line({"done": j["out"], "frames": 1})
            with lock:
                active[0] -= 1
            return []

        seen = []
        groups = [[{"out": f"p{i}"}] for i in range(7)]
        with mock.patch.object(engine, "run", fake_run):
            done = engine.run_parallel({}, groups, {"browser": ""}, on_line=lambda o: seen.append(o["done"]), n=3)
        self.assertEqual(calls[0], [])                            # the bundle run comes first, alone
        self.assertEqual(sorted(o["done"] for o in done), [f"p{i}" for i in range(7)])
        self.assertEqual(sorted(seen), [f"p{i}" for i in range(7)])
        self.assertLessEqual(peak[0], 3)
        self.assertGreater(peak[0], 1)

    def test_run_parallel_raises_after_others(self):
        ran = []

        def fake_run(doc, jobs, br=None, on_line=None, comp=None):
            if jobs and jobs[0]["out"] == "bad":
                raise F.RmError("check", "render failed")
            ran.extend(j["out"] for j in jobs)
            return []

        with mock.patch.object(engine, "run", fake_run):
            with self.assertRaises(F.RmError):
                engine.run_parallel({}, [[{"out": "a"}], [{"out": "bad"}], [{"out": "c"}]], {"browser": ""}, n=2)
        self.assertEqual(sorted(ran), ["a", "c"])

    def test_one_worker_runs_in_order(self):
        calls = []
        with mock.patch.object(engine, "run", lambda doc, jobs, br=None, on_line=None, comp=None: calls.append(jobs) or []):
            engine.run_parallel({}, [[{"out": "a"}], [{"out": "b"}]], {"browser": ""}, n=1)
        self.assertEqual(calls, [[{"out": "a"}], [{"out": "b"}]])  # no bundle run, same as before

    def test_split_jobs_balances_frames(self):
        import fixer
        jobs = [{"from": 0, "to": 299}, {"from": 300, "to": 309}, {"from": 310, "to": 609}, {"from": 610, "to": 619}]
        g = fixer.split_jobs(jobs, 2)
        self.assertEqual(len(g), 2)
        self.assertEqual(sorted(sum(j["to"] - j["from"] + 1 for j in x) for x in g), [310, 310])
        self.assertEqual(len(fixer.split_jobs(jobs[:1], 3)), 1)

    def test_render_mjs_single_tab(self):
        src = (HERE / "tools" / "remotion" / "render.mjs").read_text()
        self.assertIn("concurrency: 1,", src)                    # tabs share one GPU process: no gain (research.md)


class SigsOnceTest(unittest.TestCase):
    def test_pass_all_computes_sigs_once(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            doc = json.loads((d / "film.json").read_text())
            doc["method"] = "whatif"
            (d / "film.json").write_text(json.dumps(doc))
            doc = F.load(d)
            SC.init(doc)
            real, calls = SC.sigs, []
            with mock.patch.object(SC, "sigs", lambda doc: calls.append(1) or real(doc)):
                SC.pass_all(doc, ["all"])
                self.assertEqual(len(calls), 1)
                now = real(doc)
                SC.pass_all(doc, ["S1", "S2"], now=now)
                SC.set_point(doc, "S3", "light", "pass", now=now)
                SC.status(doc, now=now)
                self.assertEqual(len(calls), 1)                   # a given `now` is never recomputed
            self.assertTrue(all(st == "pass" for _, st, _, _ in SC.status(doc)))


if __name__ == "__main__":
    unittest.main()
