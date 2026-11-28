"""specs/042 US6 (T017): two cut detectors, one-sided cuts reviewed, the owner's decision kept."""
import json
import os
import subprocess
import unittest

from helpers import Project
from sl import cuts2, refset, shots


class Merge(unittest.TestCase):
    def test_rule(self):
        keep, rows = cuts2.merge([2.0, 5.0], [(2.1, 0.9), (8.0, 0.7)])
        self.assertEqual(keep, [2.0, 8.0])                       # agreed + model-only; scene-only (5.0) dropped
        self.assertEqual([(r["t"], r["by"], r["decision"]) for r in rows], [(5.0, "scene", "drop"), (8.0, "model", "keep")])
        keep, rows = cuts2.merge([2.0, 5.0], [(2.1, 0.9)], {"5.0": "keep"})
        self.assertEqual(keep, [2.0, 5.0])
        self.assertEqual(rows[0]["source"], "owner")


class Shots(unittest.TestCase):
    def test_shots_with_second_detector(self):
        p = Project()
        old = {k: os.environ.get(k) for k in ("STUDIO_CUTS2", "STUDIO_CUTS2_FAKE")}
        try:
            d = p.dir / "references" / "demo"
            (d / "videos").mkdir(parents=True)
            prof = d / "profile" / "v01"
            prof.mkdir(parents=True)
            # red 0–3 s, hard cut to blue 3–6 s, white text box pops on 4.5 s (scene score sees it), dissolve to green
            v = d / "videos" / "v01.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x180:r=30:d=3",
                            "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=30:d=4", "-f", "lavfi",
                            "-i", "color=c=green:s=320x180:r=30:d=3", "-filter_complex",
                            "[1]drawbox=x=40:y=40:w=240:h=100:color=white:t=fill:enable='gte(t,1.5)'[b];"
                            "[b][2]xfade=transition=fade:duration=1:offset=3[bg];[0][bg]concat=n=2:v=1",
                            "-pix_fmt", "yuv420p", str(v)], check=True)
            data = refset.new_set("demo", "files", [])
            data["videos"] = [{"id": "v01", "file": "v01.mp4", "state": "measured", "fps": 30.0, "duration": 9.0}]
            refset.save("demo", data)
            (prof / "video.json").write_text(json.dumps({"fps": 30.0, "segments": [[0, 9.0]]}))
            fake = p.dir / "cuts.json"
            fake.write_text(json.dumps({"v01.mp4": [3.0, 6.5]}))           # the model: hard cut + dissolve middle
            os.environ.pop("STUDIO_CUTS2", None)
            os.environ["STUDIO_CUTS2_FAKE"] = str(fake)
            out = shots.video_shots("demo", data["videos"][0], log=lambda *_: None)
            cuts = [r["t0"] for r in out["shots"][1:]]
            self.assertTrue(any(abs(c - 3.0) < 0.2 for c in cuts))         # hard cut
            self.assertTrue(any(abs(c - 6.5) < 0.2 for c in cuts))         # dissolve
            self.assertFalse(any(abs(c - 4.5) < 0.2 for c in cuts))        # the text box is not a cut
            rev = json.loads((prof / "cut-review.json").read_text())
            self.assertTrue(any(r["by"] == "scene" and abs(r["t"] - 4.5) < 0.2 for r in rev["cuts"]))
            self.assertTrue((prof / rev["sheets"][0]).exists())
        finally:
            for k, val in old.items():
                os.environ.pop(k, None) if val is None else os.environ.__setitem__(k, val)
            p.close()


if __name__ == "__main__":
    unittest.main()
