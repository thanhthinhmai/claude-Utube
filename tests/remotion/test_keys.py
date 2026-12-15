"""specs/067 US4 (T022): word frames per shot, occurrences, the key-action rule (0–4 frames after the word), a missing
word, and a film without keys untouched; the plan check's rules and their owner-only exemption."""
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rmfake import make_film

import cli  # noqa: E402
import keys as K  # noqa: E402
from filmcheck import plancheck, tiers  # noqa: E402

# S1 = frames 0–29, S2 = 30–76 (as ifn-follow's kitchen: "You hand Mom a stack." starting at frame 30)
WORDS = [{"w": "A", "s": 0.0, "e": 0.1}, {"w": "hand,", "s": 0.4, "e": 0.6},
         {"w": "You", "s": 1.033, "e": 1.2}, {"w": "hand", "s": 1.267, "e": 1.4}, {"w": "Mom", "s": 1.533, "e": 1.7},
         {"w": "a", "s": 1.767, "e": 1.8}, {"w": "stack.", "s": 1.833, "e": 2.1}, {"w": "Hand", "s": 2.3, "e": 2.4}]


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.d = make_film(Path(self.td.name), "kf", shots=(("S1", 0, 30), ("S2", 30, 77)))
        (self.d / "episode" / "words.json").write_text(json.dumps(WORDS))

    def tearDown(self):
        self.td.cleanup()

    def keys(self, k):
        p = self.d / "episode" / "episode.json"
        ep = json.loads(p.read_text())
        ep["keys"] = k
        p.write_text(json.dumps(ep))


class ShotWords(Base):
    def test_frames_inside_shots_and_occurrences(self):
        tl, words = K.load(self.d)
        sw = K.shot_words(tl, words)
        self.assertEqual(sw["S1"], [{"w": "A", "n": 1, "f": 0}, {"w": "hand,", "n": 1, "f": 12}])
        self.assertEqual([(x["w"], x["n"], x["f"]) for x in sw["S2"]],
                         [("You", 1, 1), ("hand", 1, 8), ("Mom", 1, 16), ("a", 1, 23), ("stack.", 1, 25), ("Hand", 2, 39)])

    def test_words_command_writes_table(self):
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(cli.F, "film_dir", lambda n: self.d):
            self.assertEqual(cli.main(["words", "kf"]), 0)
        sw = json.loads((self.d / "episode" / "shot-words.json").read_text())
        self.assertEqual(sw["S2"][1], {"w": "hand", "n": 1, "f": 8})
        self.assertIn("hand@8", (self.d / "episode" / "shot-words.md").read_text())

    def test_wi_plan_writes_table_after_the_timeline(self):
        with contextlib.redirect_stdout(io.StringIO()), mock.patch.object(cli.F, "film_dir", lambda n: self.d), \
                mock.patch.object(cli, "wi", lambda doc, script, args, check=True: 0):
            self.assertEqual(cli.main(["wi", "kf", "plan"]), 0)
        self.assertTrue((self.d / "episode" / "shot-words.json").is_file())

    def test_words_command_without_words(self):
        (self.d / "episode" / "words.json").unlink()
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(cli.F, "film_dir", lambda n: self.d):
            self.assertEqual(cli.main(["words", "kf"]), 2)


class Rule(Base):
    def test_window_zero_to_four(self):
        for frame in (8, 10, 12):
            self.keys({"S2": [{"word": "hand", "frame": frame}]})
            self.assertEqual(K.check_film(self.d), [], frame)
        for frame, to in ((7, 10), (13, 10), (62, 10)):                 # SC-005: the kitchen stack at 62, "hand" at 8
            self.keys({"S2": [{"word": "hand", "frame": frame, "what": "stack up"}]})
            (i,) = K.check_film(self.d)
            self.assertEqual((i["rule"], i["shot"], i["word_frame"], i["frame"], i["to"]), ("rm_key_word", "S2", 8, frame, to))
            self.assertIn("move the key pose to frame 10", i["fix"])

    def test_occurrence(self):
        self.keys({"S2": [{"word": "hand", "n": 2, "frame": 41}]})           # "Hand" at 39, case and punctuation ignored
        self.assertEqual(K.check_film(self.d), [])
        self.keys({"S2": [{"word": "hand", "n": 3, "frame": 41}]})
        self.assertEqual(K.check_film(self.d)[0]["rule"], "rm_key_word_missing")

    def test_missing_word(self):
        self.keys({"S1": [{"word": "stack", "frame": 5}]})
        (i,) = K.check_film(self.d)
        self.assertEqual((i["rule"], i["shot"]), ("rm_key_word_missing", "S1"))

    def test_no_keys_nothing(self):
        self.assertEqual(K.check_film(self.d), [])
        self.assertEqual(plancheck.rm_key_issues(self.d, None), [])


class PlanRules(Base):
    def test_plan_issues_and_owner_exemption(self):
        self.keys({"S2": [{"word": "hand", "frame": 62}], "S1": [{"word": "truck", "frame": 3}]})
        shots = [{"id": "S1", "t0": 0.0, "t1": 1.0}, {"id": "S2", "t0": 1.0, "t1": 2.567}]
        iss = plancheck.rm_key_issues(self.d, shots)
        self.assertEqual(sorted((i["rule"], i["ref"]) for i in iss), [("rm_key_word", "S2"), ("rm_key_word_missing", "S1")])
        self.assertTrue(all(i["severity"] == "block" for i in iss))
        self.assertAlmostEqual([i for i in iss if i["ref"] == "S2"][0]["at"], round(1.0 + 62 / 30, 2))
        os.environ["STUDIO_JOB"] = "j1"
        try:
            with self.assertRaises(tiers.TierError):
                tiers.add_exception(self.d, "S2", "rm_key_word", "deliberate")
        finally:
            os.environ.pop("STUDIO_JOB")
        e = tiers.add_exception(self.d, "S2", "rm_key_word", "the owner wants it late")
        self.assertEqual(e.get("by"), "user")
        tiers.apply_exceptions(iss, tiers.load_exceptions(self.d))
        self.assertTrue([i for i in iss if i["ref"] == "S2"][0]["excepted"])


if __name__ == "__main__":
    unittest.main()
