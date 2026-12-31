"""specs/065: the 3D camera stays out of old films (kit hash scope), the camera check rules (camcheck), and a scene
path edit reaching only that scene's shots."""
import contextlib
import io
import math
import tempfile
import unittest
from pathlib import Path

from rmfake import F, make_film

import camcheck as CC  # noqa: E402
import cli  # noqa: E402


class KitHashScope(unittest.TestCase):
    def test_cam_folder_counts_only_for_films_that_import_it(self):
        with tempfile.TemporaryDirectory() as td:
            plain = F.load(make_film(Path(td), "plain"))
            cam_dir = make_film(Path(td), "withcam")
            (cam_dir / "episode" / "camuse.tsx").write_text("import { camPath } from '../../engine/cam';\nexport const P = camPath;\n")
            cam = F.load(cam_dir)
            self.assertFalse(F.uses_cam(plain))
            self.assertTrue(F.uses_cam(cam))
            self.assertFalse(any("cam/" in k for k in F.kit_hashes(plain)))
            self.assertTrue(any(k.startswith("cam/") for k in F.kit_hashes(cam)))
            h_plain, h_cam = F.hashes(plain)["kit_hash"], F.hashes(cam)["kit_hash"]
            probe = F.CAM / "_test_probe_065.ts"
            try:
                probe.write_text("export const X065 = 1;\n")
                self.assertEqual(F.hashes(plain)["kit_hash"], h_plain)      # old films: no full re-render
                self.assertNotEqual(F.hashes(cam)["kit_hash"], h_cam)       # camera films see the change
            finally:
                probe.unlink(missing_ok=True)
            n = sum(1 for f in F.kit_files() if F.STAGE_KIT in f.parents or F.STAGE2_KIT in f.parents)      # kit/stage 086, stage2 092: no shot counts them
            self.assertEqual(len(F.kit_files()), len(F.kit_files(cam)) + 4 + n)    # no film: every file (+ follow.tsx 067, walk.tsx 068, build.tsx 074, plate.tsx 085)
            (cam_dir / "episode" / "fol.tsx").write_text("import { FollowMove } from '../../engine/follow';\nexport const M = FollowMove;\n")
            self.assertTrue(F.uses_follow(cam))
            self.assertFalse(F.uses_follow(plain))
            self.assertEqual(len(F.kit_files()), len(F.kit_files(cam)) + 3 + n)  # 067: follow.tsx counts once imported (walk.tsx, build.tsx, plate.tsx not)
            self.assertNotIn("follow.tsx", F.kit_hashes(plain))


BOX = {"kind": "world", "box": [[-5, 0, -3], [5, 4, 12]]}


def frame(f, pos, yaw=0.0, cards=None, shot="S1", room=None, **kw):
    r = {"f": f, "shot": shot, "cam": {"pos": list(pos), "yaw": yaw, "pitch": 0.0, "fov": 50, "focus": 5},
         "set": kw.get("set", BOX), "cards": cards if cards is not None else [{"i": 0, "at": [0, 0, 5], "facing": 180, "h": 1.6, "yaw": 0, "back": 0}]}
    if room is not None:
        r["room"] = room
    return r


def ease(u):
    return u * u * (3 - 2 * u)


def data(frames, keys=None, n=30):
    path = {"keys": [{"t": k, "pos": [0, 0, 0]} for k in keys], "t0": 0} if keys is not None else None
    return {"fps": 30, "total": n, "shots": {"S1": {"first": 0, "n": n, "len": n, "probe": True, "path": path}}, "frames": frames}


def dolly(n=30, dz=1.0):
    return [frame(f, (0, 1.2, dz * ease(f / (n - 1)))) for f in range(n)]


