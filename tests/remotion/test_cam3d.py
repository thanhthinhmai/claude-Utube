"""specs/065: the 3D camera maths (kit/cam), run in Node through esbuild: projection and near clip, paths with no
overshoot, old rooms under the camera (identity at home, restore), the automatic move's bounds, card turns."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import camjs


@unittest.skipUnless(camjs.available(), "node or esbuild missing (sh bin/studio deps remotion)")
class Cam3dTest(unittest.TestCase):
    def test_projection(self):
        r = camjs.run("""
import { project, fPx, fovOf, polyPts } from 'KIT_CAM/cam3d';
const c = { pos: [0, 1.5, 0], yaw: 0, pitch: 0, fov: 50, focus: 5 };
const a = project(c, [0.5, 0, 4]), b = project(c, [0.5, 0, 8]);
const side = project({ ...c, yaw: 90 }, [3, 1.5, 0]);
console.log(JSON.stringify({ ka: a.k, kb: b.k, behind: project(c, [0, 0, -1]), near: project(c, [0, 1.5, 0.2]),
  round: fovOf(fPx({ fov: 37 })), centre: project(c, [0, 1.5, 6]), side, clipped: polyPts(c, [[-1, 0, -5], [1, 0, -5], [1, 0, 5], [-1, 0, 5]]).split(' ').length }));
""")
        self.assertAlmostEqual(r["ka"], 2 * r["kb"], places=6)
        self.assertIsNone(r["behind"])
        self.assertIsNone(r["near"])
        self.assertAlmostEqual(r["round"], 37, places=6)
        self.assertAlmostEqual(r["centre"]["x"], 960, places=6)
        self.assertAlmostEqual(r["centre"]["y"], 540, places=6)
        self.assertAlmostEqual(r["side"]["x"], 960, places=6)       # turned right 90 degrees, a point at +x is centred
        self.assertGreaterEqual(r["clipped"], 3)                  # a floor quad through the camera is clipped, not lost

    def test_path_hits_keys_and_never_backs_up(self):
        r = camjs.run("""
import { camPath, pathAt } from 'KIT_CAM/path';
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
let reversals = 0, missed = 0;
for (let n = 0; n < 200; n++) {
  const keys = []; let t = 0, x = 0;
  const k = 3 + Math.floor(rnd() * 4);
  for (let i = 0; i < k; i++) { keys.push({ t, pos: [x, 1 + rnd(), rnd() * 3], yaw: rnd() * 20 - 10 }); t += 5 + Math.floor(rnd() * 40); x += (rnd() - 0.2) * 3; }
  const p = camPath(keys);
  keys.forEach((kk) => { if (Math.abs(pathAt(p, kk.t).pos[0] - kk.pos[0]) > 1e-9) missed++; });
  for (let i = 0; i + 1 < keys.length; i++) {
    let sign = 0;
    for (let f = keys[i].t; f < keys[i + 1].t; f++) {
      const d = pathAt(p, f + 1).pos[0] - pathAt(p, f).pos[0];
      if (Math.abs(d) < 1e-12) continue;
      const s = Math.sign(d);
      if (sign && s !== sign) reversals++;
      sign = s;
    }
  }
}
let bad = false; try { camPath([{ t: 0, pos: [0, 0, 0] }, { t: 0, pos: [1, 0, 0] }]); } catch (e) { bad = true; }
const lk = camPath([{ t: 0, pos: [0, 1, 0], look: [0, 1, 5] }, { t: 10, pos: [0, 1, 0], look: [5, 1, 5] }]);
console.log(JSON.stringify({ reversals, missed, bad, yaw: pathAt(lk, 10).yaw }));
""")
        self.assertEqual(r["missed"], 0)
        self.assertEqual(r["reversals"], 0)
        self.assertTrue(r["bad"])
        self.assertAlmostEqual(r["yaw"], 45, places=6)

    ROOM = """
const lerp = (a, b, u) => a + (b - a) * u;
const makeRoom = (vp, back, S = 3.5) => {
  const s = (w) => 1 / lerp(1, 1 / S, w);
  const P = (u, v, w) => { const k = s(w); return { x: vp.x + (lerp(back.x0, back.x1, u) - vp.x) * k, y: vp.y + (lerp(back.y0, back.y1, v) - vp.y) * k }; };
  const Q = (a) => a.map(([u, v, w]) => P(u, v, w)).map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ');
  return { vp, back, s, P, Q };
};
const CAFE = makeRoom({ x: 960, y: 500 }, { x0: 320, x1: 1600, y0: 140, y1: 720 }, 3.0);
const STREET = makeRoom({ x: 960, y: 470 }, { x0: 700, x1: 1220, y0: 160, y1: 600 }, 5.0);
"""

    def test_room_identity_and_restore(self):
        r = camjs.run("""
