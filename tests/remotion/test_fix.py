"""Full render and shot fix with a fake renderer (FR-010, FR-011, SC-002)."""
import unittest

import fixer
from rmfake import FakeEngine, F, frame_md5, make_film

from ae import splice


class FixTest(unittest.TestCase):
    def setUp(self):
        self.ctx = FakeEngine()
        self.tmp = self.ctx.__enter__()
        self.d = make_film(self.tmp)
        self.doc = F.load(self.d)

    def tearDown(self):
        self.ctx.__exit__()

    def recolor(self, shot, color):
        p = self.d / "episode" / "shots.tsx"
        lines = [(l.split("// ")[0] + "// " + color) if l.startswith(f"export const {shot}:") else l for l in p.read_text().splitlines()]
        p.write_text("\n".join(lines) + "\n")
        self.doc = F.load(self.d)

    def test_fix_without_video(self):
        with self.assertRaises(F.RmError) as c:
            fixer.fix(self.doc, ["S2"], log=lambda m: None)
        self.assertEqual(c.exception.exit, 2)
        self.assertIn("render", c.exception.message)

    def test_render_then_fix_exact(self):
        rec = fixer.render(self.doc, log=lambda m: None)
        raw = F.raw(self.doc)
        self.assertEqual(splice.frame_count(raw), 90)
        self.assertTrue({0, 30, 60} <= splice.key_frames(raw, 30))
        before = frame_md5(raw)
        self.assertEqual(fixer.changed_shots(self.doc), [])
        self.recolor("S2", "yellow")
        self.assertEqual(fixer.changed_shots(self.doc), ["S2"])
        rec = fixer.fix(self.doc, ["S2"], log=lambda m: None)
        after = frame_md5(raw)
        self.assertEqual(len(after), 90)
        self.assertEqual(before[:30], after[:30])               # S1 bit for bit
        self.assertEqual(before[60:], after[60:])               # S3 bit for bit
        self.assertNotEqual(before[30:60], after[30:60])
        self.assertTrue(rec["exact"])
        self.assertTrue(splice.has_audio(raw))
        prev = list((raw.parent / ".prev").iterdir())
        self.assertEqual([p.name for p in prev], [raw.name])    # one previous version
        self.assertEqual(fixer.changed_shots(self.doc), [])

    def test_neighbour_and_edge_shots(self):
        fixer.render(self.doc, log=lambda m: None)
        raw = F.raw(self.doc)
        before = frame_md5(raw)
        self.recolor("S1", "white")
        self.recolor("S3", "purple")
        fixer.fix(self.doc, ["S1", "S3"], log=lambda m: None)
        after = frame_md5(raw)
        self.assertEqual(len(after), 90)
        self.assertEqual(before[30:60], after[30:60])
        self.assertNotEqual(before[:30], after[:30])

    def test_refuse_when_lengths_changed(self):
        fixer.render(self.doc, log=lambda m: None)
        import json
        p = self.d / "episode" / "timeline.json"
        tl = json.loads(p.read_text())
        tl["segments"][2]["b"] = tl["total"] = 100
        p.write_text(json.dumps(tl))
        doc = F.load(self.d)
        with self.assertRaises(F.RmError) as c:
            fixer.fix(doc, ["S1"], log=lambda m: None)
        self.assertEqual(c.exception.exit, 2)
        self.assertIn("remotion render", c.exception.message)

    def test_parts_start_on_shots(self):
        p = fixer.parts(self.doc, size=40)
        self.assertEqual(p, [(0, 60, [30]), (60, 90, [])])


if __name__ == "__main__":
    unittest.main()
