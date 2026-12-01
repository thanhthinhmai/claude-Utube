"""specs/045 US4 (T027): learn motion measures each reference video like the motion gate and copies a summary into
the style for comparison only."""
import json
import subprocess
import unittest

from helpers import Project
from sl import motiongate as motion, refset


class LearnMotion(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        d = self.p.dir / "references" / "mset"
        (d / "videos").mkdir(parents=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=4",
                        "-pix_fmt", "yuv420p", str(d / "videos" / "v01.mp4")], check=True)
        refset.write_json(d / "set.json", {"videos": [{"id": "v01", "file": "v01.mp4"}, {"id": "v02", "file": "v02.mp4"}]})
        refset.write_json(d / "profile" / "v01" / "shots.json",
                          {"shots": [{"id": "s1", "t0": 0, "t1": 2}, {"id": "s2", "t0": 2, "t1": 4}]})
        (self.p.dir / "my-styles" / "mstyle").mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.p.close()

    def test_set_and_style(self):
        doc = motion.motion_set("mset", log=lambda x: None)
        self.assertEqual(list(doc["videos"]), ["v01"])          # v02 has no shot list: skipped
        v = doc["videos"]["v01"]
        self.assertEqual(v["shots"], 2)
        self.assertGreater(v["mean"], 0)
        self.assertEqual(doc["thresholds"]["mean_gt"], 4.0)     # the user's rule, never the style's numbers
        p = motion.write_style("mset", self.p.dir / "my-styles" / "mstyle")
        s = json.loads(p.read_text())
        self.assertEqual((s["from_set"], s["videos"]), ("mset", 1))
        self.assertIn("comparison only", s["note"])


if __name__ == "__main__":
    unittest.main()
