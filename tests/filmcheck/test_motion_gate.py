"""specs/045 US4 (T021): the Animatic is not sent for review while the draft fails or is older than its measure,
unless the user waived it; tier 4 blocks a gated AE film, never a page, Remotion or old AE film."""
import json
import os
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import animatic, motionmeter as mm, tiers  # noqa: E402
import test_camsuggest as ts  # noqa: E402
from test_board import whatif  # noqa: E402

PASS = [6.0] * 300
FAIL = [6.0] * 270 + [0.0] * 30


class Gate(ts.Base):
    def setUp(self):
        super().setUp()
        os.environ.pop("STUDIO_JOB", None)
        self.d = ts.make_film(self.root, plan=ts.PLAN)
        whatif(self.d)
        (self.d / "animatic").mkdir(exist_ok=True)
        self.mp4 = self.d / "animatic" / "draft.mp4"
        self.mp4.write_bytes(b"draft")
        self.deltas = FAIL
        self._fd, self._fs, self._lo = mm.frame_deltas, mm.film_shots, mm.loudness
        mm.loudness = lambda p: {"lufs": -14.2, "peak": -1.5}
        mm.frame_deltas = lambda p, fps=30: list(self.deltas)
        mm.film_shots = lambda film: [{"id": f"S{i + 1}", "t0": i, "t1": i + 1} for i in range(10)]

    def tearDown(self):
        mm.frame_deltas, mm.film_shots, mm.loudness = self._fd, self._fs, self._lo
        super().tearDown()

    def test_animatic_blocked_until_it_passes(self):
        self.assertTrue(mm.blocks(self.d))
        self.assertIn("not measured", mm.animatic_problems(self.d)[0])
        r = mm.animatic_measure(self.d)
        self.assertFalse(r["pass"])
        why = mm.animatic_problems(self.d)
        self.assertIn("weak shots: S10", why[0])
        self.assertTrue(any("motion" in w for w in animatic.problems(self.d)))
        self.deltas = PASS
        mm.animatic_measure(self.d)
        self.assertEqual(mm.animatic_problems(self.d), [])

    def test_older_than_the_draft(self):
        self.deltas = PASS
        mm.animatic_measure(self.d)
        os.utime(self.mp4, (1, 1))
        self.assertTrue(mm.animatic_result(self.d)["stale"])
        self.assertIn("older draft", mm.animatic_problems(self.d)[0])

    def test_waiver_lets_it_through(self):
        mm.animatic_measure(self.d)
        tiers.add_exception(self.d, "*", "motion", "a slow film on purpose")
        self.assertEqual(mm.animatic_problems(self.d), [])
        g, p, w = mm.tier4(self.d, self.mp4)
        self.assertEqual(p, [])
        self.assertIn("waived", w[0]["text"])

    def test_loudness_is_the_fifth_number_on_the_master_only(self):
        self.deltas = PASS
        mm.loudness = lambda p: {"lufs": -18.0, "peak": -3.0}
        self.assertTrue(mm.animatic_measure(self.d)["pass"])     # the draft is not mixed: loudness not asked
        g, p, w = mm.tier4(self.d, self.mp4)
        self.assertIn("loudness", g["failed"])
        mm.loudness = lambda p: {"lufs": -14.0, "peak": -0.5}     # too hot a peak
        self.assertIn("loudness", mm.tier4(self.d, self.mp4)[0]["failed"])
        mm.loudness = lambda p: {"lufs": -14.4, "peak": -1.39}    # draw-real v2
        self.assertTrue(mm.tier4(self.d, self.mp4)[0]["pass"])

    def test_tier4_blocks_gated_ae_only(self):
        g, p, w = mm.tier4(self.d, self.mp4)
        self.assertTrue(g["gate"])
        self.assertEqual(len(p), 1)
        self.assertIn("weak 1/10", p[0])
        whatif(self.d, on=False)                  # an old AE film: the Board point is off → reference only
        self.assertFalse(mm.blocks(self.d))
        g, p, w = mm.tier4(self.d, self.mp4)
        self.assertEqual(p, [])
        self.assertIn("reference only", w[0]["text"])
        doc = json.loads((self.d / "film.json").read_text())
        doc["engine"] = "remotion"
        (self.d / "film.json").write_text(json.dumps(doc))
        self.assertFalse(mm.blocks(self.d))
        self.assertEqual(mm.animatic_problems(self.d), [])


if __name__ == "__main__":
    unittest.main()
