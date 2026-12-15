"""specs/068: the kit front walk (tools/remotion/kit/walk.tsx), run in Node: the feet never cross, the legs stay
straight, a step takes `period` frames, it eases to a planted stance, and it counts in the kit hash only for films
importing it."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RM = ROOT / "tools" / "remotion"
ESBUILD = RM / "node_modules" / ".bin" / "esbuild"
sys.path.insert(0, str(RM))
import film as F  # noqa: E402

CODE = r"""
import { frontWalk, feetCrossed } from '__KIT__/walk';
import { basePose } from '__KIT__/rig';
const out = { crossed: 0, bent: 0, n: 0, left: [], stop: [] };
for (const facing of [1, -1]) for (const speed of [0, 0.25, 0.5, 1]) for (let t = 0; t < 75; t += 1) {
  const w = frontWalk(t, { facing, speed });
  const p = { ...basePose, facing, ...w, x: basePose.x + w.x };
  out.n++; if (feetCrossed(p)) out.crossed++; if (w.legL.b !== 0 || w.legR.b !== 0) out.bent++;
}
for (let t = 0; t <= 40; t++) out.left.push(-frontWalk(t).legL.a);
for (let i = 0; i <= 10; i++) out.stop.push(frontWalk(5, { speed: 1 - i / 10 }).legL.a);
console.log(JSON.stringify(out));
"""


def run_node(code: str) -> dict:
    with tempfile.TemporaryDirectory(dir=RM) as td:          # inside tools/remotion: react resolves from node_modules
        entry = Path(td) / "entry.tsx"
        entry.write_text(code.replace("__KIT__", str(RM / "kit")))
        out = Path(td) / "out.mjs"
        b = subprocess.run([str(ESBUILD), str(entry), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}",
                            "--external:remotion", "--log-level=error", "--jsx=automatic"],
                           capture_output=True, text=True, cwd=RM, timeout=120)
        if b.returncode:
            raise RuntimeError(b.stderr)
        r = subprocess.run(["node", str(out)], capture_output=True, text=True, cwd=RM, timeout=60)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout)

STAND = r"""
import { standFront } from '__KIT__/walk';
import { basePose } from '__KIT__/rig';
const out = {};
for (const facing of [1, -1]) {
  const p = standFront({ ...basePose, facing });
  out['plain' + facing] = [p.legL.a, p.legR.a, p.toes];
  out['bent' + facing] = standFront({ ...basePose, facing, legL: { a: 5, b: -40 } }).legL.a;
  out['wide' + facing] = standFront({ ...basePose, facing, legL: { a: -14 * facing, b: 0 } }).legL.a;
}
out.profile = standFront({ ...basePose, yaw: 1 }).legL.a;
out.wideRamp = [5, 6, 7, 8, 9, 10].map((i) => -standFront({ ...basePose, legL: { a: -i, b: 0 } }).legL.a);
out.ramp = [8, 9, 10, 11, 12, 13].map((i) => standFront({ ...basePose, legL: { a: i, b: 0 } }).legL.a);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(ESBUILD.is_file() and shutil.which("node"), "needs node + sh bin/studio deps remotion")
class StandFront(unittest.TestCase):
    def test_stand(self):
        r = run_node(STAND)
        self.assertEqual(r["plain1"], [-3, 3, 1])           # inward 5/-5 → 3° outward, shoes out
        self.assertEqual(r["plain-1"], [3, -3, 1])
        self.assertEqual(r["bent1"], 5)                       # a bent knee is left alone
        self.assertEqual(r["wide1"], -14)                     # a wide leg is left alone
        self.assertEqual(r["wide-1"], 14)
        self.assertEqual(r["profile"], 5)                     # profile: legs untouched
        ramp = r["ramp"]                                      # 8°→12° inward fades out, no jump
        self.assertEqual(ramp[0], -3)
        self.assertEqual(ramp[-2:], [12, 13])
        self.assertTrue(all(b >= a for a, b in zip(ramp, ramp[1:])))
        wr = r["wideRamp"]                                    # 6°→9° outward fades out too
        self.assertEqual(wr[:2], [3, 3])
        self.assertEqual(wr[-2:], [9, 10])
        self.assertTrue(all(b >= a for a, b in zip(wr, wr[1:])))


@unittest.skipUnless(ESBUILD.is_file() and shutil.which("node"), "needs node + sh bin/studio deps remotion")
class FrontWalk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run_node(CODE)

    def test_feet_never_cross(self):                       # SC-001
        self.assertEqual(self.r["n"], 600)
        self.assertEqual(self.r["crossed"], 0)

    def test_legs_straight(self):
        self.assertEqual(self.r["bent"], 0)

    def test_a_step_takes_ten_frames(self):
        left = self.r["left"]                                  # outward tilt of the left leg, frame 0..40
        peaks = [t for t in range(1, 40) if left[t] > left[t - 1] and left[t] >= left[t + 1] and left[t] > 5]
        self.assertEqual(peaks, [5, 25])                       # left out every 20 frames: a step each side = 10
        self.assertEqual(round(left[15], 3), 3)                # the other step: the left leg stands at the stance

    def test_stop_eases_to_stance(self):
        stop = [-a for a in self.r["stop"]]
        self.assertTrue(all(x >= y for x, y in zip(stop, stop[1:])))
        self.assertEqual(round(stop[-1], 3), 3)


class KitHash(unittest.TestCase):
    def test_walk_counts_only_for_films_importing_it(self):
        with tempfile.TemporaryDirectory() as td:
            ep = Path(td) / "episode"
            ep.mkdir()
            (ep / "shots.tsx").write_text("export const S1 = 1;\n")
            doc = {"dir": Path(td)}
            self.assertFalse(F.uses_walk(doc))
            self.assertNotIn("walk.tsx", F.kit_hashes(doc))
            (ep / "w.tsx").write_text("import { frontWalk } from '../../engine/walk';\nexport const W = frontWalk;\n")
            self.assertTrue(F.uses_walk(doc))
            self.assertIn("walk.tsx", F.kit_hashes(doc))


if __name__ == "__main__":
    unittest.main()
