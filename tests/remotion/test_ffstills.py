"""specs/084: every picture of an fframes film on the fast path: batches of stills, the film's other compositions, camera
data, waiting for the lock. The first class uses the fakes; the second bundles the starter film for Node (no GPU)."""
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import test_ffpath
from rmfake import RM, ROOT, F, engine
from test_ffpath import ff, ffpath


def px(png):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(png), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True)
    return tuple(r.stdout[:3])


def dims(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return tuple(int(x) for x in r.stdout.strip().split(","))


class StillsTest(unittest.TestCase):
    setUpBase, tearDownBase = test_ffpath.FFPathTest.setUp, test_ffpath.FFPathTest.tearDown
    run_jobs = staticmethod(test_ffpath.FFPathTest.run_jobs)
    set_renderer, doc, calls = (test_ffpath.FFPathTest.set_renderer, test_ffpath.FFPathTest.doc, test_ffpath.FFPathTest.calls)

    def setUp(self):
        self.setUpBase()
        self.set_renderer("fframes")
        os.environ["FF_FAKE_BY_FRAME"] = "1"

    def tearDown(self):
        os.environ.pop("FF_FAKE_BY_FRAME", None)
        self.tearDownBase()

    def draw(self, jobs, comp=None):
        doc = self.doc()
        return engine._run_ff(doc, jobs, engine.browser(doc), None, comp)

    def job(self, frame, name, scale=1.0):
        return {"kind": "still", "frame": frame, "out": str(self.tmp / "o" / name), "scale": scale}

    # FR-001..FR-003
    def test_a_batch_in_one_run(self):
        jobs = [self.job(7, "a.png"), self.job(2, "b.png"), self.job(7, "c.png"), self.job(20, "d.jpg")]
        done = self.draw(jobs)
        self.assertEqual(len(done), 4)
        self.assertEqual(self.calls(), [{"clips": [[0, 3]], "encoder": "png"}])
        for name, f in (("a.png", 7), ("b.png", 2), ("c.png", 7)):           # the order asked, a frame twice, exact colour
            self.assertEqual(px(self.tmp / "o" / name), (f * 10, 0, 0), name)
        self.assertAlmostEqual(px(self.tmp / "o" / "d.jpg")[0], 200, delta=4)
        self.assertEqual((self.tmp / "o" / "a.png").read_bytes()[:4], b"\x89PNG")
        self.assertEqual((self.tmp / "o" / "d.jpg").read_bytes()[:2], b"\xff\xd8")
        self.assertEqual(list((self.win / "jobs").rglob("*.svg.gz")), [])    # nothing is left on the Windows side

    def test_b_one_run_per_scale(self):
        self.draw([self.job(1, "a.png", 0.5), self.job(2, "b.png"), self.job(3, "c.png", 0.5)])
        self.assertEqual(len(self.calls()), 2)
        self.assertEqual(dims(self.tmp / "o" / "a.png"), (160, 90))
        self.assertEqual(dims(self.tmp / "o" / "b.png"), (320, 180))
        self.assertEqual(px(self.tmp / "o" / "c.png"), (30, 0, 0))

    def test_c_other_compositions(self):
        real, seen = ffpath.frames, []

        def spy(doc, prog, a, b, out, comp=None, only=None):
            seen.append((comp, only))
            return real(doc, prog, a, b, out, comp, only)
        with mock.patch.object(ffpath, "frames", spy), \
                mock.patch.object(engine, "run", side_effect=AssertionError("Remotion was called")):
            self.draw([self.job(1, "a.png")], comp="DemoBoard")
            self.draw([{"kind": "video", "from": 0, "to": 9, "out": str(self.tmp / "o" / "cam.mp4"), "scale": 1}], comp="DemoCam")
        self.assertEqual(seen, [("DemoBoard", [1]), ("DemoCam", None)])

    def test_d_error_names_sheet_or_shot(self):
        os.environ["FF_FAKE_UNSUPPORTED"] = "1"
        with self.assertRaises(F.RmError) as e:
            self.draw([self.job(0, "a.png"), self.job(1, "b.png")], comp="DemoDesign")
        self.assertIn("model sheet 2", e.exception.message)
        doc = self.doc()
        self.assertEqual(ffpath.where(doc, 2, "DemoBoard"), "S3")
        self.assertEqual(ffpath.where(doc, 40), "S2")
        self.assertEqual(ffpath.where(doc, 40, "DemoCam"), "S2")

    def test_e_no_gpu_no_quiet_change(self):
        os.environ["STUDIO_FF_FAKE_DEVICE"] = "cpu"
        with self.assertRaises(F.RmError) as e:
            self.draw([self.job(0, "a.png")])
        self.assertEqual(e.exception.code, "software")

    def test_e2_a_failed_clip_is_tried_again(self):
        out = [str(self.tmp / "o" / f"{n}.mp4") for n in "ab"]
        jobs = [{"kind": "video", "from": i * 10, "to": i * 10 + 9, "out": o, "scale": 1} for i, o in enumerate(out)]
        fails = self.tmp / "fails"
        with mock.patch.dict(os.environ, {"FF_FAKE_FAILS": str(fails)}), mock.patch.object(ffpath, "RETRY_AFTER", (0, 0)):
            fails.write_text(".x..")                                          # clip b fails once: only b is drawn again
            self.draw(jobs)
            self.assertEqual([len(c["clips"]) for c in self.calls()], [2, 1])
            self.assertTrue(all(Path(o).is_file() for o in out))
            fails.write_text("xxx")                                           # three times: the step stops and says why
            with self.assertRaises(F.RmError) as e:
                self.draw(jobs)
        self.assertIn("No capable devices found (S1)", e.exception.message)

    # FR-006, SC-005
    def test_f_waits_for_the_other_film(self):
        live = subprocess.Popen(["sleep", "30"])
        (self.win / "lock").write_text(json.dumps({"film": "other", "pid": live.pid}))
        t = threading.Timer(0.6, lambda: (live.kill(), live.wait()))
        t.start()
        says, t0 = [], time.time()
        try:
            p = ff.lock("demo", wait=20, say=says.append)
        finally:
            t.join()
        self.assertGreater(time.time() - t0, 0.4)
        self.assertEqual(says, ["waiting: a fast-path render is running (other)"])
        self.assertEqual(json.loads(p.read_text())["film"], "demo")
        ff.unlock(p)
        self.assertFalse(p.exists())
        self.assertNotIn(ff.HOLDER, os.environ)

    def test_f2_lock_given_back_after_each_run(self):
        doc = self.doc()
        br = engine.browser(doc)
        self.assertTrue((self.win / "lock").exists())
        for _ in range(2):                                                    # the same answer serves a second run
            engine._run_ff(doc, [self.job(1, "a.png")], br, None, None)
            self.assertFalse((self.win / "lock").exists())
        os.environ["FF_FAKE_UNSUPPORTED"] = "0"
        with self.assertRaises(F.RmError):
            engine._run_ff(doc, [self.job(1, "a.png")], br, None, None)
        self.assertFalse((self.win / "lock").exists())

    def test_g_child_works_under_the_parents_lock(self):
        p = ff.lock("demo")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import ff; print(ff.lock('demo'))")
        r = subprocess.run([sys.executable, "-c", code, str(ROOT / "tools" / "fframes")], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "None", r.stderr)
        self.assertTrue(p.exists())
        env = {k: v for k, v in os.environ.items() if k != ff.HOLDER}
        r = subprocess.run([sys.executable, "-c", code, str(ROOT / "tools" / "fframes")], capture_output=True, text=True, env=env)
        self.assertIn("a fast-path render is running (demo)", r.stderr)      # another process does not
        ff.unlock(p)


@unittest.skipUnless((RM / "node_modules" / "@remotion" / "bundler").is_dir() and shutil.which("node"),
                     "Remotion not installed (sh bin/studio deps remotion)")
class NodeFramesTest(unittest.TestCase):
    """The real Node program: chosen frames and camera data, without a browser."""
    NAME = "rmtest-ffstills"

    @classmethod
    def setUpClass(cls):
        cls.d = ROOT / "films" / cls.NAME
        shutil.rmtree(cls.d, ignore_errors=True)
        cls.tmp = Path(tempfile.mkdtemp(prefix="ffnode-"))
        subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "new", cls.NAME, "--renderer", "remotion"], check=True,
                       capture_output=True)
        idx = cls.d / "episode" / "index.tsx"
        idx.write_text(idx.read_text() + "\nimport { withCam } from '../../engine/cam';\nwithCam(starter, { timeline: timeline as Timeline, shots: { S1, S2 } }, { auto: true });\n")
        cls.doc = F.load(cls.d)
        ffpath._STATE["bundles"] = {}
        cls.key = engine.bundle_key(cls.doc, F.hashes(cls.doc))
        cls.prog = ffpath.bundle(cls.doc, cls.key)

    @classmethod
    def tearDownClass(cls):
        ffpath._STATE["bundles"] = {}
        shutil.rmtree(cls.d, ignore_errors=True)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_chosen_frames_are_those_frames(self):
        ffpath.frames(self.doc, self.prog, 0, 70, self.tmp / "all")
        row = ffpath.frames(self.doc, self.prog, 0, 0, self.tmp / "some" / "svg", only=[70, 3, 70])
        self.assertEqual(row["frames"], 3)
        got = [gzip.decompress((self.tmp / "some" / "svg" / f"f{i:06d}.svg.gz").read_bytes()) for i in range(3)]
        want = [gzip.decompress((self.tmp / "all" / f"f{i:06d}.svg.gz").read_bytes()) for i in (70, 3, 70)]
        self.assertEqual(got, want)

    def test_board_composition(self):
        comp = engine.comp_id(self.doc) + "Board"
        ffpath.frames(self.doc, self.prog, 0, 0, self.tmp / "b" / "svg", comp, only=[0, 1])
        self.assertEqual(len(list((self.tmp / "b" / "svg").glob("*.gz"))), 2)
        with self.assertRaises(F.RmError) as e:
            ffpath.frames(self.doc, self.prog, 0, 0, self.tmp / "n" / "svg", "Nothing", only=[0])
        self.assertIn("no composition Nothing", e.exception.message)

    def test_camdata(self):
        ffpath.camdata(self.doc, self.tmp / "camera.json", self.key)
        d = json.loads((self.tmp / "camera.json").read_text())
        self.assertEqual((d["total"], d["frames"]), (self.doc["timeline"]["total"], []))    # the starter's shots are flat: no 3D frames

    def test_bundle_follows_the_converter(self):
        ffpath._STATE["bundles"] = {}
        with mock.patch.object(F, "_hash_files", lambda ps: "f" * 16):
            other = ffpath.bundle(self.doc, self.key)
        self.assertNotEqual(other.parent.name, self.prog.parent.name)
        ffpath._STATE["bundles"] = {}
        type(self).prog = ffpath.bundle(self.doc, self.key)                   # the older one was removed: make it again


if __name__ == "__main__":
    unittest.main()
