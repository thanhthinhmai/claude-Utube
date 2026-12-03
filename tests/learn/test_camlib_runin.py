"""specs/045 US2 (T032): camtrack.path_features measures start_speed, follow and residual_drift on synthetic curves,
and camlib.summary carries them per size."""
import math
import unittest

import numpy as np

import helpers  # noqa: F401  (puts tools/style-learn on the path)
from sl import camlib, camtrack

N = 120


def zoom_curve(fn, total=0.06):
    return [math.log(1 + total * fn(i / N)) for i in range(N + 1)]


class Features(unittest.TestCase):
    def test_start_speed(self):
        still = [[0.0, 0.0]] * (N + 1)
        runin = camtrack.path_features(zoom_curve(lambda s: 1 - (1 - s) ** 1.6), still)
        smooth = camtrack.path_features(zoom_curve(lambda s: s * s * (3 - 2 * s)), still)
        linear = camtrack.path_features(zoom_curve(lambda s: s), still)
        self.assertGreaterEqual(runin["start_speed"], camtrack.RUNIN_MIN)
        self.assertLess(smooth["start_speed"], 0.5)
        self.assertAlmostEqual(linear["start_speed"], 1.0, delta=0.05)

    def test_pan_start_speed_follow_and_float(self):
        flat = [0.0] * (N + 1)
        straight = [[i * 2.0, 0.0] for i in range(N + 1)]
        f = camtrack.path_features(flat, straight)
        self.assertFalse(f["follow"])
        self.assertAlmostEqual(f["start_speed"], 1.0, delta=0.05)
        self.assertLess(f["residual_drift"], 0.01)
        bent = [[i * 2.0, 60 * math.sin(math.pi * i / N)] for i in range(N + 1)]   # 60 px off the line
        self.assertTrue(camtrack.path_features(flat, bent)["follow"])
        rng = np.random.default_rng(3)
        shaky = [[x + 3 * math.sin(i / 4.0), y + 3 * math.cos(i / 5.0) + rng.normal(0, 0.3)] for i, (x, y) in enumerate(straight)]
        r = camtrack.path_features(flat, shaky)["residual_drift"]
        self.assertGreater(r, 0.1)                                # about 3 px RMS per axis → ~0.2 % of the width
        self.assertLess(r, 0.4)

    def test_short_shot(self):
        self.assertEqual(camtrack.path_features([0, 0, 0], [[0, 0]] * 3)["start_speed"], None)


class Summary(unittest.TestCase):
    def test_by_size(self):
        def row(i, ss, follow=False, res=0.1, move="push"):
            return {"id": f"v:S{i}", "size": "med", "reliable": True, "move": move, "dur": 3.0, "zoom_pct": 6.0,
                    "rate_pct_s": 2.0, "drift_px": [0, 0], "ease": [0.2, 0.5, 0.8], "parallax": False,
                    "start_speed": ss, "follow": follow, "residual_drift": res}
        rows = [row(1, 1.4), row(2, 0.2), row(3, 1.1, follow=True, res=0.3), row(4, None, move="static")]
        m = camlib.summary(rows)["by_size"]["med"]
        self.assertEqual(m["runin_share"], round(2 / 3, 3))
        self.assertEqual(m["follow_share"], 0.25)
        self.assertEqual(m["start_speed"][1], 1.1)
        self.assertEqual(m["residual_drift"][1], 0.1)


if __name__ == "__main__":
    unittest.main()
