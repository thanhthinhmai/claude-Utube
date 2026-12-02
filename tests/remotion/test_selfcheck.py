"""The What If self-check gate (specs/048 US2, FR-005, FR-006, FR-014): missing, failed, stale, passing; fix looks at
the named shots only; a film without method whatif is never gated; --init keeps shots that did not change."""
import json
import unittest

from rmfake import FakeEngine, make_film, F

import selfcheck as SC  # noqa: E402


def whatif(d):
    doc = json.loads((d / "film.json").read_text())
    doc["method"] = "whatif"
    (d / "film.json").write_text(json.dumps(doc))
    return F.load(d)


def edit_shot(d, shot, colour):
    p = d / "episode" / "shots.tsx"
    lines = [(ln.split("// ")[0] + f"// {colour}") if ln.startswith(f"export const {shot}:") else ln
             for ln in p.read_text().splitlines()]
    p.write_text("\n".join(lines) + "\n")


class SelfCheckTest(unittest.TestCase):
    def gate_msg(self, doc, shots=None):
        with self.assertRaises(F.RmError) as c:
            SC.gate(doc, shots)
        self.assertEqual(c.exception.exit, 1)
        return c.exception.message

    def test_missing_fail_stale_pass(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            doc = whatif(d)
            self.assertIn("S1 missing", self.gate_msg(doc))                        # (a) no self-check yet
            self.assertEqual(SC.init(doc), ["S1", "S2", "S3"])
            self.assertIn("S2 open", self.gate_msg(doc))
            SC.pass_all(doc, ["all"])
            SC.set_point(doc, "S3", "light", "fail", "no visible lamp")
            msg = self.gate_msg(doc)                                                # (b) a failed point
            self.assertIn("S3 fail light", msg)
            self.assertNotIn("S1", msg)
            SC.set_point(doc, "S3", "light", "pass")
            SC.gate(doc)                                                            # (d) passes
            edit_shot(d, "S2", "yellow")
            doc = F.load(d)
            self.assertIn("S2 stale", self.gate_msg(doc))                          # (c) code changed after the check
            self.assertEqual(SC.init(doc), ["S2"])                                  # init keeps S1 and S3
            SC.pass_all(doc, ["S2"])
            SC.gate(doc)

    def test_fix_looks_at_named_shots(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            doc = whatif(d)
            SC.init(doc)
            SC.pass_all(doc, ["S1"])
            SC.gate(doc, ["S1"])
            self.assertIn("S2", self.gate_msg(doc, ["S1", "S2"]))

    def test_shared_files_make_every_shot_stale(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            doc = whatif(d)
            SC.init(doc)
            SC.pass_all(doc, ["all"])
            (d / "episode" / "parts.tsx").write_text("export const X = 1;\n")
            msg = self.gate_msg(F.load(d))
            for s in ("S1", "S2", "S3"):
                self.assertIn(f"{s} stale", msg)

    def test_other_films_not_gated(self):
        with FakeEngine() as tmp:
            doc = F.load(make_film(tmp))
            SC.gate(doc)                                                            # no method: never refused

    def test_bad_marks(self):
        with FakeEngine() as tmp:
            doc = whatif(make_film(tmp))
            with self.assertRaises(F.RmError):
                SC.pass_all(doc, ["S1"])                                            # not initialised
            SC.init(doc)
            for args in (("S9", "light", "pass"), ("S1", "glow", "pass"), ("S1", "light", "ok")):
                with self.assertRaises(F.RmError, msg=str(args)):
                    SC.set_point(doc, *args)


if __name__ == "__main__":
    unittest.main()
