"""specs/086 FR-007: a film of stage scenes measured next to its reference: sizes, heights, cuts, places."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from rmfake import F  # noqa: F401  (puts tools/ on the path)

import stagegrammar as G


def sc(place, dist, h=1.4, look=None, view="front"):
    fig = {"world": {"head": [0, 0, 1.4]}, "sc": 1, "view": view}
    return {"place": place, "rows": [{"cam": {"pos": [0, -dist, h], "look": look or [0, 0, 1.2], "lens": 36}, "figs": {"a": fig}}] * 60}


def doc(shots, n=60):
    return {"fps": 30, "film": {}, "timeline": {"segments": [{"shot": s, "a": i * n, "b": (i + 1) * n, "t0": 0, "t1": n} for i, s in enumerate(shots)]}}


class GrammarTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        p = self.root / "references" / "r" / "profile"
        p.mkdir(parents=True)
        r = lambda a, b: {"min": a, "max": b, "p50": (a + b) / 2}  # noqa: E731
        (p / "summary.json").write_text(json.dumps({"measured_seconds": 120, "videos_measured": 1, "by_orientation": {"landscape": {"shot_grammar": {
            "scale_med": r(.36, .42), "scale_wide": r(.3, .4), "scale_change_share": r(.5, .6), "angle_eye": r(.77, .91), "set_change_s_p50": r(2.0, 3.7)}}}}))
        (p / "craft-labels.json").write_text(json.dumps({"videos": {"v": {"labels": {f"S{i:03d}": {} for i in range(70)}}}}))

    def test_the_reference(self):
        r = G.reference("r", self.root)
        self.assertEqual({"med", "wide"}, set(r["size"]))
        self.assertAlmostEqual(31, r["size"]["med"][0])
        self.assertEqual((35, 35), r["cuts"])                     # from the labelled shots
        with self.assertRaises(FileNotFoundError):
            G.reference("none", self.root)

    def test_measures(self):
        got = {"S1": sc("a", 5), "S2": sc("a", 2), "S3": sc("b", 5, 4, [0, 0, .8])}
        m = G.measure(doc(["S1", "S2", "S3"]), got)
        self.assertEqual((3, 6.0, 20.0, 2), (m["shots"], m["seconds"], m["cuts"], m["places"]))
        self.assertEqual(3.0, m["place_s"])
        self.assertEqual(66.7, m["top"])
        self.assertIn("eye", m["angle"])
        self.assertIn("high", m["angle"])
        self.assertGreater(len(m["size"]), 1)

    def test_says_what_is_off_but_not_for_one_shot(self):
        ref = G.reference("r", self.root)
        base = {"shots": 40, "cuts": 35, "place_s": 2.5, "top": 20, "size": {"med": 40, "wide": 35}, "angle": {"eye": 85}}
        self.assertEqual([], G.compare(base, ref))
        off = G.compare({**base, "size": {"med": 80, "wide": 20}, "cuts": 18, "place_s": 9, "top": 60}, ref)
        self.assertEqual(5, len(off), off)
        self.assertEqual([], G.compare({**base, "shots": 4, "size": {"med": 50, "wide": 25}}, ref))


if __name__ == "__main__":
    unittest.main()