import { roomWorld, applyRoomCam, resetRoom } from 'KIT_CAM/roomcam';
""" + self.ROOM + """
const before = []; for (let i = 0; i < 50; i++) { const u = (i * 37 % 50) / 50, v = (i * 11 % 50) / 50, w = (i * 23 % 50) / 50; before.push([u, v, w, CAFE.P(u, v, w), CAFE.s(w)]); }
const P0 = CAFE.P, vp0 = CAFE.vp;
const rw = roomWorld(CAFE, { width: 9 });
const sh = applyRoomCam(rw, { x: 0, y: 0 }, 0);
let maxd = 0; before.forEach(([u, v, w, p, s]) => { const q = CAFE.P(u, v, w); maxd = Math.max(maxd, Math.abs(q.x - p.x), Math.abs(q.y - p.y), Math.abs(CAFE.s(w) - s)); });
applyRoomCam(rw, { x: 80, y: -20 }, 0.04);
const movedP = CAFE.P !== P0;
resetRoom(CAFE);
console.log(JSON.stringify({ maxd, T: sh.T, movedP, restored: CAFE.P === P0 && CAFE.vp === vp0 }));
""")
        self.assertLess(r["maxd"], 1e-9)
        self.assertTrue(r["movedP"])
        self.assertTrue(r["restored"])
        self.assertIn("scale(1.00000)", r["T"])

    def test_autocam_bounds(self):
        r = camjs.run("""
import { roomWorld, applyRoomCam, autoCam, keepAt } from 'KIT_CAM/roomcam';
""" + self.ROOM + """
const out = {};
for (const [name, R, subjW, nearW, nearX] of [['cafe', CAFE, 0.6, 0.72, 1250], ['street', STREET, 0.4, 0.95, 1400]]) {
  const rw = roomWorld(R);
  const sp = R.P(0.5, 0.5, subjW);
  const np = R.P(nearX < 960 ? 0.3 : 0.8, 0.9, nearW);
  const rel = (t) => { const a = autoCam(rw, { zoom: 1, subjectW: subjW, near: { w: nearW, x: np.x }, subjectX: sp.x, t, len: 100, f: 500 });
    const sh = applyRoomCam(rw, a.c, a.cz); const pan = keepAt(sh, sp, subjW); const q = sh.moved(np, nearW);
    return { x: q.x + pan.x - sp.x, s: R.s(nearW) * (1 / (1 - a.cz)) }; };
  const a = rel(0), b = rel(100);
  out[name] = { slide: Math.abs(b.x - a.x), grow: b.s / a.s, endAway: Math.abs(b.x) > Math.abs(a.x) };
}
console.log(JSON.stringify(out));
""")
        for name in ("cafe", "street"):
            self.assertLessEqual(r[name]["slide"], 205, name)
            self.assertLessEqual(r[name]["grow"], 1.10 + 1e-6, name)
            self.assertTrue(r[name]["endAway"], name)

    def test_card_turn(self):
        r = camjs.run("""
import { cardPose, turnAngle, facingFrom, flipFrame } from 'KIT_CAM/card';
import { camPath, shotOn } from 'KIT_CAM/path';
const at = [0, 0, 5];
const cam = (deg) => { const a = deg * Math.PI / 180; const pos = [Math.sin(a) * -5, 1.5, 5 - Math.cos(a) * 5]; return { pos, yaw: deg, pitch: 0, fov: 50, focus: 5 }; };
const facing = facingFrom(cam(0), at, 0);           // facing the home camera
const yaws = []; for (let d = 0; d <= 30; d++) yaws.push(cardPose(cam(d), at, facing).yaw);
const near = cardPose(cam(0), [0, 0, 4], facing), far = cardPose(cam(0), [0, 0, 9], facing);
const f2 = facingFrom(cam(0), at, 0.4);
const path = camPath([{ t: 0, pos: cam(0).pos, look: [0, 1.5, 5] }, { t: 60, pos: cam(150).pos, look: [0, 1.5, 5] }]);
console.log(JSON.stringify({ yaws, zero: turnAngle(cam(0), at, facing), round: cardPose(cam(0), at, f2).yaw,
  feet: near.feetY, ratio: near.scale / far.scale, flip: flipFrame(shotOn(path, 0), at, facing, 61) }));
