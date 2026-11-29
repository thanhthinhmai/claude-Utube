"""specs/042 US1: whole-video measuring (T003, T005)."""
import json
import tarfile
import unittest

from helpers import Project
from sl import probe, refset


class Whole(unittest.TestCase):
    def test_segments_whole(self):
        self.assertEqual(probe.segments(711.2, 0), [[0.0, 711.2]])
        self.assertEqual(len(probe.segments(711.2, 180)), 5)          # old sets keep their sample

    def test_arg_and_default(self):
        self.assertEqual(refset.max_seconds_arg("whole"), 0)
        self.assertEqual(refset.max_seconds_arg("120"), 120)
        with self.assertRaises(ValueError):
            refset.max_seconds_arg("lots")
        p = Project()
        try:
            self.assertEqual(refset.new_set("demo", "files", [])["max_seconds"], 0)
            with self.assertRaises(refset.UsageError):
                refset.new_set("demo", "files", [], 10)
        finally:
            p.close()

    def test_go_whole(self):
        p = Project()
        try:
            d = p.dir / "references" / "demo"
            (d / "videos").mkdir(parents=True)
            (d / "profile" / "v01").mkdir(parents=True)
            (d / "profile" / "v01" / "video.json").write_text("{}")
            (d / "videos" / "v01.mp4").write_bytes(b"x")
            data = refset.new_set("demo", "files", [], 180)
            data["videos"] = [{"id": "v01", "file": "v01.mp4", "state": "transcribed", "segments": [[0, 60]]}]
            refset.save("demo", data)
            bak = refset.go_whole("demo", log=lambda *_: None)
            self.assertIn("profile/v01/video.json", tarfile.open(bak).getnames())
            s = json.loads((d / "set.json").read_text())
            self.assertEqual(s["max_seconds"], 0)
            self.assertEqual(s["videos"][0]["state"], "fetched")
            self.assertNotIn("segments", s["videos"][0])
            (d / "videos" / "v01.mp4").unlink()
            with self.assertRaises(refset.StepError):
                refset.go_whole("demo", log=lambda *_: None)
        finally:
            p.close()


if __name__ == "__main__":
    unittest.main()
