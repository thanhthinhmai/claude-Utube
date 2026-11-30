"""blocking.json (specs/043 T005): projection like films/move-demo/plan/proj.py, sides, angles, height, size, checks."""
import json
import math
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import blocking as bk  # noqa: E402
import anglesynth as syn  # noqa: E402


def ref_project(frm, look, lens, p):
    """The projection of films/move-demo/plan/proj.py, written out again."""
    f = lens / 36.0 * 1920
    fw = bk.norm(bk.sub(look, frm))
    rt = bk.norm(bk.cross3(fw, (0, 0, 1)))
    up = bk.cross3(rt, fw)
    d = bk.sub(p, frm)
    return (960 + f * bk.dot(d, rt) / bk.dot(d, fw), 540 - f * bk.dot(d, up) / bk.dot(d, fw))


class Geometry(unittest.TestCase):
    def test_projection_matches_proj_py(self):
        v = bk.View("k", (0.0, -1.2, 1.5), (0.0, 4.4, 1.1), 24)
        for p in [(0.5, 2.0, 0.0), (-1.0, 3.5, 1.3), (1.2, 1.0, 0.4)]:
            a, b = v.project(p), ref_project((0.0, -1.2, 1.5), (0.0, 4.4, 1.1), 24, p)
            self.assertAlmostEqual(a[0], b[0], delta=1)
            self.assertAlmostEqual(a[1], b[1], delta=1)
        self.assertIsNone(v.person((0.0, -3.0), 1.3))                 # behind the camera

    def test_sides_angle_height(self):
        b = bk.Blocking({"sets": {}, "scenes": [], "shots": {}}, [])
        line = ((-0.8, 2.6), (1.0, 0.0))
        self.assertEqual(b.side(bk.View.of("w", syn.VIEWS["wide"]), line), "B")
        self.assertEqual(b.side(bk.View.of("r", syn.VIEWS["reverse"]), line), "A")
        self.assertEqual(b.side(bk.View("on", (3.0, 2.65, 1.2), (0.0, 2.6, 1.0), 35), line), "on")
        a = bk.angle_between(bk.View.of("t", syn.VIEWS["two"]), bk.View.of("n", syn.VIEWS["two_near"]))
        self.assertLess(a, 30)
        self.assertGreater(bk.angle_between(bk.View.of("t", syn.VIEWS["two"]), bk.View.of("o", syn.VIEWS["ots_kid"])), 30)
        self.assertEqual(bk.View("e", (0, 0, 1.2), (0, 5, 1.0), 30).height, "eye")
        self.assertEqual(bk.View("h", (0, 0, 4.0), (0, 4, 1.0), 30).height, "high")
        self.assertEqual(bk.View("t", (0, 0, 8.0), (0, 1, 0.0), 30).height, "top")
        self.assertEqual(bk.View("l", (0, 0, 0.3), (0, 3, 1.5), 30).height, "low")

    def test_sizes_and_steps(self):
        self.assertEqual(bk.size_of_ratio(0.2), "huge")
        self.assertEqual(bk.size_of_ratio(0.6), "wide")
        self.assertEqual(bk.size_of_ratio(1.4), "med")
        self.assertEqual(bk.size_of_ratio(2.6), "cu")
        self.assertEqual(bk.size_of_ratio(5.0), "ecu")
        self.assertEqual(bk.size_step("wide", "med"), -1)
        self.assertIsNone(bk.size_step("wide", "insert"))


class Load(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="blocking."))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_measured_size_and_cast_override(self):
        d = syn.make(self.root, "f", [("S1", "wide", ["mom", "kid"]), ("S2", "ots_kid", ["mom", "kid"]),
                                      ("S3", "single_mom", ["mom"], {"cast": {"mom": {"face": [0, -1]}}})])
        b = bk.load(d)
        self.assertEqual(b.measured_size("S1"), "wide")
        self.assertEqual(b.measured_size("S2"), "med")
        self.assertEqual(b.measured_size("S3"), "cu")
        sc = b.scene_of["S3"]
        self.assertEqual(b.cast_at(sc, "S2")["mom"]["face"], [1, 0])
        self.assertEqual(b.cast_at(sc, "S3")["mom"]["face"], [0, -1])
        (self.root / "films" / "none").mkdir()
        self.assertIsNone(bk.load(self.root / "films" / "none"))

    def test_errors_name_the_shot(self):
        d = syn.make(self.root, "g", [("S1", "wide", ["mom", "kid"]), ("S2", "nope", ["mom"])])
        with self.assertRaises(bk.BlockingError) as e:
            bk.load(d)
        self.assertIn("S2", str(e.exception))
        doc = json.loads((d / "blocking.json").read_text())
        doc["shots"]["S2"] = {"view": "two", "frame": ["dad"]}
        (d / "blocking.json").write_text(json.dumps(doc))
        with self.assertRaises(bk.BlockingError) as e:
            bk.load(d)
        self.assertIn("dad", str(e.exception))
        doc["shots"]["S2"]["frame"] = ["mom"]
        doc["scenes"][0]["cast"]["mom"]["at"] = [9, 9]
        (d / "blocking.json").write_text(json.dumps(doc))
        with self.assertRaises(bk.BlockingError) as e:
            bk.load(d)
        self.assertIn("outside the floor", str(e.exception))


if __name__ == "__main__":
    unittest.main()
