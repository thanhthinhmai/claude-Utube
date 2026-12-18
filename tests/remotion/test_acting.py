"""specs/072: acting v2 (tools/remotion/kit/acting.tsx, actface.ts, actctx.ts and the `// act` lines of rig.tsx).
Pure functions in Node; the rig without an acting context draws byte-identical SVG to main's rig; rig.tsx keeps its
old kit hash for films not importing acting."""
import json
import re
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

NODE = ESBUILD.is_file() and shutil.which("node")


def run_node(code: str, kit: Path = RM / "kit") -> dict:
    with tempfile.TemporaryDirectory(dir=RM) as td:
        entry = Path(td) / "entry.tsx"
        entry.write_text(code.replace("__KIT__", str(kit)))
        out = Path(td) / "out.cjs"
        b = subprocess.run([str(ESBUILD), str(entry), "--bundle", "--format=cjs", "--platform=node", f"--outfile={out}",
                            "--external:remotion", "--log-level=error", "--jsx=automatic"],
                           capture_output=True, text=True, cwd=RM, timeout=120)
        if b.returncode:
            raise RuntimeError(b.stderr)
        r = subprocess.run(["node", str(out)], capture_output=True, text=True, cwd=RM, timeout=120)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout)


MARKUP = r"""
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { Hero, basePose, LOOKS, faceAt } from '__KIT__/rig';
const poses = [
  { ...basePose },
  { ...basePose, expr: 'happy', look: 0.5, armR: { a: 120, b: 20 } },
  { ...basePose, expr: 'shock', yaw: 0.6, squash: 0.05 },
  { ...basePose, expr: 'tired', blink: 1, headTilt: 8, glasses: 0.5 },
  { ...basePose, ...faceAt(10, [[0, 'neutral'], [11, 'worried']]), facing: -1 },
];
const looks = [LOOKS.pip, LOOKS.pipHood, LOOKS.mo, LOOKS.mom, LOOKS.suit];
console.log(JSON.stringify(poses.map((p, i) => renderToStaticMarkup(React.createElement('svg', null, React.createElement(Hero, { pose: p, look: looks[i] }))))));
"""

