"""specs/089 US2: the look at the sets before anything is drawn: which cameras, what the numbers mean, when a set is looked at
again. Blender is a fake here; the numbers of FILM and BROKEN come from real pictures (2026-12-29)."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from rmfake import F

import cv2
import setprobe as P
import stageshots as S
from blender import views

RAY = {"sky": ["0" * 8] * 4, "around": [3] * 24, "up": 1.4}
OK = {"room": .7, "roof": 1.4, "sky": 0, "sky_top": 0, "light": 150, "high": 240, "white": .03, "bare": .2}
CAM = {"pos": [0, -4, 1.4], "look": [0, 0, 1.2], "lens": 35}


def rules(v, night=False, room=True, sev="block"):
    return [f[0] for f in P.faults({**OK, **v}, night, room) if f[1] == sev]


class Numbers(unittest.TestCase):
    def test_sets_of_a_film_the_owner_approved(self):
        for v, night, room in (({"light": 82, "high": 136}, True, True), ({"light": 106, "high": 177}, False, True), ({"light": 163, "white": .36, "high": 255}, False, True),
                               ({"light": 194, "white": .28}, False, False), ({"sky_top": .3, "room": .6}, False, False)):
            self.assertEqual([], rules(v, night, room), v)

    def test_sets_broken_on_purpose(self):
        for v, night, rule in (({"light": 84}, False, "set_dark"), ({"light": 41}, True, "set_dark"), ({"light": 231, "white": .32}, False, "set_burnt"),
                               ({"light": 253, "white": .46}, False, "set_burnt"), ({"sky_top": .19, "room": .54, "roof": None}, False, "set_sky")):
            self.assertEqual([rule], rules(v, night), v)
        self.assertEqual(["set_bare"], rules({"bare": .5}, sev="warn"))
        self.assertEqual([], rules({"bare": .5}, room=False, sev="warn"), "a lawn is a lawn")

    def test_measure(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        im = np.full((40, 80, 3), 120, np.uint8)
        im[:10], im[30:, :40] = 255, 255                              # sky above, a white corner
        cv2.imwrite(str(d / "a.png"), im)
        v = P.measure(d / "a.png", {**RAY, "sky": ["1" * 8, "0" * 8, "0" * 8, "0" * 8]})
        self.assertEqual((.25, .25, 120, .125), (v["sky"], v["sky_top"], v["light"], v["white"]))
        v = P.measure(d / "a.png", {**RAY, "sky": ["0" * 8, "00110000", "0" * 8, "0" * 8]})
        self.assertEqual((.0625, 0), (v["sky"], v["sky_top"]), "sky through a window is not over the walls")


class Cameras(unittest.TestCase):
    def test_pick(self):
        far = {**CAM, "pos": [3, -4, 1.4]}
        self.assertLess(P.apart(CAM, {**CAM, "pos": [.2, -4, 1.4]}), 1)
        self.assertEqual([CAM, far], P.pick([CAM, {**CAM, "pos": [.1, -4, 1.4]}, far]))
        self.assertEqual(P.CAMS, len(P.pick([{**CAM, "pos": [3 * i, -4, 1.4]} for i in range(20)])))


class Look(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.d, True)
        (self.d / "s.tsx").write_text("time: 'day'")
        self.doc, self.pos, self.tone, self.asked, self.set = {"dir": self.d}, 0, 150, [], "a"
        env = {k: v for k, v in os.environ.items() if k != "STUDIO_JOB"}
        for p in (mock.patch.object(P, "draw", side_effect=self.blender), mock.patch.object(views, "frame_size", return_value=[640, 360]),
                  mock.patch.dict(os.environ, env, clear=True), mock.patch.object(S, "scene", side_effect=self.scene)):
            p.start()
            self.addCleanup(p.stop)

    def scene(self, out, shot):
        return {"rows": [{"t": 0, "cam": {**CAM, "pos": [self.pos, -4, 1.4]}, "props": {}}]}

    def blender(self, s, film, root, items, size, say):
        self.asked += [x["id"] for x in items]
        for x in items:
            o = root / "out" / x["key"]
            o.mkdir(parents=True)
            for n in range(len(x["cams"])):
                cv2.imwrite(str(o / f"{n}.png"), np.random.default_rng(n).integers(self.tone - 9, self.tone + 9, (180, 320, 3), np.uint8))
            (o / "rays.json").write_text(json.dumps([RAY] * len(x["cams"])))

    def look(self):
        self.asked = []
        row = {"shot": "S1", "place": "hall", "variant": None, "set": self.set, "first": 0, "last": 0, "file": self.d / "s.tsx", "at": {"script": "", "light": {"kind": "POINT"}}}
        return [i["rule"] for i in P.blocking(P.look(self.doc, [row], {}, self.d / "work", say=lambda *_: None))]

    def test_looked_at_once(self):
        self.assertEqual([], self.look())
        self.assertEqual(["hall/probe"], self.asked)
        self.assertEqual([], self.look())
        self.assertEqual([], self.asked)
        self.pos = 3
        self.look()
        self.assertEqual(["hall/probe"], self.asked, "another camera")
        self.set = "b"
        self.look()
        self.assertEqual(["hall/probe"], self.asked, "the set changed")
        self.assertEqual(1, len(P.load(self.doc)["hall"]["views"]))

    def test_a_fault_stays_until_it_is_mended(self):
        self.tone = 30
        self.assertEqual(["set_dark"], self.look())
        self.assertEqual(["set_dark"], self.look())
        self.assertEqual([], self.asked, "the numbers are kept")
        self.set, self.tone = "b", 150
        self.assertEqual([], self.look())

    def test_only_the_owner_lets_one_pass(self):
        from filmcheck import tiers
        self.tone = 30
        self.look()
        with mock.patch.object(tiers, "load_exceptions", return_value=[{"shot": "hall", "rule": "set_dark", "reason": "a cave", "by": "user"}]):
            self.assertEqual([], self.look())


if __name__ == "__main__":
    unittest.main()
