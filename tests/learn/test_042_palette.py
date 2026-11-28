"""specs/042 US5 (T016): palette per shot, colour script, set colour by part."""
import json
import subprocess
import unittest

import numpy as np
from PIL import Image

from helpers import Project
from sl import palette, refset, strips


class Palette(unittest.TestCase):
    def test_oklab_round_trip(self):
        x = np.array([[1.0, 0.5, 0.0], [0.1, 0.2, 0.9], [0.5, 0.5, 0.5]])
        self.assertTrue(np.allclose(palette.oklab_to_srgb(palette.srgb_to_oklab(x)), x, atol=1e-3))
        self.assertAlmostEqual(float(palette.srgb_to_oklab(np.array([1.0, 1.0, 1.0]))[0]), 1.0, places=3)

    def test_warm_then_cool(self):
        p = Project()
        try:
            d = p.dir / "references" / "demo"
            (d / "videos").mkdir(parents=True)
            prof = d / "profile" / "v01"
            prof.mkdir(parents=True)
            v = d / "videos" / "v01.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xE08030:s=320x180:r=30:d=3",
                            "-f", "lavfi", "-i", "color=c=0x3060D0:s=320x180:r=30:d=3", "-filter_complex",
                            "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p", str(v)], check=True)
            data = refset.new_set("demo", "files", [])
            data["videos"] = [{"id": "v01", "file": "v01.mp4", "state": "measured", "fps": 30.0, "duration": 6.0}]
            refset.save("demo", data)
            (prof / "video.json").write_text(json.dumps({"fps": 30.0}))
            (prof / "shots.json").write_text(json.dumps({"video": "v01", "shots": [
                {"id": "S001", "t0": 0.0, "t1": 3.0}, {"id": "S002", "t0": 3.0, "t1": 6.0}]}))
            strips.strips_set("demo", log=lambda *_: None)
            col = palette.palette_set("demo", log=lambda *_: None)
            rows = json.loads((prof / "shots.json").read_text())["shots"]
            self.assertGreater(rows[0]["key"]["warm"], 0)
            self.assertLess(rows[1]["key"]["warm"], 0)
            top = palette.oklab_to_srgb(np.array(rows[0]["palette"][0][:3])) * 255
            self.assertLess(np.abs(top - [0xE0, 0x80, 0x30]).max(), 12)            # top colour matches the frames
            im = np.asarray(Image.open(prof / "color-script.jpg").convert("RGB"), np.float32)
            self.assertGreater(im[60, 200, 0], im[60, 200, 2])                       # left half warm
            self.assertGreater(im[60, 1400, 2], im[60, 1400, 0])                     # right half cool
            self.assertEqual([x["part"] for x in col["by_part"]], ["fifth2", "fifth4"])
            self.assertTrue((d / "profile" / "color.json").exists())
        finally:
            p.close()


if __name__ == "__main__":
    unittest.main()
