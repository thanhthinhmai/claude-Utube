"""specs/045 US2 (T002, T030–T031): the camera moves learned from the Remotion films.

- T002: a specs/039 block (no new field) gives the same two keys as before (fixture legacy_cam_keys.json).
- T030: tools/ae/campath.py and CU.camPathFrames in lib.jsx give the same numbers on every frame.
- T031: run-in moves on frame 0, follow passes its points, float is deterministic and small, hits land on their cue,
  the check refuses bad blocks."""
import json
import math
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from ae import campath  # noqa: E402

LIB = ROOT / "tools" / "ae" / "kit" / "lib.jsx"
FIX = Path(__file__).resolve().parent / "fixtures" / "legacy_cam_keys.json"
W, H, FPS = 1920, 1080, 30

PUSH = {"size": "med", "move": "push", "start": {"scale": 1.2, "cx": 45.0, "cy": 50.0}, "zoom_pct": 6.0,
        "rate_pct_s": 2.0, "ease_ae": [60.0, 50.0], "drift_px": [0.0, 12.0]}
RUNIN = dict(PUSH, move="run-in", runin_p=1.6, float={"amp": 0.25}, seed=12345)
FOLLOW = {"size": "med", "move": "follow", "start": {"scale": 1.3, "cx": 40.0, "cy": 50.0}, "zoom_pct": 0.0,
          "rate_pct_s": 0.0, "drift_px": [0, 0], "lag": 0.2, "path_len": 4.0,
          "path": [{"t": 0, "cx": 40, "cy": 50, "scale": 1.3}, {"t": 2, "cx": 50, "cy": 48, "scale": 1.35},
                   {"t": 4, "cx": 60, "cy": 50, "scale": 1.4}]}
HITS = dict(PUSH, move="static", zoom_pct=0.0, drift_px=[0, 0], start={"scale": 1.1, "cx": 50.0, "cy": 50.0},
            hits=[{"cue": "thud", "kind": "shake", "amp": 0.6, "decay": 0.25, "t": 1.0},
                  {"cue": "boom", "kind": "flash", "t": 2.0}])


def node_frames(block, dur):
    js = ("var fs=require('fs');var CU=new Function(fs.readFileSync(process.argv[1],'utf8')+';return CU;')();"
          "var c=JSON.parse(process.argv[2]);var a=JSON.parse(process.argv[3]);"
          "if(a.legacy){console.log(JSON.stringify({frames:CU.planFrames({width:a.W,height:a.H,duration:a.dur},c)}));}"
          "else{console.log(JSON.stringify(CU.camPathFrames(c,a.W,a.H,a.dur,a.fps)));}")
    def run(legacy=False):
        out = subprocess.run(["node", "-e", js, str(LIB), json.dumps(block),
                              json.dumps({"W": W, "H": H, "dur": dur, "fps": FPS, "legacy": legacy})],
                             capture_output=True, text=True, check=True)
        return json.loads(out.stdout)
    return run


@unittest.skipUnless(shutil.which("node"), "no node")
class SameInBoth(unittest.TestCase):
    def same(self, block, dur):
        js = node_frames(block, dur)()
        py = campath.frames(block, W, H, dur, FPS)
        self.assertEqual(len(js["frames"]), len(py))
        for a, b in zip(js["frames"], py):
            for x, y in zip(a, b):
                self.assertAlmostEqual(x, y, places=6)
        self.assertEqual(js["flash"], campath.flash(block, FPS))
        return py

    def test_every_new_move(self):
        for b in (RUNIN, FOLLOW, HITS, dict(PUSH, float={"amp": 0.4}, seed=7)):
            with self.subTest(move=b["move"]):
                self.same(b, 4.0)

    def test_legacy_keys_unchanged(self):
        """T002: an old block still gives its two keys (the fixture was taken before specs/045)."""
        fix = json.loads(FIX.read_text())
        self.assertFalse(campath.is_new(fix["block"]))
        js = node_frames(fix["block"], fix["dur"])(legacy=True)
        self.assertEqual(js["frames"], fix["frames"])

    def test_the_kit_takes_the_new_branch_only_for_new_blocks(self):
        js = ("var fs=require('fs');var CU=new Function(fs.readFileSync(process.argv[1],'utf8')+';return CU;')();"
              "console.log(JSON.stringify([CU.camNew(JSON.parse(process.argv[2])),CU.camNew(JSON.parse(process.argv[3]))]))")
        out = subprocess.run(["node", "-e", js, str(LIB), json.dumps(PUSH), json.dumps(RUNIN)],
                             capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout), [False, True])