class ProbeRules(unittest.TestCase):
    def rules(self, d):
        return sorted({i["rule"] for i in CC.check_probes(d)})

    def test_clean_dolly_passes(self):
        self.assertEqual(self.rules(data(dolly(), keys=[0, 29])), [])

    def test_inside_wall(self):
        fr = dolly()
        fr[10]["cam"]["pos"] = [0, 1.2, 11.95]                                    # past the far side of the set
        self.assertIn("cam_inside_wall", self.rules(data(fr, keys=[0, 29])))
        room = {"kind": "room", "box": [[-3, 0, 1], [3, 2.8, 9]]}
        ok = [frame(f, (0, 1.4, -1 + f * 0.05), set=room) for f in range(30)]   # in front of the open fourth wall: fine
        self.assertNotIn("cam_inside_wall", self.rules(data(ok)))
        bad = [frame(f, (2.95, 1.4, 2), set=room) for f in range(30)]           # in the side wall
        self.assertIn("cam_inside_wall", self.rules(data(bad)))

    def test_reverse_between_keys_only(self):
        xs = [0.3 * math.sin(math.pi * f / 29) for f in range(30)]              # out and back: turns at frame 14
        fr = [frame(f, (xs[f], 1.2, f * 0.02)) for f in range(30)]
        self.assertIn("cam_reverse", self.rules(data(fr, keys=[0, 29])))
        self.assertNotIn("cam_reverse", self.rules(data(fr, keys=[0, 14, 29])))  # a key there: allowed
        noise = [frame(f, (0.0001 * (f % 2), 1.2, f * 0.02)) for f in range(30)]  # rounding noise never counts
        self.assertNotIn("cam_reverse", self.rules(data(noise, keys=[0, 29])))

    def test_jump(self):
        fr = [frame(f, (0, 1.2, f * 0.01 + (0.2 if f >= 15 else 0))) for f in range(30)]
        self.assertIn("cam_jump", self.rules(data(fr, keys=[0, 29])))
        turn = [frame(f, (0, 1.2, f * 0.01), yaw=(8 if f >= 20 else 0) + f * 0.1) for f in range(30)]
        self.assertIn("cam_jump", self.rules(data(turn, keys=[0, 29])))

    def test_orbit_over_30_degrees_round_a_visible_card(self):
        def orbit(deg):
            out = []
            for f in range(30):
                b = math.radians(180 + deg * ease(f / 29))                      # bearing from the card to the camera
                pos = (4 * math.sin(b), 1.2, 5 + 4 * math.cos(b))
                look = math.degrees(math.atan2(0 - pos[0], 5 - pos[2]))
                out.append(frame(f, pos, yaw=look))
            return data(out, keys=[0, 29])
        self.assertIn("cam_orbit", self.rules(orbit(40)))
        self.assertNotIn("cam_orbit", self.rules(orbit(25)))
        hidden = orbit(40)
        for r in hidden["frames"]:
            r["cards"][0]["at"] = [0, 0, -2.5]                                   # behind the camera: not visible
        self.assertNotIn("cam_orbit", self.rules(hidden))
        walk = [frame(f, (0, 1.2, 0), cards=[{"i": 0, "at": [-2 + 4 * f / 29, 0, 4], "facing": 90, "h": 1.6, "yaw": 1, "back": 0}])
                for f in range(30)]                                              # he walks past a still camera: no orbit
        self.assertNotIn("cam_orbit", self.rules(data(walk, keys=[0, 29])))

    def test_room_turn_and_card_flip(self):
        fr = dolly()
        for r in fr:
            r["room"] = {"turn": 12 if r["f"] == 9 else 4}
        self.assertIn("cam_room_turn", self.rules(data(fr, keys=[0, 29])))
        fr = dolly()
        for r in fr:
            r["cards"][0]["back"] = 1 if 10 <= r["f"] < 20 else 0                # front, back, front
        self.assertIn("card_flip", self.rules(data(fr, keys=[0, 29])))
        fr = dolly()
        for r in fr:
            r["cards"][0]["back"] = 1 if r["f"] >= 10 else 0                     # one switch: allowed
        self.assertNotIn("card_flip", self.rules(data(fr, keys=[0, 29])))


class EdgeRule(unittest.TestCase):
    def picture(self, band_left=0):
        w, h, bg, fill = 960, 540, (239, 231, 212), (50, 60, 70)
        rows = []
        for y in range(h):
            rows.append(bytes(bg) * band_left + bytes(fill) * (w - band_left))
        return b"".join(rows), bg

    def test_background_at_the_edge(self):
        clean, bg = self.picture()
        self.assertEqual(CC.band_share(clean, 960, 540, bg), 0.0)
        empty, bg = self.picture(band_left=12)                                  # the set stops 12 px (24 at 1080p) short
        share = CC.band_share(empty, 960, 540, bg)
        self.assertGreater(share, 0.1)
        issues, worst = CC.check_edges([(3, empty), (5, clean)], bg, lambda f: "S1")
        self.assertEqual([i["rule"] for i in issues], ["cam_edge_empty"])
        self.assertGreater(worst["S1"], 10)
        self.assertEqual(CC.hex_rgb("#EFE7D4"), (239, 231, 212))


class Cli(unittest.TestCase):
    def test_film_without_the_camera_is_exit_2(self):
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            make_film(tmp, "plain")
            old, F.ROOT = F.ROOT, tmp
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(cli.main(["camcheck", "plain"]), 2)
                self.assertIn("no 3D camera", err.getvalue())
            finally:
                F.ROOT = old


