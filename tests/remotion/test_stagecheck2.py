"""specs/092 FR-011: every fault of specs/086 is found, and every clean scene is clean, when the cast is that of engine/stage2;
and the fingers have a rule of their own. Needs node (sh bin/studio deps remotion)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from test_stagecheck import HAVE_NODE, run                    # first: it puts the tools on the path

import stagefaults as X
import stagecheck

FAULTS = {**X.FAULTS, **X.FINGERS}


@unittest.skipUnless(HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class Faults2Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.wrong, cls.right = run("wrong", cls.tmp, "stage2"), run("right", cls.tmp, "stage2")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_finds_every_fault(self):
        for k, (rule, *_) in FAULTS.items():
            with self.subTest(fault=k, rule=rule):
                self.assertIn(rule, {i["rule"] for i in self.wrong[k] if i["severity"] == "block"}, [i["what"] for i in self.wrong[k]])

    def test_clean_scenes_are_clean(self):
        for k in FAULTS:
            with self.subTest(scene=k):
                self.assertEqual([], [f"{i['rule']}: {i['what']}" for i in self.right[k] if i["severity"] == "block"])

    def test_all_fingers_in_one_frame_is_a_stamp(self):
        def row(i, k):
            return {"i": i, "figs": {"a": {"fingers": {s: [[k * 20, 0]] * 4 for s in "LR"}}}}
        for ks, n in (((0, 0, .2, .4), 1), ((0, 0, 0, 0), 0)):
            seen = stagecheck.Seen("S1", 25, 0)
            stagecheck._together([row(i, k) for i, k in enumerate(ks)], seen)
            self.assertEqual(n, len({i["rule"] for i in seen.issues(3)}), ks)


if __name__ == "__main__":
    unittest.main()
