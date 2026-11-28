"""specs/042 US3 (T011): the depth measure separates flat and deep frames. STUDIO_DEPTH_FAKE=1 reads brightness as
inverse depth (bright = near), so synthetic frames stand in for the model."""
import os
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from filmcheck import depthmeasure as dm  # noqa: E402

W, H = 640, 360


def figure(a, v=230):
    a[120:330, 280:360] = v                                   # a figure in the middle
    return a


def flat(back=40):
    """One backdrop right behind a figure."""
    return Image.fromarray(figure(np.full((H, W), back, np.uint8))).convert("RGB")


def deep(k=0):
    """A floor and walls going away (smooth ramp), seat backs in front, a figure."""
    y = np.linspace(20 + 3 * k, 170, H)[:, None]
    x = 30 * np.abs(np.linspace(-1, 1, W))[None, :]
    a = np.clip(y + x, 0, 255).astype(np.uint8)
    a = figure(a, 200)
    a[300:, :] = 250                                          # foreground seats
    return Image.fromarray(a).convert("RGB")


class DepthMeasure(unittest.TestCase):
    def setUp(self):
        self.old = os.environ.get("STUDIO_DEPTH_FAKE")
        os.environ["STUDIO_DEPTH_FAKE"] = "1"

    def tearDown(self):
        os.environ.pop("STUDIO_DEPTH_FAKE", None) if self.old is None else os.environ.__setitem__("STUDIO_DEPTH_FAKE", self.old)

    def test_flat_vs_deep(self):
        f, d = dm.measure([flat()]), dm.measure([deep()])
        self.assertLess(f["spread"], d["spread"])
        self.assertGreater(f["flat"], d["flat"])
        self.assertLess(f["ramp"], d["ramp"])
        self.assertGreater(d["fg"], 0)

    def test_ten_pairs(self):
        """SC-004: ≥ 9 of 10 flat/deep pairs come out in the right order."""
        ok = 0
        for k in range(10):
            f, d = dm.measure([flat(30 + 5 * k)]), dm.measure([deep(k)])
            ok += f["spread"] < d["spread"] and f["flat"] > d["flat"]
        self.assertGreaterEqual(ok, 9)

    def test_median_and_keys(self):
        m = dm.measure([flat(), deep(), deep(1)])
        self.assertEqual(m["frames"], 3)
        self.assertEqual(set(m) - {"frames"}, set(dm.KEYS))
        self.assertEqual(dm.measure([]), {})

    def test_uniform(self):
        m = dm.measure([Image.new("RGB", (W, H), (90, 90, 90))])
        self.assertEqual((m["layers"], m["spread"], m["flat"]), (1, 0.0, 1.0))

    def test_missing_model(self):
        os.environ.pop("STUDIO_DEPTH_FAKE")
        old, dm.MODEL = dm.MODEL, Path("/nonexistent/model.onnx")
        dm._sess = None
        try:
            self.assertFalse(dm.available())
            with self.assertRaises(dm.DepthMissing):
                dm.depth_map(flat())
        finally:
            dm.MODEL = old
            dm._sess = None


if __name__ == "__main__":
    unittest.main()
