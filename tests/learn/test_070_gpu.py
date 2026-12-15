"""specs/070: the learning steps on the GPU give the CPU's numbers. The batched path is run with torch on the CPU
here (same code, no GPU needed); the GPU itself was checked on a real 19-minute reference (research.md)."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import helpers  # noqa: F401  (sys.path)
from helpers import Project
from sl import camlib, color, cuts2, measure, motion, refset

try:
    import torch
except ImportError:
    torch = None


def frames(n=40, h=90, w=320, seed=3):
    """A textured picture panning right then down, with a flat frame in the middle (dark/bright stats)."""
    rng = np.random.default_rng(seed)
    big = (rng.random((h + 40, w + 40, 3)) * 255).astype(np.uint8)
    big = np.asarray(np.cumsum(big, 1) % 256, np.uint8)
    out = []
    for k in range(n):
        x, y = min(k, 20), max(0, k - 20)
        out.append(np.ascontiguousarray(big[y:y + h, x:x + w]))
    out[n // 2] = np.full((h, w, 3), 250, np.uint8)
    return out


@unittest.skipIf(torch is None, "torch not installed")
class Batch(unittest.TestCase):
    def test_same_numbers_as_the_cpu_path(self):
        from sl.gpustats import Batcher
        fr = frames()
        h, w = fr[0].shape[:2]
        win = motion.window((h, w))
        b = Batcher(h, w, dev="cpu", batch=7)              # batches that do not divide the frame count
        firsts = [k in (0, 25) for k in range(len(fr))]    # a second segment starts at frame 25
        got = []
        for f, first in zip(fr, firsts):
            got += b.add(f, first)
        got += b.flush()
        self.assertEqual(len(got), len(fr))
        prev = None
        for k, (f, g) in enumerate(zip(fr, got)):
            np.testing.assert_allclose(g["stats"], color.frame_stats(f), atol=2e-5)
            np.testing.assert_allclose(g["hist"], motion.hist(f), atol=1e-7)
            np.testing.assert_allclose(g["thumb"], motion.thumb(f), atol=1e-3)
            F = motion.spectrum(motion.gray(f), win)
            if firsts[k]:
                self.assertEqual(g["shift"], (0.0, 0.0, None))
            else:
                dx, dy, peak = motion.shift(prev, F, (h, w))
                self.assertAlmostEqual(g["shift"][0], dx, places=4)
                self.assertAlmostEqual(g["shift"][1], dy, places=4)
                self.assertAlmostEqual(g["shift"][2], peak, places=5)
            prev = F

    def test_measure_rows_match(self):
        d = Path(tempfile.mkdtemp(prefix="m070."))
        try:
            v = d / "v.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:d=3",
                            "-f", "lavfi", "-i", "sine=d=3", "-shortest", "-pix_fmt", "yuv420p", str(v)], check=True)
            with mock.patch.dict(os.environ, {"STUDIO_MEASURE_GPU": "0"}):
                cpu = measure.analyze(v, max_seconds=180)
            from sl import gpustats
            real = gpustats.Batcher
            with mock.patch.dict(os.environ, {"STUDIO_MEASURE_GPU": "1"}), \
                    mock.patch("sl.device.torch_device", return_value="cuda"), \
                    mock.patch.object(gpustats, "Batcher", lambda h, w: real(h, w, dev="cpu", batch=16)):
                gpu = measure.analyze(v, max_seconds=180)
            self.assertEqual(len(cpu["rows"]), len(gpu["rows"]))
            for a, b in zip(cpu["rows"], gpu["rows"]):
                for k in measure.COLS:
                    self.assertAlmostEqual(a[k], b[k], delta=1.1e-4, msg=f"{k} frame {a['i']}")
            for k in ("cuts", "flashes", "shot_len", "still_ratio", "motion_720"):
                self.assertEqual(cpu["profile"][k], gpu["profile"][k], k)
        finally:
            shutil.rmtree(d, ignore_errors=True)


@unittest.skipIf(torch is None, "torch not installed")
class Cuts2Device(unittest.TestCase):
    def test_frames_go_to_the_model_device(self):
        seen = {}

        class Model:
            def parameters(self):
                yield torch.zeros(1, device="meta")

            def predict_frames(self, x, quiet=True):
                seen["dev"] = x.device.type
                return torch.zeros(len(x)), None

        with mock.patch.object(cuts2, "_model", Model()), \
                mock.patch.object(cuts2, "_frames", return_value=np.zeros((5, cuts2.TH, cuts2.TW, 3), np.uint8)), \
                mock.patch.dict(os.environ, {"STUDIO_CUTS2_FAKE": ""}):
            cuts2.model_cuts(Path("x.mp4"), [(0, 1)], 30)
        self.assertEqual(seen["dev"], "meta")


class CameraWithoutShots(unittest.TestCase):
    def test_reported_not_silent(self):
        p = Project()
        try:
            d = p.dir / "references" / "noshots"
            (d / "videos").mkdir(parents=True)
            refset.write_json(d / "set.json", {"schema": refset.SCHEMA, "set": "noshots",
                                               "videos": [{"id": "v01", "file": "v01.mp4"}]})
            tot = camlib.camera_set("noshots", log=lambda *_: None)
            self.assertEqual(tot["no_shots"], ["v01"])
            r = subprocess.run([sys.executable, str(helpers.REPO / "tools" / "style-learn" / "learn.py"), "camera", "noshots"], capture_output=True,
                               text=True, env={**os.environ, "STUDIO_ROOT": str(p.dir)})
            self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
            self.assertIn("run learn shots noshots first", r.stderr)
        finally:
            p.close()


if __name__ == "__main__":
    unittest.main()