""")
        self.assertAlmostEqual(r["zero"], 0, places=6)
        self.assertAlmostEqual(r["round"], 0.4, places=6)
        steps = [abs(b - a) for a, b in zip(r["yaws"], r["yaws"][1:])]
        self.assertLessEqual(max(steps), 0.1)                     # SC-005: <= 0.1 of a quarter turn per frame
        self.assertGreater(abs(r["yaws"][-1]), 0.25)              # it does turn
        self.assertAlmostEqual(r["ratio"], 9 / 4, places=4)       # size by distance
        self.assertIsNotNone(r["flip"])                           # a 150 degree orbit crosses to the back once


SHOTS_VOL = """import React from 'react';
import { HERO } from './parts';
import { STREET, Street } from './places';
import { mk, SetDef } from './scene';
const STR: SetDef = { room: STREET, k: 0.5, Bg: ({ t, id }) => <Street t={t} id={id} v="day" /> };
export const S1 = mk({ set: STR, cam: [960, 470, 1.8], m: { z: [1.0, 1.0], fl: 0, seed: 1 }, cast: [{ look: HERO, at: [0.5, 0.66], act: 'idle', face: [[0, 'neutral']] }] });
export const S2 = mk({ set: STR, cam: [960, 520, 1.0], m: { z: [1.0, 1.0], fl: 0, seed: 2 }, cast: [{ look: HERO, at: [0.5, 0.5], act: 'idle', face: [[0, 'happy']] }] });
"""


@unittest.skipUnless((camjs.RM / "node_modules" / "@remotion" / "renderer").is_dir() and camjs.available(),
                     "Remotion not installed (sh bin/studio deps remotion)")
class VolumeReal(unittest.TestCase):
    """SC-009 on a film opened from the bright-life template: the hero in the street, light from the left (az 300).
    A = no withCam, B = withCam with auto and volume off (must be A exactly), C = volume on (auto off, so the person
    stands on the same pixels): the lit half of the hoodie is >= 12 % brighter than the shaded half, at two sizes."""
    NAME = "rmtest-vol"

    def setUp(self):
        import re
        from rmfake import ROOT
        self.ROOT = ROOT
        self.d = ROOT / "films" / self.NAME
        shutil.rmtree(self.d, ignore_errors=True)
        self.env = {**os.environ, "STUDIO_RM_BROWSER": "", "STUDIO_RM_GL": "swangle"}   # CPU: the test runs anywhere
        r = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "new", self.NAME, "--template", "bright-life"],
                           capture_output=True, text=True, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        (self.d / "episode" / "shots.tsx").write_text(SHOTS_VOL)
        self.idx = self.d / "episode" / "index.tsx"
        self.base = self.idx.read_text()
        self.line = re.search(r"^withCam\(.*$", self.base, re.M).group(0)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def stills(self, src, tag, out):
        from rmfake import F, engine
        self.idx.write_text(src)
        doc = F.load(self.d)
        old = {k: os.environ.get(k) for k in ("STUDIO_RM_BROWSER", "STUDIO_RM_GL")}
        os.environ.update({"STUDIO_RM_BROWSER": "", "STUDIO_RM_GL": "swangle"})
        try:
            engine.run(doc, [{"kind": "still", "frame": f, "out": str(out / f"{tag}-{f}.png"), "scale": 1} for f in (30, 90)],
                       comp=engine.comp_id(doc))
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)

    def test_lit_side_and_camera_off(self):
        import numpy as np
        from PIL import Image
        off = self.line.replace("auto: true", "auto: false").replace("volume: true", "volume: false")
        vol = self.line.replace("auto: true", "auto: false")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            self.stills(self.base.replace(self.line, ""), "A", out)
            self.stills(self.base.replace(self.line, off), "B", out)
            self.stills(self.base.replace(self.line, vol), "C", out)
            rd = lambda n: np.asarray(Image.open(out / n).convert("RGB"), np.float32)
            lum = lambda a: 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
            for f in (30, 90):
                A, B, C = rd(f"A-{f}.png"), rd(f"B-{f}.png"), rd(f"C-{f}.png")
                self.assertLessEqual(float(np.abs(A - B).mean()), 0.5)          # the camera on but idle draws as before
                ys, xs = np.nonzero(np.abs(C - A).max(axis=2) > 3)              # where the volume acts: the person
                box = np.zeros(A.shape[:2], bool)
                box[ys.min():ys.max() + 1, xs.min():xs.max() + 1] = True
                m = box & (np.linalg.norm(A - np.array([0xE2, 0xA9, 0x3B], np.float32), axis=2) < 40)   # HERO's hoodie
                xx = np.nonzero(m)[1]
                left = m & (np.arange(A.shape[1])[None, :] < (xx.min() + xx.max()) / 2)
                right = m & ~left
                ratio = lum(C)[left].mean() / lum(C)[right].mean()
                self.assertGreaterEqual(ratio, 1.12, f"frame {f}: lit half only {ratio:.3f}x the shaded half")


if __name__ == "__main__":
    unittest.main()
