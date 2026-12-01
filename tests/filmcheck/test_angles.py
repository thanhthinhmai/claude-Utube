"""qc angles (specs/043 T013, T021): the four planted errors, a clean film, exceptions, the render gate, speed, and
angles suggest on synthetic films (no AE or Blender)."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import angles, tiers  # noqa: E402
import anglesynth as syn  # noqa: E402

TWO = ["mom", "kid"]


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="angles."))
        self._env = os.environ.pop("STUDIO_JOB", None)
        os.environ["STUDIO_ROOT"] = str(self.root)
        syn.style(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        if self._env is not None:
            os.environ["STUDIO_JOB"] = self._env

    def rules(self, r, sev="block"):
        return sorted((i["cut"], i["rule"]) for i in r["issues"] if i["severity"] == sev)


class Check(Base):
    def test_clean_film(self):
        d = syn.make(self.root, "clean", [("S1", "wide", TWO), ("S2", "ots_kid", TWO), ("S3", "ots_mom", ["kid", "mom"]),
                                          ("S4", "single_mom", ["mom"]), ("S5", "ots_mom", ["kid", "mom"]),
                                          ("S6", "two", TWO)], style="sty", last_frames=200)
        r = angles.check(d)
        self.assertEqual(self.rules(r), [])
        self.assertTrue(r["pass"])
        self.assertFalse(r["map_missing"])

    def test_four_planted_errors(self):
        # cut_180 at S2>S3; S3 resets the line; cut_jump at S4>S5
        d = syn.make(self.root, "bad", [("S1", "wide", TWO), ("S2", "ots_kid", TWO),
                                        ("S3", "reverse", TWO, {"line_reset": True}), ("S4", "two", TWO),
                                        ("S5", "two_near", TWO)], style="sty")
        r = angles.check(d)
        self.assertEqual(self.rules(r), [("S2>S3", "cut_180"), ("S4>S5", "cut_jump")])
        self.assertEqual([i["t"] for i in r["issues"]], [6.0, 12.0])
        # eyeline: three people, the pair changes, the kid's gaze crosses the screen
        cast = dict(syn.CAST, dad={"at": [0.9, 4.0], "face": [0, -1], "h": 1.7})
        scenes = [{"id": "B", "set": "kitchen", "shots": ["S1", "S2"], "cast": cast}]
        d2 = syn.make(self.root, "eye", [("S1", "two", ["mom", "kid"]), ("S2", "dad_view", ["kid", "dad"])],
                      extra_scenes=scenes, style="sty")
        self.assertEqual(self.rules(angles.check(d2)), [("S1>S2", "eyeline_flip")])
        # a run of six same-size shots: a grammar warning, not a block
        d3 = syn.make(self.root, "run", [(f"S{i}", v, TWO) for i, v in
                                         enumerate(["wide", "two", "reverse", "two", "reverse", "two"], 1)],
                      plan_extra={f"S{i}": {} for i in range(1, 7)}, style="sty")
        for i in range(1, 7):
            b = json.loads((d3 / "blocking.json").read_text())
            b["shots"][f"S{i}"]["line_reset"] = True
            (d3 / "blocking.json").write_text(json.dumps(b))
        r3 = angles.check(d3)
        self.assertEqual(self.rules(r3), [])
        self.assertIn("grammar_run", [w["rule"] for w in r3["warnings"]])

    def test_same_view_other_size_is_not_a_jump(self):
        d = syn.make(self.root, "zoom", [("S1", "two", TWO), ("S2", "two", TWO)], sizes=["wide", "med"], style="sty")
        self.assertEqual(self.rules(angles.check(d)), [])

    def test_exception_gate_and_job(self):
        d = syn.make(self.root, "g", [("S1", "ots_kid", TWO), ("S2", "reverse", TWO)], style="sty")
        self.assertEqual(len(angles.gate(d)), 1)                       # not run yet
        angles.run(d)
        self.assertIn("cut_180", angles.gate(d)[0])
        os.environ["STUDIO_JOB"] = "j-1"
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(d, "S2", "cut_180", "deliberate")
        del os.environ["STUDIO_JOB"]
        tiers.add_exception(d, "S2", "cut_180", "deliberate disorientation")
        r = angles.recompute(d)
        self.assertTrue(r["pass"])
        self.assertEqual(r["issues"][0]["excepted"]["reason"], "deliberate disorientation")
        self.assertEqual(angles.gate(d), [])
        b = json.loads((d / "blocking.json").read_text())
        b["shots"]["S2"]["view"] = "two"
        (d / "blocking.json").write_text(json.dumps(b))
        self.assertIn("changed", angles.gate(d)[0])

    def test_no_blocking_grammar_only(self):
        d = syn.make(self.root, "old", [("S1", "wide", TWO), ("S2", "two", TWO)], sizes=["wide", "med"], style="sty")
        (d / "blocking.json").unlink()
        r = angles.check(d)
        self.assertTrue(r["map_missing"])
        self.assertEqual(angles.gate(d), [])

    def test_sixty_shots_fast(self):
        views = ["wide", "ots_kid", "ots_mom", "single_mom", "ots_mom", "two"]
        rows = [(f"S{i}", views[i % 6], TWO if views[i % 6] != "single_mom" else ["mom"]) for i in range(1, 61)]
        d = syn.make(self.root, "long", rows, style="sty")
        t = time.time()
        angles.check(d)
        self.assertLess(time.time() - t, 10)


class Suggest(Base):
    def test_sequence_passes_qc_and_follows_grammar(self):
        d = syn.make(self.root, "sug", [(f"S{i}", "two", TWO) for i in range(1, 9)], style="sty")
        o = angles.suggest(d)
        self.assertEqual(len(o["shots"]), 8)
        for s, r in o["shots"].items():
            self.assertTrue(2 <= len(r["options"]) <= 3, s)
            self.assertTrue(r["options"][0]["star"])
            self.assertTrue(r["options"][0]["why"])
        stars = [o["shots"][f"S{i}"]["options"][0] for i in range(1, 9)]
        self.assertIn(stars[0]["size"], ("wide", "huge"))              # a scene opens wide
        self.assertIn(stars[-1]["size"], ("wide", "huge"))             # the film ends wide
        self.assertTrue(all(s["height"] == "eye" or s["size"] == "huge" for s in stars))
        for s in o["shots"]:
            angles.choose(d, s, 1)
        r = angles.check(d)
        self.assertEqual(self.rules(r), [])
        plan = json.loads((d / "film.json").read_text())["shot_plan"]
        self.assertEqual(plan["S2"]["angle"]["by"], "claude")
        self.assertEqual(plan["S2"]["size"], plan["S2"]["angle"]["size"])
        blk = json.loads((d / "blocking.json").read_text())
        self.assertEqual(blk["shots"]["S2"]["intent"], TWO)            # what the writer asked for is kept

    def test_owner_choice_is_kept_and_refused_in_a_job(self):
        d = syn.make(self.root, "own", [("S1", "wide", TWO), ("S2", "two", TWO), ("S3", "two", TWO)], style="sty")
        angles.suggest(d)
        os.environ["STUDIO_JOB"] = "j-2"
        with self.assertRaises(angles.AnglesError):
            angles.choose(d, "S2", 2, by="owner")
        del os.environ["STUDIO_JOB"]
        picked = angles.choose(d, "S2", 2, by="owner")
        o = angles.suggest(d)
        self.assertEqual((o["shots"]["S2"]["options"][0]["view"], o["shots"]["S2"]["options"][0]["size"]),
                         (picked["view"], picked["size"]))

    def test_no_grammar_is_an_error(self):
        d = syn.make(self.root, "ng", [("S1", "wide", TWO), ("S2", "two", TWO)], style="nostyle")
        with self.assertRaises(angles.AnglesError) as e:
            angles.suggest(d)
        self.assertIn("grammar.json", str(e.exception))

    def test_set_that_cannot_render_uses_plates_only(self):
        d = syn.make(self.root, "pl", [(f"S{i}", "two", TWO) for i in range(1, 5)], style="sty")
        b = json.loads((d / "blocking.json").read_text())
        b["sets"]["kitchen"]["can_render"] = False
        (d / "blocking.json").write_text(json.dumps(b))
        o = angles.suggest(d)
        for r in o["shots"].values():
            self.assertTrue(all(x["view"] in syn.VIEWS for x in r["options"]))


if __name__ == "__main__":
    unittest.main()