PURE = r"""
import { mouthAt, blinkAt, dartAt, browAt, accentAt, emphasis, shotWords, faceBlend } from '__KIT__/actface';
const fps = 30;
// words of a shot starting at frame 0: "Mom flips the quarter, and it lands." with a pause after "quarter,"
const words = [
  { w: 'Mom', s: 0.10, e: 0.30, p: '' }, { w: 'flips', s: 0.33, e: 0.62, p: '' }, { w: 'the', s: 0.64, e: 0.72, p: '' },
  { w: 'quarter', s: 0.75, e: 1.20, p: ',' }, { w: 'and', s: 1.80, e: 1.95, p: '' }, { w: 'it', s: 1.97, e: 2.05, p: '' },
  { w: 'lands', s: 2.08, e: 2.50, p: '.' },
];
const d = { fps, shots: [{ id: 'S1', first: 0, len: 90 }], words };
const sw = shotWords(d, 'S1');
const out = { sw, openLate: [], openOut: 0, pauseOpen: 0, blinks: [], darts: [0, 0], same: true };
const m = []; for (let t = 0; t < 90; t++) m.push(mouthAt(t, sw));
out.m = m;
for (const x of sw) { let ok = false; for (let t = x.f0; t <= x.f0 + 2; t++) if (m[t] > 0) ok = true; if (!ok) out.openLate.push(x.w); }
// the pause after "quarter," (≥ 0.3 s): shut from 4 frames in until the next word
const q = sw[3], a = sw[4];
for (let t = q.f1 + 1 + 4; t < a.f0 - 1; t++) if (m[t] > 0) out.pauseOpen++;
for (let t = 0; t < 90; t++) if (m[t] > 0 && !sw.some((x) => t >= x.f0 - 1 && t <= x.f1 + 1)) out.openOut++;
let last = -1; for (let F = 0; F < 3000; F++) { const b = blinkAt(F, 1234, fps); if (b === 1) { if (last >= 0) out.blinks.push(F - last); last = F; } }
for (let F = 0; F < 3000; F++) { const v = dartAt(F, 99, fps); out.darts[0] = Math.min(out.darts[0], v); out.darts[1] = Math.max(out.darts[1], v); }
for (let F = 0; F < 400; F++) if (blinkAt(F, 7, fps) !== blinkAt(F, 7, fps) || dartAt(F, 7, fps) !== dartAt(F, 7, fps)) out.same = false;
out.brow = []; for (let t = 0; t < 90; t++) out.brow.push(+browAt(t, sw, 1).toFixed(2));
out.acc = []; for (let t = 30; t <= 62; t++) out.acc.push(+accentAt(t, [40]).toFixed(3));
out.blend = [9, 10, 11, 12, 13].map((f) => faceBlend(f, [[0, 'neutral'], [11, 'happy']]));
out.snap = [8, 9, 10, 11].map((f) => faceBlend(f, [[0, 'neutral'], [10, 'shock']]));
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "needs node + sh bin/studio deps remotion")
class OldPath(unittest.TestCase):
    def test_rig_without_context_draws_as_without_the_act_lines(self):      # SC-005
        with tempfile.TemporaryDirectory(dir=RM) as td:
            k = Path(td) / "oldkit"
            k.mkdir()
            (k / "rig.tsx").write_bytes(F._kit_bytes(F.RIG))          # rig.tsx with every `// act` line taken out
            shutil.copy(RM / "kit" / "anim.ts", k / "anim.ts")
            before = run_node(MARKUP, k)
        after = run_node(MARKUP)
        self.assertEqual(len(before), 5)
        for a, b in zip(before, after):
            self.assertEqual(a, b)


@unittest.skipUnless(NODE, "needs node + sh bin/studio deps remotion")
class Pure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r = run_node(PURE)

    def test_words_in_shot_frames(self):
        sw = self.r["sw"]
        self.assertEqual([x["w"] for x in sw], ["Mom", "flips", "the", "quarter", "and", "it", "lands"])
        self.assertEqual(sw[3]["f0"], 23)                     # 0.75 s × 30, rounded
        self.assertTrue(sw[3]["emph"])                           # clause end
        self.assertEqual(sw[3]["n"], 2)

    def test_mouth_opens_on_every_word(self):                      # SC-002
        self.assertEqual(self.r["openLate"], [])
        self.assertEqual(self.r["openOut"], 0)
        self.assertEqual(self.r["pauseOpen"], 0)
        self.assertTrue(set(self.r["m"]) <= {0, 0.5, 1})
        self.assertIn(1, self.r["m"])
        self.assertIn(0.5, self.r["m"])

    def test_blinks_every_2_to_6_s(self):
        b = self.r["blinks"]
        self.assertGreater(len(b), 10)
        self.assertTrue(all(60 <= x <= 180 for x in b), b)

    def test_darts_small_and_deterministic(self):
        lo, hi = self.r["darts"]
        self.assertGreaterEqual(lo, -0.35)
        self.assertLessEqual(hi, 0.35)
        self.assertTrue(self.r["same"])

    def test_brow_rises_in_3_frames_and_falls(self):
        br = self.r["brow"]
        self.assertGreater(max(br), 0.99)
        self.assertEqual(br[0], 0)

    def test_accent_wind_up_overshoot_settle(self):                # SC-004 shape
        a = self.r["acc"]                                              # frames 30..62, key at 40 (index 10)
        wind = [x for x in a[:10] if x > 0.3]
        self.assertGreaterEqual(len(wind), 3)                          # wind-up ≥ 3 frames
        self.assertEqual(min(a[8:13]), a[10])                          # the overshoot peaks on the key
        self.assertLess(a[10], -0.9)
        self.assertTrue(all(abs(x) < 0.05 for x in a[10 + 10:]))       # settled within 10 frames

    def test_face_blends_over_3_frames(self):
        b = self.r["blend"]
        mixes = [x.get("exprMix") for x in b]
        self.assertEqual(sum(1 for x in mixes if x is not None), 3)
        self.assertEqual(b[0]["expr"], "neutral")
        self.assertEqual(b[-1]["expr"], "happy")
        self.assertTrue(all(x["blink"] < 1 for x in b))
        self.assertEqual([x["blink"] for x in self.r["snap"]], [1, 1, 1, 0])   # shock still pops through the blink


class KitHash(unittest.TestCase):
    def test_acting_counts_only_for_films_importing_it(self):
        with tempfile.TemporaryDirectory() as td:
            ep = Path(td) / "episode"
            ep.mkdir()
            (ep / "shots.tsx").write_text("export const S1 = 1;\n")
            doc = {"dir": Path(td)}
            self.assertFalse(F.uses_acting(doc))
            h0 = F.kit_hashes(doc)
            self.assertNotIn("acting.tsx", h0)
            self.assertNotIn("actface.ts", h0)
            (ep / "index.tsx").write_text("import { withActing } from '../../engine/acting';\nexport const W = withActing;\n")
            self.assertTrue(F.uses_acting(doc))
            h1 = F.kit_hashes(doc)
            self.assertIn("acting.tsx", h1)
            self.assertNotEqual(h0["rig.tsx"], h1["rig.tsx"])

    def test_act_lines_are_marked(self):
        """Every line that touches acting in rig.tsx is marked, so the stripped rig never references it."""
        s = F._kit_bytes(F.RIG).decode()
        for name in ("useActing", "takeFace", "faceBlend", "actingNow", "actface", "exprMix", "act$", "ax$"):
            self.assertNotIn(name, s)




def _fake_film(root: Path, speak: dict, acting_line: bool = True) -> Path:
    d = root / "films" / "act-fake"
    (d / "episode").mkdir(parents=True)
    (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": "act-fake", "fps": 30}))
    (d / "episode" / "timeline.json").write_text(json.dumps({
        "slug": "act-fake", "total": 120,
        "segments": [{"shot": "S1", "a": 0, "b": 60}, {"shot": "S2", "a": 60, "b": 120}],
        "shots": [{"id": "S1", "first": 0, "len": 60}, {"id": "S2", "first": 60, "len": 60}]}))
    (d / "episode" / "episode.json").write_text(json.dumps({
        "speak": speak, "keys": {},
        "acting": {"cast": ["you", "mom"], "narration": "off", "hero": "you"}}))
    words = [{"w": w, "s": 0.3 + 0.35 * i, "e": 0.6 + 0.35 * i} for i, w in enumerate("so you flip the coin".split())]
    (d / "episode" / "words.json").write_text(json.dumps(words))
    imp = "import { withActing } from '../../engine/acting';\n" if acting_line else ""
    (d / "episode" / "index.tsx").write_text(imp + "export default 1;\n")
    return d


@unittest.skipUnless(NODE, "esbuild/node not installed")
class Cli(unittest.TestCase):                                       # T022
    def run_cli(self, root: Path, *args):
        return subprocess.run([sys.executable, str(RM / "cli.py"), *args], cwd=root,
                              capture_output=True, text=True, timeout=120)

    def test_probe_on_a_fake_film(self):
        with tempfile.TemporaryDirectory() as t:
            _fake_film(Path(t), {"S1": [{"who": "you", "from": 0, "to": 4}]})
            r = self.run_cli(Path(t), "acting", "act-fake", "--shots", "S1-S2", "--probe-only")
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            self.assertRegex(r.stdout, r"probe: 5 spoken word\(s\), late 0, open outside 0")

    def test_bad_who_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            _fake_film(Path(t), {"S1": [{"who": "ghost", "from": 0, "to": 1}]})
            r = self.run_cli(Path(t), "acting", "act-fake", "--probe-only")
            self.assertEqual(r.returncode, 2)
            self.assertIn("unknown who 'ghost'", r.stderr)

    def test_unknown_shot_is_refused(self):
        with tempfile.TemporaryDirectory() as t:
            _fake_film(Path(t), {})
            r = self.run_cli(Path(t), "acting", "act-fake", "--shots", "S1-S9", "--probe-only")
            self.assertEqual(r.returncode, 2)

    def test_probe_only_needs_acting(self):
        with tempfile.TemporaryDirectory() as t:
            _fake_film(Path(t), {}, acting_line=False)
            r = self.run_cli(Path(t), "acting", "act-fake", "--probe-only")
            self.assertEqual(r.returncode, 2)
            self.assertIn("withActing", r.stderr)


class Template(unittest.TestCase):                                  # T023a
    def test_new_films_act_and_keep_narration_mouths_shut(self):
        idx = (RM / "template" / "episode" / "index.tsx").read_text(encoding="utf-8")
        self.assertIn("withActing(", idx)
        self.assertIn("'../../engine/acting'", idx)
        self.assertIn("?? 'off'", idx)        # the reference: mouths move with narration in 15 % of shots
        self.assertEqual(json.loads((RM / "template" / "episode" / "words.json").read_text()), [])


if __name__ == "__main__":
    unittest.main()
