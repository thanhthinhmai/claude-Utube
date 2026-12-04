"""specs/053: qc frames the browser handed back blank or black are drawn again in a new browser; a frame drawn the same
way twice is the shot's real picture. The drawing is a fake (PIL images), no Chrome."""
import random
import shutil
import tempfile
import unittest
from pathlib import Path

import rmfake  # noqa: F401  (paths)
import blankcheck as B

from PIL import Image, ImageDraw


def blank(p, seed=1):                       # the episode ground + grain, no shot
    rnd = random.Random(seed)
    im = Image.new("RGB", (96, 54), (28, 31, 36))
    px = im.load()
    for _ in range(300):
        x, y = rnd.randrange(96), rnd.randrange(54)
        c = 28 + rnd.randrange(-6, 7)
        px[x, y] = (c, c + 3, c + 8)
    im.save(p, quality=95)


def black(p, seed=0):
    Image.new("RGB", (96, 54), (0, 0, 0)).save(p, quality=95)


def good(p, seed=0):                        # a drawn shot: ground, figure, bright detail
    im = Image.new("RGB", (96, 54), (40, 60, 90))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 10, 50, 50], fill=(230, 120, 60))
    d.ellipse([60, 8, 80, 28], fill=(250, 245, 230))
    im.save(p, quality=95)


def dark(p, seed=0):                        # a shot that really is dark and flat
    im = Image.new("RGB", (96, 54), (18, 18, 20))
    ImageDraw.Draw(im).rectangle([30, 20, 60, 40], fill=(40, 40, 44))
    im.save(p, quality=95)


class Painter:
    """draw(rows): paints each requested file with the next picture planned for that frame; counts calls."""
    def __init__(self, plan):
        self.plan, self.calls, self.seen = plan, 0, {}

    def first(self, rows):
        for frame, out in rows:
            self.plan[frame][0](out)

    def __call__(self, rows):
        self.calls += 1
        for frame, out in rows:
            k = self.seen.get(frame, 0) + 1
            self.seen[frame] = k
            paint = self.plan[frame][min(k, len(self.plan[frame]) - 1)]
            paint(out, seed=k + 7)


class Redraw(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def rows(self, n):
        return [(i, str(self.tmp / f"S{i}.jpg")) for i in range(1, n + 1)]

    def test_thresholds_on_the_pictures(self):
        p = self.tmp / "x.jpg"
        for paint, sus in ((good, False), (blank, True), (black, True), (dark, True)):
            paint(p)
            self.assertEqual(B.suspect(p), sus, paint.__name__)

    def test_good_frames_draw_nothing_again(self):
        rows = self.rows(4)
        pt = Painter({i: [good] for i in range(1, 5)})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 0)
        self.assertEqual(r, {"redrawn": [], "still_blank": []})

    def test_one_blank_first_draw_is_recovered(self):
        rows = self.rows(4)
        pt = Painter({1: [good], 2: [good], 3: [blank, good], 4: [good]})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 1)
        self.assertEqual(r["redrawn"], [rows[2][1]])
        self.assertEqual(r["still_blank"], [])
        self.assertFalse(B.suspect(rows[2][1]))
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), [f"S{i}.jpg" for i in range(1, 5)])  # no try files left

    def test_black_from_a_frame_on_is_redrawn_in_one_browser(self):
        rows = self.rows(6)
        pt = Painter({i: ([good] if i < 3 else [black, good]) for i in range(1, 7)})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 1)                       # one new browser for all of them
        self.assertEqual(len(r["redrawn"]), 4)
        self.assertEqual(r["still_blank"], [])
        self.assertTrue(all(not B.suspect(o) for _, o in rows))

    def test_a_really_dark_shot_is_kept_after_one_redraw(self):
        rows = self.rows(2)
        pt = Painter({1: [good], 2: [dark, dark]})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 1)
        self.assertEqual(r["still_blank"], [])
        self.assertTrue(B.suspect(rows[1][1]))              # still dark: the normal dark/flat rules report it

    def test_the_same_blank_twice_is_kept(self):
        rows = self.rows(1)
        pt = Painter({1: [blank, blank]})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 1)
        self.assertEqual(r["still_blank"], [])

    def test_drawings_that_differ_but_stay_blank_are_reported(self):
        rows = self.rows(1)
        pt = Painter({1: [black, blank, black]})
        pt.first(rows)
        r = B.redraw(rows, pt)
        self.assertEqual(pt.calls, 2)                       # 3 draws in all
        self.assertEqual(r["still_blank"], [rows[0][1]])
        self.assertGreater(B.luma(rows[0][1])[1], 3)        # the blank (more content than black) is kept


if __name__ == "__main__":
    unittest.main()


class QcLine(unittest.TestCase):
    """T005: qc shots prints the redraw counts from the frames result and measures the kept drawings."""
    def setUp(self):
        from test_qc_incremental import SHOTS, Fakes
        from filmcheck import labeler, rmfilm, shotcheck, tiers
        self.m = (labeler, rmfilm, shotcheck, tiers)
        self.tmp = Path(tempfile.mkdtemp(prefix="qcblank-"))
        self.d = rmfake.make_film(self.tmp, shots=SHOTS)
        self.fk = Fakes(self.d)
        self.saved = (rmfilm.frames, shotcheck._node, labeler.label, labeler.vanish_hints, shotcheck.focus.measure)

        def frames(d, job):
            res = self.fk.frames(d, job)
            res.update(redrawn=["S3", "S4"], still_blank=["S4"])
            return res
        rmfilm.frames = frames
        shotcheck._node = self.fk.node
        labeler.label = self.fk.label
        labeler.vanish_hints = lambda files: {}
        shotcheck.focus.measure = lambda p: {"focused_share": 0.5, "sharpest": 1.0}
        tiers._FP_CACHE.clear()

    def tearDown(self):
        labeler, rmfilm, shotcheck, _ = self.m
        rmfilm.frames, shotcheck._node, labeler.label, labeler.vanish_hints, shotcheck.focus.measure = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_prints_the_counts(self):
        lines = []
        res = self.m[2].run(self.d, None, say=lines.append)
        self.assertIn("  redrawn 2 blank frame(s) in a new browser: S3, S4", lines)
        self.assertIn("  ! still blank after 3 draws (look at them): S4", lines)
        self.assertFalse([i for i in res["issues"] if i["severity"] == "block"])