SCENE = """import { camPath } from '../../engine/cam';
export const PATH_A = camPath([
  { t: 0, pos: [0, 1, 0], look: [0, 1, 10] },
  { t: 60, pos: [1, 1, 2], look: [0, 1, 10] },
]);
export const PATH_B = camPath([
  { t: 0, pos: [3, 1, 0], look: [0, 1, 10] },
  { t: 30, pos: [3, 1, 1], look: [0, 1, 10] },
]);
"""
SHOTS = """import React from 'react';
import { shotOn } from '../../engine/cam';
import { PATH_A, PATH_B } from './scene';
const View: React.FC<{ c: unknown }> = () => <g />;
export const S1: React.FC<{ t: number }> = ({ t }) => <View c={shotOn(PATH_A, 0)(t)} />;
export const S2: React.FC<{ t: number }> = ({ t }) => <View c={shotOn(PATH_A, 30)(t)} />;
export const S3: React.FC<{ t: number }> = ({ t }) => <View c={shotOn(PATH_B, 0)(t)} />;
"""


class ScenePathScope(unittest.TestCase):
    def test_a_path_key_edit_changes_only_that_scenes_shots(self):
        with tempfile.TemporaryDirectory() as td:
            d = make_film(Path(td), "scenes")
            (d / "episode" / "scene.ts").write_text(SCENE)
            (d / "episode" / "shots.tsx").write_text(SHOTS)
            doc = F.load(d)
            before, key = F.shot_hashes(doc), F.reuse_key(doc)
            (d / "episode" / "scene.ts").write_text(SCENE.replace("{ t: 60, pos: [1, 1, 2]", "{ t: 60, pos: [1.2, 1, 2]"))
            after = F.shot_hashes(F.load(d))
            self.assertNotEqual(before["S1"], after["S1"])
            self.assertNotEqual(before["S2"], after["S2"])
            self.assertEqual(before["S3"], after["S3"])                         # the other scene's shot is untouched
            self.assertEqual(F.reuse_key(F.load(d)), key)                       # nothing shared changed


if __name__ == "__main__":
    unittest.main()


import camjs  # noqa: E402


@unittest.skipUnless(camjs.available(), "node or esbuild missing (sh bin/studio deps remotion)")
class OrbitTurn(unittest.TestCase):
    """T033: a scene path that orbits a standing card, through the kit's own path and card maths. At 30 degrees the
    card turns smoothly (SC-005: <= 0.1 of a quarter turn per frame, <= 1 front/back switch) and camcheck passes; at
    45 degrees camcheck reports cam_orbit."""

    def orbit(self, deg):
        r = camjs.run("""
import { camPath, pathAt } from 'KIT_CAM/path';
import { cardPose } from 'KIT_CAM/card';
const DEG = %d, AT = [0, 0, 12], FACING = 125, LEN = 74;
const bs = Array.from({ length: 5 }, (_, i) => 200 - (DEG * i) / 4);
if (200 - DEG < 180 && !bs.some((b) => Math.abs(b - 180) < 1)) bs.splice(bs.findIndex((b) => b < 180), 0, 180);
const keys = bs.map((d, i) => { const b = d * Math.PI / 180;
  return { t: Math.round(LEN * (200 - d) / DEG), pos: [3 * Math.sin(b), 1.05, 12 + 3 * Math.cos(b)], look: [0.1, 0.85, 12], ...(i ? {} : { fov: 30, focus: 3 }) }; });
const p = camPath(keys);
const frames = [];
for (let f = 0; f <= LEN; f++) {
  const c = pathAt(p, f);
  const cp = cardPose(c, AT, FACING, { h: 1.26, px: 378 });
  frames.push({ f, shot: 'S1', cam: c, set: { kind: 'world', box: [[-20, 0, -6], [20, 12, 40]] },
    cards: [{ i: 0, at: AT, facing: FACING, h: 1.26, yaw: cp.yaw, back: cp.back }] });
}
console.log(JSON.stringify({ frames, keys: keys.map((k) => k.t) }));
""" % deg)
        n = len(r["frames"])
        return {"fps": 30, "total": n, "frames": r["frames"],
                "shots": {"S1": {"first": 0, "n": n, "len": n, "probe": True, "path": {"keys": [{"t": t, "pos": [0, 0, 0]} for t in r["keys"]], "t0": 0}}}}

    def test_30_turns_smoothly_and_passes(self):
        d = self.orbit(30)
        ys = [f["cards"][0]["yaw"] for f in d["frames"]]
        bk = [f["cards"][0]["back"] for f in d["frames"]]
        self.assertLessEqual(max(abs(a - b) for a, b in zip(ys, ys[1:])), 0.1)
        self.assertLessEqual(sum(a != b for a, b in zip(bk, bk[1:])), 1)
        self.assertGreater(abs(ys[0] - ys[-1]), 0.2)                     # he does turn
        self.assertEqual([p["rule"] for p in CC.check_probes(d)], [])

    def test_45_is_reported(self):
        self.assertIn("cam_orbit", [p["rule"] for p in CC.check_probes(self.orbit(45))])
