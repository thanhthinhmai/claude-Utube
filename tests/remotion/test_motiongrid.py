"""specs/050 US3: motiongrid decodes the video once and gives the same frames as the old one-ffmpeg-per-frame way."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "remotion" / "wi"))

import motiongrid as M  # noqa: E402
from PIL import Image, ImageChops, ImageStat  # noqa: E402


def old_frame(video, f):
    """The way before specs/050 (reference): one ffmpeg per frame, select by number."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-vf', f'select=eq(n\\,{f}),scale={M.W}:{M.H}', '-vframes', '1',
                          '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True, check=True).stdout
    return Image.open(BytesIO(raw)).convert('RGB')


def diff(a, b):
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


class MotionGridTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="mgtest-"))
        cls.video = str(cls.tmp / "v.mp4")
        # 300 frames, each frame a different picture (a moving bar and a gradient that changes with n)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=10",
                        "-c:v", "libx264", "-g", "60", "-pix_fmt", "yuv420p", cls.video], check=True)
        cls.tl = {"shots": [{"id": "S1"}, {"id": "S2"}, {"id": "S3"}],
                  "segments": [{"shot": "S1", "a": 0, "b": 90}, {"shot": "S2", "a": 90, "b": 200},
                               {"shot": "S3", "a": 200, "b": 300}]}

    def test_spans(self):
        self.assertEqual(M.spans([0, 2, 4, 30, 32, 33]), [(0, 4, 2), (30, 32, 2), (33, 33, 1)])
        self.assertEqual(M.spans([5]), [(5, 5, 1)])
        self.assertEqual(M.spans([7, 1, 1, 4]), [(1, 7, 3)])

    def test_same_frames_as_before(self):
        jobs = M.jobs_of(self.tl, ["S1", "S3"], 7)
        frames = [f for _, fr in jobs for f in fr]
        got = M.grab(self.video, frames)
        self.assertEqual(sorted(got), sorted(set(frames)))
        for f in frames[::3] + [frames[-1]]:
            self.assertLess(diff(got[f], old_frame(self.video, f)), 1.0, f"frame {f}")
        self.assertGreater(diff(got[frames[0]], got[frames[1]]), 1.0)     # really different frames, in order

    def test_range_and_sheet_layout(self):
        jobs = M.jobs_of(self.tl, [], 2, (120, 180))
        self.assertEqual(jobs, [("range-120-180", list(range(120, 181, 2)))])
        imgs = M.grab(self.video, jobs[0][1])
        sh = M.sheet(jobs[0][1], imgs, M.font())
        self.assertEqual(sh.size, (6 * M.W, 6 * M.H))                    # 31 frames → 6 rows of 6

    def test_one_ffmpeg_per_run(self):
        calls = []
        real = subprocess.Popen

        def spy(args, *a, **k):
            calls.append(args[0])
            return real(args, *a, **k)
        M.subprocess.Popen = spy
        try:
            M.grab(self.video, list(range(0, 300, 2)))
        finally:
            M.subprocess.Popen = real
        self.assertEqual(calls, ["ffmpeg"])

    def test_past_the_end(self):
        with self.assertRaises(RuntimeError):
            M.grab(self.video, [10, 400])

    def test_main_writes_sheets(self):
        studio = self.tmp / "studio"
        ep = studio / "src" / "episodes" / "demo"
        ep.mkdir(parents=True)
        (ep / "timeline.json").write_text(json.dumps(self.tl))
        env = dict(os.environ, PYTHONPATH=str(ROOT / "tools" / "remotion" / "wi"))
        code = ("import sys, motiongrid; "
                "sys.exit(motiongrid.main(['demo', 'S2', '--video', %r, '--step', '5']))") % self.video
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=studio)
        self.assertEqual(r.returncode, 0, r.stderr)
        p = studio / "out" / "demo" / "motion" / "S2.jpg"
        self.assertTrue(p.is_file(), r.stdout)
        self.assertEqual(Image.open(p).size, (6 * M.W, 4 * M.H))           # 22 frames
        self.assertIn("motiongrid: 22 frames, 1 sheets", r.stdout)


if __name__ == "__main__":
    unittest.main()