class Moves(unittest.TestCase):
    def test_runin_moves_on_frame_zero(self):
        fr = campath.frames(dict(PUSH, move="run-in"), W, H, 4.0, FPS)
        z = [f[3] for f in fr]
        first, mean = z[1] - z[0], (z[-1] - z[0]) / (len(z) - 1)
        self.assertGreaterEqual(first / mean, 0.8 * 1.6 * 0.95)  # speed at frame 0 ≈ p × the mean
        self.assertLess(z[-1] - z[-2], first / 5)                # and settles at the end
        old = campath.frames(PUSH, W, H, 4.0, FPS)               # the smoothstep push starts from rest
        self.assertLess(old[1][3] - old[0][3], first / 10)

    def test_follow_passes_its_points(self):
        fr = campath.frames(FOLLOW, W, H, 8.0, FPS)              # the 4 s path stretched to 8 s, lag 0.2 s
        at = {round(f[0], 3): f for f in fr}
        self.assertAlmostEqual(at[4.2][1], 50 / 100 * W, places=3)
        self.assertAlmostEqual(at[8.0][3], 1.4, delta=0.002)      # lag: the camera trails, close to the end point
        self.assertLess(at[8.0][3], 1.4)
        self.assertEqual(campath.exposed(fr, W, H), [])

    def test_float_is_small_and_the_same_each_time(self):
        b = dict(PUSH, move="static", zoom_pct=0, drift_px=[0, 0], float={"amp": 0.25}, seed=99)
        a1, a2 = campath.frames(b, W, H, 6.0, FPS), campath.frames(b, W, H, 6.0, FPS)
        self.assertEqual(a1, a2)
        cx = 0.45 * W
        dev = max(abs(f[1] - cx) * f[3] for f in a1)
        self.assertGreater(dev, 0.5)                              # it moves
        self.assertLessEqual(dev, 0.25 / 100 * W + 1e-6)          # at most amp % of the width on screen
        self.assertNotEqual(a1, campath.frames(dict(b, seed=100), W, H, 6.0, FPS))
        self.assertNotEqual(campath.seed_of("f", "S1"), campath.seed_of("f", "S2"))

    def test_hits_land_on_their_cue(self):
        fr = campath.frames(HITS, W, H, 3.0, FPS)
        cx = 0.5 * W
        before = [abs(f[1] - cx) for f in fr if f[0] < 1.0]
        after = [abs(f[1] - cx) * f[3] for f in fr if 1.0 < f[0] <= 1.1]
        self.assertEqual(max(before), 0)
        self.assertGreater(max(after), 1.0)
        late = [abs(f[1] - cx) * f[3] for f in fr if f[0] > 2.5]
        self.assertLess(max(late), 0.2)                           # decayed
        self.assertEqual(campath.flash(HITS, FPS)[1], [2.0, 60.0])

    def test_margin_and_check(self):
        self.assertEqual(campath.margin_scale({}), 1.02)
        self.assertGreater(campath.margin_scale(HITS), campath.margin_scale(RUNIN))
        self.assertEqual(campath.check(RUNIN), [])
        self.assertEqual(campath.check(FOLLOW, 4.0), [])
        self.assertEqual(campath.check(HITS), [])
        self.assertTrue(campath.check(dict(RUNIN, runin_p=5)))
        self.assertTrue(campath.check(dict(FOLLOW, path=FOLLOW["path"][:2])))
        self.assertTrue(campath.check(dict(FOLLOW, lag=1)))
        self.assertTrue(campath.check(dict(PUSH, float={"amp": 3})))
        self.assertTrue(campath.check(dict(PUSH, hits=[{"cue": "x", "kind": "zoom"}])))
        self.assertTrue(campath.check(dict(PUSH, source="evidence")))
        self.assertFalse(campath.is_new(PUSH))
        self.assertTrue(math.isclose(campath.ease(RUNIN, 1.0), 1.0))


