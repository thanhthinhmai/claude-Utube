"""specs/045 US3 (T041): the motion kit's keys (tools/ae/kit/motion.jsx, CU.mk.*) run in node: a face swap shuts the
eyes on exactly 2 frames around the change, an anticipation overshoots and settles within 12 frames, a shake decays,
a crowd breathes, glances and blinks on its own seed and the same on every build, a reaction spreads 0–3 frames."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / "tools" / "ae" / "kit"
FPS = 30


def js(expr):
    code = ("var fs=require('fs');var CU=new Function(fs.readFileSync(process.argv[1],'utf8')+';'+"
            "fs.readFileSync(process.argv[2],'utf8')+';return CU;')();console.log(JSON.stringify(" + expr + "));")
    out = subprocess.run(["node", "-e", code, str(KIT / "lib.jsx"), str(KIT / "motion.jsx")],
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def at(keys, f):
    """The held value of HOLD keys [[t, v]] on frame f (open eyes before the first key)."""
    v = 100
    for t, x in keys:
        if round(t * FPS) <= f:
            v = x
    return v


@unittest.skipUnless(shutil.which("node"), "no node")
class MotionKit(unittest.TestCase):
    def test_face_swap_behind_a_blink(self):
        k = js("CU.mk.faceSwap(2.0, 30)")
        shut = [f for f in range(50, 70) if at(k["eyes"], f) < 50]
        self.assertEqual(shut, [59, 60])                       # the frame before the change and the change
        self.assertEqual(round(k["swap"] * FPS), 60)

    def test_anticipation_and_settle(self):
        k = js("CU.mk.anticip(0, 100, 1.0)")
        vals = [v for _, v in k]
        self.assertLess(vals[1], 0)                            # winds up the other way
        self.assertEqual(vals[1], vals[2])                     # holds
        self.assertGreater(max(vals), 100)                     # overshoots
        self.assertEqual(vals[-1], 100)
        over_to_rest = (k[-1][0] - k[3][0]) * FPS
        self.assertLessEqual(over_to_rest, 12)                 # settles within 12 frames
        s = js("CU.mk.settle([10, 20], 1.0, 6)")
        self.assertEqual(s[0][1], [10, 20])
        self.assertEqual(s[-1][1], [10, 20])
        self.assertLessEqual(round((s[-1][0] - s[0][0]) * FPS), 12)
        self.assertEqual(s[1][1], [10, 26])

    def test_shake_decays(self):
        k = js("CU.mk.shakeDecay(0.5, 12, {decay: 0.2})")
        self.assertEqual(k[0][0], 0.5)
        self.assertEqual(k[-1][1], 0)
        self.assertLess(len(k), 40)
        self.assertGreater(max(abs(v) for _, v in k[:6]), 3)

    def test_crowd_is_seeded_and_individual(self):
        a = js("[CU.mk.crowd(0, 4, 12), CU.mk.crowd(1, 4, 12), CU.mk.crowd(0, 4, 12), CU.mk.crowd(0, 5, 12)]")
        self.assertEqual(a[0], a[2])                           # the same on every build
        self.assertNotEqual(a[0], a[1])                        # each person their own
        self.assertNotEqual(a[0], a[3])
        b = a[0]["breath"]
        self.assertTrue(all(97.9 <= v <= 102.1 for _, v in b))
        gl = [t for i, (t, _) in enumerate(a[0]["glance"]) if i % 4 == 0]
        self.assertTrue(all(2 - 1e-6 <= y - x <= 4 + 1e-6 for x, y in zip(gl, gl[1:])))
        bl = a[0]["blinks"]
        self.assertTrue(all(3 - 1e-6 <= y - x <= 5 + 1e-6 for x, y in zip(bl, bl[1:])))

    def test_reaction_spread_and_dust(self):
        ts = js("CU.mk.react(8, 3.0, 2)")
        self.assertEqual(ts, js("CU.mk.react(8, 3.0, 2)"))
        self.assertTrue(all(0 <= round((t - 3.0) * FPS) <= 3 for t in ts))
        d = js("CU.mk.dust(10, [100, 100, 500, 400], 2, 11)")
        self.assertEqual(len(d), 21)
        self.assertTrue(all(100 <= x <= 500 and 100 <= y <= 400 for _, row in d for x, y, _ in row))

    def test_kit_is_bundled(self):
        from importlib import import_module
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        bundle = import_module("ae.bundle")
        self.assertIn("motion.jsx", bundle.KIT_FILES)


if __name__ == "__main__":
    unittest.main()
