"""specs/067 T005: lines per shot (largest share, also ≥ 0.3 s, markers by time, words-only fallback) and the step."""
import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from helpers import Project
from sl import lines, refset

DATA = Path(__file__).resolve().parent / "data" / "captions"
SHOTS = json.loads((DATA / "shots.json").read_text())["shots"]


class PerShot(unittest.TestCase):
    def test_largest_share_and_also(self):
        sents = [{"text": "A spans the cut.", "start": 1.5, "end": 3.0},      # 0.5 in S001, 1.0 in S002
                 {"text": "B barely crosses.", "start": 2.2, "end": 4.8}]     # 0.2 in S003: not named there
        out = lines.per_shot(SHOTS, sents, [])
        self.assertEqual(out["S002"]["said"], ["A spans the cut.", "B barely crosses."])
        self.assertEqual(out["S001"]["also"], ["A spans the cut."])
        self.assertEqual(out["S003"]["also"], [])
        self.assertEqual((out["S001"]["t0"], out["S001"]["t1"]), (0.0, 2.0))

    def test_markers_by_time(self):
        out = lines.per_shot(SHOTS, [], [{"kind": "music", "t": 4.7}, {"kind": "crying", "t": 8.0}])
        self.assertEqual(out["S003"]["markers"], [{"kind": "music", "t": 4.7}])
        self.assertEqual(out["S004"]["markers"], [{"kind": "crying", "t": 8.0}])
        self.assertEqual(out["S001"]["markers"], [])

    def test_words_only_split(self):
        ws = json.loads((DATA / "words.json").read_text())["words"]
        s = lines.from_words(ws)
        self.assertEqual([x["text"] for x in s],
                         ["You're 11 months old.", "Mom counts her money.", "She's 8 dollars short.", "Zebra lamp"])
        self.assertEqual((s[3]["start"], s[3]["end"]), (9.0, 9.6))

    def test_pause_splits(self):
        ws = [{"word": "one", "start": 0, "end": 0.3}, {"word": "two", "start": 1.0, "end": 1.2},
              {"word": "three", "start": 1.3, "end": 1.5}]
        self.assertEqual([x["text"] for x in lines.from_words(ws)], ["one", "two three"])


class Step(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        data = refset.new_set("lines-set", "videos", [])
        data["videos"].append({"id": "v01", "file": "v01.mp4", "state": "transcribed"})
        refset.save("lines-set", data)
        self.prof = refset.profile_dir("lines-set", "v01")
        self.prof.mkdir(parents=True)

    def tearDown(self):
        self.p.close()

    def run_step(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = lines.lines_set("lines-set", log=print)
        return code, buf.getvalue()

    def test_missing_shots_names_command(self):
        code, out = self.run_step()
        self.assertEqual(code, 3)
        self.assertIn("learn shots lines-set", out)

    def test_words_only_fallback(self):
        shutil.copy(DATA / "shots.json", self.prof / "shots.json")
        shutil.copy(DATA / "words.json", self.prof / "words.json")
        code, out = self.run_step()
        self.assertEqual(code, 0)
        self.assertIn("learn captions lines-set", out)
        ln = refset.read_json(self.prof / "lines.json")
        self.assertEqual(ln["S001"]["said"], ["You're 11 months old."])
        self.assertEqual(ln["S004"]["said"], ["Zebra lamp"])
        self.assertTrue(all(not x["markers"] for x in ln.values()))

    def test_from_captions(self):
        from sl import captions
        shutil.copy(DATA / "shots.json", self.prof / "shots.json")
        shutil.copy(DATA / "words.json", self.prof / "words.json")
        with redirect_stdout(io.StringIO()):
            captions.captions_set("lines-set", vtt_file=str(DATA / "auto.vtt"), log=print)
        code, _ = self.run_step()
        self.assertEqual(code, 0)
        ln = refset.read_json(self.prof / "lines.json")
        self.assertEqual(ln["S001"]["said"], ["You're 11 months old."])
        self.assertIn("Mom drops the quarters.", ln["S003"]["said"])
        self.assertEqual([m["kind"] for m in ln["S003"]["markers"]], ["music", "crying"])


if __name__ == "__main__":
    unittest.main()
