"""specs/086 FR-002, FR-003: an arm always ends at its hand and is never cut; two who join in one card do not jump on the
picture (2 px at most); a thing handed over never flies. And the transparent cards of tools/fframes/layers.py."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rmfake import RM, ROOT

sys.path.insert(0, str(ROOT / "tools" / "fframes"))
HAVE_NODE = bool(shutil.which("node")) and (RM / "node_modules").exists()


@unittest.skipUnless(HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class StageKitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, tmp, True)
        nm = RM / "node_modules"
        subprocess.run([str(nm / ".bin" / "esbuild"), str(Path(__file__).with_name("stagekit_harness.ts")), "--bundle", "--platform=node",
                        f"--outfile={tmp / 'k.cjs'}", "--log-level=error", "--jsx=automatic", f"--alias:react={nm / 'react'}", f"--alias:remotion={nm / 'remotion'}"], check=True)
        cls.got = json.loads(subprocess.run(["node", str(tmp / "k.cjs")], capture_output=True, text=True, check=True).stdout)

    def test_two_hundred_arms(self):
        self.assertEqual(200, len(self.got["arms"]))
        for a in self.got["arms"]:
            self.assertLess(a["miss"], .6, a)
            self.assertLess(a["start"], .1, a)
            self.assertLess(a["end"], 6.7, a)                     # the hand covers the end of the sleeve
            self.assertLessEqual(a["step"], a["bone"] + 1, a)
            self.assertEqual(a["stretched"], a["d"] / 2 + 2 > 62, a)

    def test_joining_and_leaving(self):
        j = {x["i"]: x for x in self.got["join"]}
        self.assertEqual([False, True, True, True, False], [j[i]["group"] for i in (29, 30, 31, 45, 46)])
        self.assertLessEqual(max(x.get("worst", 0) for x in j.values()), 2.0, j)

    def test_handed_over(self):
        self.assertEqual({"a", "b"}, set(self.got["give"]["by"]))
        self.assertLess(self.got["give"]["step"], .045, "metres in one frame")

    def test_lifted_off_the_table(self):
        g = self.got["lift"]
        self.assertLess(g["step"], .12, "metres in one frame, towards the owner")
        self.assertGreater(g["left"], .3, "the other hand stays on the table")
        self.assertGreater(g["right"][0], .6)
        self.assertLess(g["right"][1], .05, "the lifted hand is back at its owner")

    def test_a_dish_is_held_by_its_rim(self):
        d = self.got["dish"]
        for r, z in zip(d["rim"], d["z"]):
            self.assertAlmostEqual(.25, r, 3)
            self.assertAlmostEqual(.03, z, 3)
        self.assertLess(d["miss"], 1, "pixels between the hand and the rim")
        self.assertEqual(["plate", "under"], d["kinds"])


class LayersTest(unittest.TestCase):
    def test_split(self):
        import numpy as np
        import layers
        red, al = np.array([40, 60, 200.]), np.array([0, 128, 255.])
        b = np.stack([red * a / 255 for a in al])[None]
        w = np.stack([red * a / 255 + 255 - a for a in al])[None]
        got = layers.split(b.round().astype(np.uint8), w.round().astype(np.uint8))[0]
        self.assertEqual([0, 128, 255], [int(round(float(x), 0)) if abs(float(x) - y) > 1 else y for x, y in zip(got[:, 3], (0, 128, 255))])
        self.assertTrue(np.all(np.abs(got[1:, :3].astype(int) - red) <= 2))

    def test_draw_cuts_the_sheets(self):
        import cv2
        import numpy as np
        import ff
        import layers
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "s.svg").write_text("<g/>")

        def run(job, where):                                       # a sheet: the left half opaque blue, the right half empty
            raw = b""
            for bg in (0, 255):
                im = np.full((64, 96, 3), bg, np.uint8)
                im[:, :48] = (255, 0, 0)
                raw += im.tobytes()
            out = tmp / "win" / Path(job["clips"][0]["out"]).relative_to(tmp / "win")
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "96x64", "-r", "30", "-i", "-", "-c:v", "png", str(out)], input=raw, check=True)
        with mock.patch.multiple(ff, win_dir=lambda: tmp / "win", probe=lambda: None, to_win=str, fonts_dir=lambda: tmp, run_job=run):
            n = layers.draw([(tmp / "s.svg", [(tmp / "a.png", 0, 0, 32, 32), (tmp / "b.png", 60, 10, 30, 30)])], [96, 64])
        self.assertEqual(2, n)
        a, b = (cv2.imread(str(tmp / f"{x}.png"), cv2.IMREAD_UNCHANGED) for x in "ab")
        self.assertEqual((32, 32, 4), a.shape)
        self.assertEqual([255, 0, 0, 255], a[5, 5].tolist())
        self.assertEqual(0, int(b[:, :, 3].max()))
        self.assertEqual([], list((tmp / "win" / "jobs").iterdir()), "nothing is left on the Windows side")


if __name__ == "__main__":
    unittest.main()
