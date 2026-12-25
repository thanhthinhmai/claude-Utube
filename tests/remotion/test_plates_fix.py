"""specs/085 US3: changing a background redraws only the part that holds its shots, also in a master joined from
approved parts, and every frame outside is the same."""
import json
import os
import unittest

import platefake as PF
import test_ffpath
from rmfake import F, frame_md5
from test_ffpath import fixer

import plates


class PlatesFixTest(unittest.TestCase):
    setUpBase, tearDownBase = test_ffpath.FFPathTest.setUp, test_ffpath.FFPathTest.tearDown
    run_jobs = staticmethod(test_ffpath.FFPathTest.run_jobs)
    set_renderer, doc, calls, say = (test_ffpath.FFPathTest.set_renderer, test_ffpath.FFPathTest.doc,
                                     test_ffpath.FFPathTest.calls, test_ffpath.FFPathTest.say)

    def setUp(self):
        self.setUpBase()
        self.set_renderer("fframes")
        self.views = PF.film(self.d)
        self.fake = self.tmp / "hrefs-fake.json"
        PF.hrefs(self.d, self.views, self.fake)
        os.environ["FF_FAKE_HREFS"] = str(self.fake)
        self.parts = fixer.parts

    def tearDown(self):
        fixer.parts = self.parts
        os.environ.pop("FF_FAKE_HREFS", None)
        self.tearDownBase()

    def size(self, n):
        fixer.parts = lambda doc, size=n: self.parts(doc, size)

    def outside(self, before, after, a, b):
        self.assertEqual(len(after), 90)
        self.assertEqual(before[:a] + before[b:], after[:a] + after[b:])

    def test_still_becomes_moving(self):
        self.size(30)
        fixer.render(self.doc(), log=self.say)
        old = frame_md5(F.raw(self.doc()))
        self.views["street_door"] = PF.view(self.d, "street/door", 30, "red", tag="b")
        plates.write(self.doc(), self.views)
        PF.hrefs(self.d, self.views, self.fake)
        os.environ["FF_FAKE_COLOR"] = "yellow"
        self.assertEqual(fixer.changed_shots(self.doc()), ["S1"])
        rec = fixer.render(self.doc(), log=self.say)                       # the next render draws only S1
        self.assertEqual((rec["drawn"], rec["exact"]), (["S1"], True))
        self.assertEqual(self.calls()[-1]["clips"], [[0, 29]])
        self.assertEqual(len(self.calls()[-1]["images"][0]), 30)
        new = frame_md5(F.raw(self.doc()))
        self.outside(old, new, 0, 30)
        self.assertNotEqual(old[5], new[5])

    def test_fix_after_a_master_from_parts(self):
        fixer.render_part(self.doc(), "P1", ["S1"], log=self.say)
        fixer.render_part(self.doc(), "P2", ["S2", "S3"], log=self.say)
        fixer.master_from_parts(self.doc(), ["P1", "P2"], log=self.say)
        old = frame_md5(F.raw(self.doc()))
        self.size(60)                                                       # parts(): [S1 S2][S3]; 60 is no key frame here
        os.environ["FF_FAKE_COLOR"] = "yellow"
        rec = fixer.fix(self.doc(), ["S3"], log=self.say)
        self.assertTrue(rec["exact"])                                       # copied, not encoded again
        self.assertEqual(self.calls()[-1]["clips"], [[30, 89]])
        self.outside(old, frame_md5(F.raw(self.doc())), 30, 90)
        rec = fixer.fix(self.doc(), ["S1"], log=self.say)
        self.assertTrue(rec["exact"])
        self.assertEqual(self.calls()[-1]["clips"], [[0, 29]])

    def test_edges_stay_when_they_are_key_frames(self):
        self.size(60)
        fixer.render(self.doc(), log=self.say)
        doc = self.doc()
        self.assertEqual(fixer._splice_plan(doc, F.raw(doc), F.ranges(doc, ["S3"])), fixer.parts(doc))


if __name__ == "__main__":
    unittest.main()
