"""The motion gate (specs/045 US4, T020–T021): the four numbers, the edges of the thresholds, the cut frames, short
shots, the waiver, the Animatic and tier-4 gates, and the draw-real film measured like the user's script."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import motionmeter as mm, tiers  # noqa: E402

HAVE_VENV = mm.VENV_PY.exists()


def shots(n, frames, fps=30):
    return [{"id": f"S{i + 1}", "t0": i * frames / fps, "t1": (i + 1) * frames / fps} for i in range(n)]


class Numbers(unittest.TestCase):
    def test_mean_edge(self):
        self.assertIn("mean", mm.numbers([4.0] * 300, shots(10, 30))["failed"])
        r = mm.numbers([4.01] * 300, shots(10, 30))
        self.assertTrue(r["pass"], r["failed"])
        self.assertEqual((r["mean"], r["shot_median"], r["weak"]), (4.01, 4.01, 0))

    def test_still_edge(self):
        d = [5.0] * 1000
        for i in range(20):                      # 2.0 %: passes
            d[i * 50] = 0.1
        self.assertNotIn("still", mm.numbers(d, shots(10, 100))["failed"])
        d[1] = 0.1                                # 2.1 %: fails
        self.assertIn("still", mm.numbers(d, shots(10, 100))["failed"])

    def test_weak_share_and_cut_frames(self):
        d = []
        for i in range(25):                       # S1 is weak inside but its cut frames are loud
            d += ([50.0] + [1.0] * 28 + [50.0]) if i == 0 else [6.0] * 30
        r = mm.numbers(d, shots(25, 30))
        self.assertTrue(r["shots"]["S1"]["weak"])
        self.assertEqual(r["shots"]["S1"]["mean"], 1.0)
        self.assertEqual(r["weak_pct"], 0.04)     # 1 / 25 = 4 %: passes
        self.assertNotIn("weak", r["failed"])
        self.assertLess(r["mean_nocut"], r["mean"])
        r = mm.numbers(d[:600], shots(20, 30))    # 1 / 20 = 5 %: passes (draw-real v2 has 2/44 = 4.5 %)
        self.assertNotIn("weak", r["failed"])
        r = mm.numbers(d[:570], shots(19, 30))    # 1 / 19 = 5.3 %: fails
        self.assertIn("weak", r["failed"])

    def test_short_shot_is_never_weak(self):
        d = [6.0] * 300 + [0.5] * 12
        r = mm.numbers(d, shots(10, 30) + [{"id": "S11", "t0": 10.0, "t1": 10.4}])
        s = r["shots"]["S11"]
        self.assertTrue(s["short"])
        self.assertFalse(s["weak"])
        self.assertEqual(r["weak"], 0)

    def test_shot_median(self):
        d = [2.5] * 150 + [9.0] * 150
        r = mm.numbers(d, shots(10, 30))
        self.assertEqual(r["shot_median"], 5.75)
        r = mm.numbers([2.9] * 300, shots(10, 30))
        self.assertIn("shot_median", r["failed"])

    def test_line_and_hint(self):
        d = [6.0] * 270 + [0.0] * 30
        r = mm.diagnose(d, mm.numbers(d, shots(10, 30)), {"S10": {"camera": {"move": "static"}}})
        self.assertIn("weak 1/10", mm.line(r))
        self.assertIn("stands still", r["shots"]["S10"]["hint"])
        self.assertIn("hold longer than 0.3 s", r["shots"]["S10"]["hint"])
        r = mm.diagnose(d, mm.numbers(d, shots(10, 30)), {})
        self.assertNotIn("stands still", r["shots"]["S10"]["hint"])   # no camera block: the frames only


class Waiver(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp(prefix="motion."))
        (self.d / "film.json").write_text(json.dumps({"engine": "ae", "shots": ["S1"]}))
        os.environ.pop("STUDIO_JOB", None)

    def test_user_only_whole_film(self):
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(self.d, "S1", "motion", "x")
        os.environ["STUDIO_JOB"] = "j1"
        try:
            with self.assertRaises(tiers.TierError):
                tiers.add_exception(self.d, "*", "motion", "x")
        finally:
            os.environ.pop("STUDIO_JOB")
        e = tiers.add_exception(self.d, "*", "motion", "a calm film on purpose")
        self.assertEqual(e["by"], "user")
        self.assertEqual(mm.exempt(self.d)["reason"], "a calm film on purpose")


@unittest.skipUnless(HAVE_VENV, "no tools/.venv")
class Video(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="motion video."))

    def make(self, src, name):
        p = self.t / name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", src, "-pix_fmt", "yuv420p", str(p)], check=True)
        return p

    def test_still_and_moving(self):
        d = mm.frame_deltas(self.make("color=c=gray:s=640x360:r=30:d=2", "still.mp4"))
        self.assertEqual(len(d), 60)
        self.assertLess(max(d), 0.3)
        d = mm.frame_deltas(self.make("testsrc2=s=640x360:r=30:d=2", "move.mp4"))
        self.assertGreater(sum(d) / len(d), 1.0)

    def test_missing_venv_is_exit_3(self):
        old = mm.VENV_PY
        mm.VENV_PY = self.t / "nope"
        try:
            with self.assertRaises(mm.MeterError) as c:
                mm.frame_deltas(self.t / "x.mp4")
            self.assertEqual(c.exception.code, 3)
        finally:
            mm.VENV_PY = old


DRAW = Path("/home/thinhmt/claude-Utube/films/whatif-draw-real")
REF = """
import sys, json, subprocess, numpy as np
vid, tlp = sys.argv[1], sys.argv[2]; W,H=320,180
tl = json.load(open(tlp)); fps = tl.get('fps', 30)
raw = subprocess.run(['ffmpeg','-v','error','-i',vid,'-vf',f'scale={W}:{H},format=gray','-r',str(fps),'-f','rawvideo','-'],capture_output=True).stdout
fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.int16)
d = np.abs(np.diff(fr, axis=0)).mean(axis=(1,2)); d=np.append(d, d[-1])
rng=[(min(g['a'] for g in tl['segments'] if g['shot']==s['id']), max(g['b'] for g in tl['segments'] if g['shot']==s['id'])) for s in tl['shots']]
v=[float(np.mean(d[a+1:b-1])) for a,b in rng]
print(json.dumps([float(d.mean()), float((d<0.3).mean()), float(np.median(v)), int(sum(x<1.5 for x in v)), len(v)]))
"""


@unittest.skipUnless(HAVE_VENV and (DRAW / "episode" / "timeline.json").is_file(), "no draw-real film on this machine")
class DrawReal(unittest.TestCase):
    @unittest.skipUnless((DRAW / "whatif-draw-real.mp4").is_file(), "no draw-real v2 master")
    def test_v2_passes_all_five(self):
        """draw-real v2, the user's reference: 4.41 · 1.9 % · 3.17 · 2/44 · −14.4 LUFS −1.39 dBTP passes the rule."""
        r = mm.add_loudness(mm.measure(DRAW / "whatif-draw-real.mp4", mm.film_shots(DRAW)), DRAW / "whatif-draw-real.mp4")
        self.assertEqual((round(r["mean"], 2), round(r["still_pct"] * 100, 1), round(r["shot_median"], 2), r["weak"]),
                         (4.41, 1.9, 3.17, 2))
        self.assertAlmostEqual(r["loudness"]["lufs"], -14.4, delta=0.1)
        self.assertTrue(r["pass"], r["failed"])

    def test_same_as_the_users_script(self):
        mp4 = DRAW / "out" / "draw-real-final.mp4"
        p = subprocess.run([str(mm.VENV_PY), "-c", REF, str(mp4), str(DRAW / "episode" / "timeline.json")],
                           capture_output=True, text=True, check=True)
        mean, still, med, weak, n = json.loads(p.stdout)
        r = mm.measure(mp4, mm.film_shots(DRAW))
        self.assertLessEqual(abs(r["mean"] - mean), 0.02)
        self.assertLessEqual(abs(r["still_pct"] - still), 0.0002)
        self.assertLessEqual(abs(r["shot_median"] - med), 0.02)
        self.assertEqual((r["weak"], len(r["shots"])), (weak, n))
        self.assertFalse(mm.blocks(DRAW))         # a Remotion film: reference only


if __name__ == "__main__":
    unittest.main()
