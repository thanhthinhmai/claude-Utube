"""specs/082 T023: remotion ffcompare with fake Remotion stills and the fake studio-ff (no Chrome, GPU or Node)."""
import json
import os
import subprocess
import unittest
from pathlib import Path

import test_ffpath as T
from rmfake import F, engine

import ffcompare  # noqa: E402


def mean_ssim(a, b, blur=False):
    """Flat test images: 1.0 when the two have the same mean colour, else 0.5 (SSIM itself is unstable on flat ones)."""
    m = [subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24",
                         "-"], capture_output=True).stdout[:3] for p in (a, b)]
    return 1.0 if all(abs(x - y) < 30 for x, y in zip(*m)) else 0.5


def fake_stills(doc, jobs, br=None, on_line=None, comp=None):
    for j in jobs:
        assert j["kind"] == "still"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=320x180", "-frames:v", "1",
                        j["out"]], check=True)
    return [{"done": j["out"], "frames": 1} for j in jobs]


class FFCompareTest(T.FFPathTest):
    def setUp(self):
        super().setUp()
        self.set_renderer("fframes")
        self.old_rm, self.old_ssim = ffcompare.REMOTION, ffcompare.ssim
        ffcompare.ssim = mean_ssim
        ffcompare.REMOTION = {"browser": "", "gl": None, "renderer": "fake"}

    def tearDown(self):
        ffcompare.REMOTION, ffcompare.ssim = self.old_rm, self.old_ssim
        super().tearDown()

    def run_jobs(self, doc, jobs, br=None, on_line=None, comp=None):
        if jobs and jobs[0]["kind"] == "still":
            return fake_stills(doc, jobs, br, on_line, comp)
        return T.FFPathTest.run_jobs(doc, jobs, br, on_line, comp)

    def setUpRun(self):
        engine.run = self.run_jobs

    def test_compare_report_and_sheet(self):
        self.setUpRun()
        rep = ffcompare.compare(self.doc(), n=3, log=self.say)
        d = F.out_dir(self.doc()) / "ffcompare"
        self.assertTrue((d / "sheet.jpg").is_file())
        saved = json.loads((d / "report.json").read_text())
        self.assertEqual(len(saved["frames"]), 3)
        self.assertEqual([r["shot"] for r in saved["frames"]], ["S1", "S2", "S3"])
        for k in ("min", "median", "bar", "gpu", "remotion_s", "fframes_s", "pass"):
            self.assertIn(k, saved)
        self.assertTrue(rep["pass"], rep)                     # red against red
        self.assertEqual(saved["gpu"], "Fake GPU")
        self.assertFalse((self.win / "lock").exists())

    def test_compare_fails_below_bar(self):
        self.setUpRun()
        os.environ["FF_FAKE_COLOR"] = "blue"
        rep = ffcompare.compare(self.doc(), at=[10, 45], log=self.say)
        self.assertFalse(rep["pass"])
        self.assertTrue(any("below 0.97" in m for m in self.says))

    def test_bar(self):
        self.assertFalse(ffcompare.passes([0.969, 0.99, 0.99]))
        self.assertFalse(ffcompare.passes([0.97, 0.979, 0.979]))
        self.assertTrue(ffcompare.passes([0.97, 0.98, 0.99]))
        self.assertFalse(ffcompare.passes([]))

    def test_bench(self):
        engine.run = lambda doc, jobs, br=None, on_line=None, comp=None: T.fake_run(doc, jobs, br, on_line) \
            if br and br.get("path") != "fframes" else T.FFPathTest.run_jobs(doc, jobs, br, on_line, comp)
        rep = ffcompare.bench(self.doc(), 0, 59, log=self.say)
        self.assertEqual(rep["frames"], 60)
        self.assertIn("ratio", rep)
        self.assertTrue(any("faster" in m for m in self.says))
        self.assertFalse(F.raw(self.doc()).is_file())          # nothing of the film's renders


# the inherited fast-path tests run in test_ffpath.py, not again here
for name in [n for n in dir(T.FFPathTest) if n.startswith("test_")]:
    setattr(FFCompareTest, name, None) if not hasattr(FFCompareTest, name) or name in T.FFPathTest.__dict__ else None

if __name__ == "__main__":
    unittest.main()
