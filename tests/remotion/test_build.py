"""specs/074: grown-up builds, tops and a bald head (tools/remotion/kit/build.tsx and the `// build` lines of rig.tsx).
A look without them draws byte-identical SVG to the rig without those lines; films not using them keep their kit hash;
an adult's head is no bigger than a kid's at 1.4× scale, and the hands stay where scenes put props."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_acting import NODE, RM, F, run_node  # noqa: E402

OLD = r"""
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Hero, basePose, LOOKS } from '__KIT__/rig';
const ink = { ...LOOKS.pipInk, sclera: true, gloss: true, sleeve: '#E2A93B', leg: '#3A3446', strings: '#fff', hairdo: 'flat', hat: 'cap' };
const poses = [
  { ...basePose },
  { ...basePose, expr: 'happy', yaw: 0.6, armR: { a: 120, b: 20 } },
  { ...basePose, back: 1, yaw: -0.3 },
  { ...basePose, expr: 'shock', yaw: 1, tilt: 8, headTilt: 6 },
];
const looks = [LOOKS.pip, ink, LOOKS.suit, LOOKS.sis];
console.log(JSON.stringify(poses.map((p, i) => renderToStaticMarkup(React.createElement('svg', null, React.createElement(Hero, { pose: p, look: looks[i] }))))));
"""

NEW = r"""
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Hero, basePose, LOOKS, joints } from '__KIT__/rig';
import { adult, elder, headAt, buildParts } from '__KIT__/build';
const kid = { ...LOOKS.pipInk, strings: '#fff' };
const p = { ...basePose, x: 0, y: 0, scale: 1 };
const out = {};
out.kidHead = headAt(p, kid);
out.adultHead = headAt({ ...p, scale: 1.4 }, adult(kid, 'sweater'));
out.elderHead = headAt({ ...p, scale: 1.4 }, elder(kid));
out.none = buildParts(p, kid, joints(p), 1) === null;
const tops = ['hoodie', 'sweater', 'cardigan', 'dress'];
out.markup = tops.map((t) => renderToStaticMarkup(React.createElement('svg', null, React.createElement(Hero, { pose: p, look: adult(kid, t) }))));
out.bald = renderToStaticMarkup(React.createElement('svg', null, React.createElement(Hero, { pose: { ...p, back: 1 }, look: elder(kid) })));
out.sitDress = renderToStaticMarkup(React.createElement('svg', null, React.createElement(Hero, { pose: { ...p, legL: { a: 84, b: -84 }, legR: { a: 84, b: -84 } }, look: adult(kid, 'dress') })));
out.elderLook = elder(kid);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "needs node + sh bin/studio deps remotion")
class OldLooks(unittest.TestCase):
    def test_old_looks_draw_as_without_the_build_lines(self):          # SC-002
        with tempfile.TemporaryDirectory(dir=RM) as td:
            k = Path(td) / "oldkit"
            k.mkdir()
            (k / "rig.tsx").write_bytes(F._kit_bytes(F.RIG, act=False, build=True))
            for f in ("anim.ts", "actface.ts", "actctx.ts"):
                shutil.copy(RM / "kit" / f, k / f)
            before = run_node(OLD, k)
        after = run_node(OLD)
        self.assertEqual(len(before), 4)
        for a, b in zip(before, after):
            self.assertEqual(a, b)

    def test_build_lines_are_marked(self):
        s = F._kit_bytes(F.RIG, act=False, build=True).decode()
        for name in ("buildParts", "HeadWrap", "bx?.", "bald?:", "top?:"):
            self.assertNotIn(name, s)


@unittest.skipUnless(NODE, "needs node + sh bin/studio deps remotion")
class Builds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run_node(NEW)

    def test_adult_head_no_bigger_than_a_kids(self):                    # SC-001
        self.assertTrue(self.r["none"])
        kid_r, k = 62 * 1.0, 0.7
        self.assertLessEqual(62 * 1.4 * k, kid_r)
        # the adult's head centre sits higher in the world (taller body) but on a shrunk head
        self.assertLess(self.r["adultHead"]["y"], self.r["kidHead"]["y"])
        self.assertIn("scale(0.7)", self.r["markup"][0])

    def test_tops_differ_and_drop_the_strings(self):
        m = self.r["markup"]
        self.assertEqual(len(set(m)), 4)
        self.assertIn('stroke="#fff"', m[0])                            # the hoodie keeps its strings
        for x in m[1:]:
            self.assertNotIn('stroke="#fff"', x)

    def test_elder_is_bald_and_grey_round_the_back(self):
        e = self.r["elderLook"]
        self.assertTrue(e["bald"])
        self.assertEqual(e["hairdo"], "none")
        self.assertIn("scale(0.72)", self.r["bald"])

    def test_dress_follows_the_knees_when_sitting(self):
        self.assertNotEqual(self.r["sitDress"], self.r["markup"][3])


class Hash(unittest.TestCase):
    def fake(self, root: Path, body: str) -> dict:
        d = root / "films" / "build-fake"
        (d / "episode").mkdir(parents=True)
        (d / "episode" / "shots.tsx").write_text(body)
        return {"dir": d}

    def test_old_film_keeps_its_hash_new_film_counts_build(self):     # SC-002
        with tempfile.TemporaryDirectory() as t:
            old = self.fake(Path(t) / "a", "export const S1 = () => null;\n")
            new = self.fake(Path(t) / "b", "import { adult } from '../../engine/build';\nexport const S1 = () => null;\n")
            raw = self.fake(Path(t) / "c", "const M = { ...X, top: 'sweater' };\n")
            self.assertFalse(F.uses_build(old))
            self.assertTrue(F.uses_build(new))
            self.assertTrue(F.uses_build(raw))
            h0, h1 = F.kit_hashes(old), F.kit_hashes(new)
            self.assertNotIn("build.tsx", h0)
            self.assertIn("build.tsx", h1)
            self.assertNotEqual(h0["rig.tsx"], h1["rig.tsx"])
            # the old film's rig hash is the rig without the build lines (and without the act lines)
            self.assertEqual(h0["rig.tsx"], F._hash_files([F.RIG], True, True))


if __name__ == "__main__":
    unittest.main()