class HitTimes(unittest.TestCase):
    """T034: the bundle puts each hit at its cue's time in the shot; a dropped or outside cue is left out and said."""
    def test_from_the_sound_plan(self):
        from ae import bundle
        from filmcheck import soundplan
        old = soundplan.resolve
        soundplan.resolve = lambda d: {"cues": [{"id": "c01", "at": 5.5}, {"id": "c02", "state": "dropped",
                                                 "why": "shot S9 is gone"}, {"id": "c03", "at": 9.0}],
                                       "t0": {"S2": 4.0}, "t1": {"S2": 8.0}}
        try:
            cam = dict(HITS, hits=[{"cue": "c01", "kind": "shake"}, {"cue": "c02", "kind": "flash"},
                                   {"cue": "c03", "kind": "flash"}])
            out, warn = bundle.cam_data(Path("/tmp/f"), {"S2": cam, "S1": PUSH})
        finally:
            soundplan.resolve = old
        self.assertEqual(out["S1"], PUSH)
        self.assertEqual(out["S2"]["hits"], [{"cue": "c01", "kind": "shake", "t": 1.5}])
        self.assertEqual(len(warn), 2)
        self.assertIn("shot S9 is gone", warn[0])
        self.assertIn("outside the shot", warn[1])


class Blender(unittest.TestCase):
    """T038: the Blender camera stays still; the lens and its shift follow the same 2D path, and a still plate for AE
    is drawn wide enough (overscan) for the move."""
    def test_path2d_and_overscan(self):
        import tempfile
        sys.path.insert(0, str(ROOT / "tools" / "blender"))
        from blender import bundle as bb
        from kit import camblock
        d = Path(tempfile.mkdtemp(prefix="campath."))
        doc = {"size": [W, H], "fps": FPS}
        old = bb.with_path2d(d, doc, "S1", {"camera": PUSH}, 90)
        self.assertNotIn("path2d", old["camera"])                   # an old block: the specs/039 lens zoom
        self.assertEqual(camblock.from_block(old["camera"])["move"], "zoom")
        new = bb.with_path2d(d, doc, "S1", {"camera": RUNIN}, 90)["camera"]
        self.assertEqual(len(new["path2d"]), 91)
        self.assertEqual(new["seed"], 12345)                         # a seed already set is kept
        noseed = {k: v for k, v in RUNIN.items() if k != "seed"}
        self.assertEqual(bb.with_path2d(d, doc, "S1", {"camera": noseed}, 90)["camera"]["seed"], campath.seed_of(d.name, "S1"))
        p = camblock.from_block(new)
        self.assertEqual(p["move"], "path")
        t, z, sh = p["path"][0]
        self.assertAlmostEqual(z, 1.2, places=3)
        self.assertGreaterEqual(p["overscan"], campath.margin_scale(RUNIN))
        wide = dict(PUSH, move="static", zoom_pct=0, start={"scale": 1.0, "cx": 50.0, "cy": 50.0}, float={"amp": 0.5})
        fr = campath.frames(dict(wide, seed=1), W, H, 3.0, FPS)
        self.assertGreater(campath.overscan(wide, fr, W, H), 1.01)


if __name__ == "__main__":
    unittest.main()
