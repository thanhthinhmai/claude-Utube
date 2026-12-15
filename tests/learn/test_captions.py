"""specs/067 T004: VTT parsing (uploader, rolling automatic), markers, repeated lines, alignment on words.json; the step
with a recorded VTT (no network)."""
import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from helpers import Project
from sl import captions, refset

DATA = Path(__file__).resolve().parent / "data" / "captions"


def text(name):
    return (DATA / name).read_text(encoding="utf-8")


def whisper():
    return json.loads(text("words.json"))["words"]


class ParseAuto(unittest.TestCase):
    def setUp(self):
        self.words, self.rolling = captions.parse_vtt(text("auto.vtt"))
        self.sents, self.marks = captions.sentences(self.words)

    def test_rolling_detected_and_each_word_once(self):
        self.assertTrue(self.rolling)
        ws = [w["w"] for w in self.words]
        self.assertEqual(ws[:8], ["You're", "11", "months", "old.", "Mom", "counts", "her", "money."])
        self.assertEqual(ws.count("money."), 1)
        self.assertEqual(ws.count("quarters."), 1)

    def test_inline_word_times(self):
        t = {w["w"]: w["t"] for w in self.words}
        self.assertAlmostEqual(t["You're"], 0.28)
        self.assertAlmostEqual(t["months"], 1.039)

    def test_markers_out_of_text_with_time(self):
        self.assertEqual([m["kind"] for m in self.marks], ["music", "crying"])
        self.assertAlmostEqual(self.marks[0]["t"], 4.7)
        texts = [s["text"] for s in self.sents]
        self.assertIn("Mom drops the quarters.", texts)
        self.assertFalse(any("[" in s for s in texts))

    def test_speaker_change_splits_and_entities(self):
        texts = [s["text"] for s in self.sents]
        self.assertIn("Mom counts her money.", texts)
        self.assertIn("Ma'am, your baby's paying.", texts)
        self.assertFalse(any(">" in s or "&gt;" in s for s in texts))

    def test_repeated_line_kept_twice(self):
        texts = [s["text"] for s in self.sents]
        self.assertEqual(texts.count("No."), 2)
        self.assertIn("Mr. Fogarty bangs.", texts)          # Mr. does not end a sentence


class ParseManual(unittest.TestCase):
    def test_uploader_cues(self):
        words, rolling = captions.parse_vtt(text("manual.vtt"))
        self.assertFalse(rolling)
        sents, marks = captions.sentences(words)
        self.assertEqual([s["text"] for s in sents],
                         ["You're 11 months old.", "Mom counts her money.", "She's $8 short.", "She's $8 short."])
        self.assertEqual([m["kind"] for m in marks], ["snorts", "upbeat music"])
        self.assertGreaterEqual(sents[0]["start"], 0.3)
        self.assertLess(sents[1]["start"], 2.4)                # inside the first cue, spread by characters


class Align(unittest.TestCase):
    def test_aligned_and_unaligned(self):
        sents, _ = captions.sentences(captions.parse_vtt(text("manual.vtt"))[0])
        out = captions.align(sents, whisper())
        self.assertTrue(out[0]["aligned"])
        self.assertEqual((out[0]["start"], out[0]["end"]), (0.30, 1.80))
        self.assertEqual((out[1]["start"], out[1]["end"]), (1.92, 3.10))
        self.assertTrue(out[2]["aligned"])                    # "$8" matches the word "8"
        self.assertEqual(out[2]["start"], 3.20)
        self.assertFalse(out[3]["aligned"])                   # the repeat finds no words left: caption times kept
        self.assertEqual(out[3]["start"], sents[3]["start"])

    def test_words_that_do_not_match(self):
        out = captions.align([{"text": "Purple elephants sing loudly.", "start": 0.5, "end": 2.0}], whisper())
        self.assertFalse(out[0]["aligned"])
        self.assertEqual(out[0]["start"], 0.5)

    def test_norm(self):
        self.assertEqual(captions.norm("$1,000,"), "1000")
        self.assertEqual(captions.norm("You’re"), "you're")


class Step(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        data = refset.new_set("cap-set", "videos", [])
        data["videos"].append({"id": "v01", "file": "v01.mp4", "state": "transcribed"})
        refset.save("cap-set", data)
        self.prof = refset.profile_dir("cap-set", "v01")
        self.prof.mkdir(parents=True)

    def tearDown(self):
        self.p.close()

    def run_step(self, **kw):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = captions.captions_set("cap-set", log=print, **kw)
        return code, buf.getvalue()

    def test_no_words_names_command(self):
        code, out = self.run_step(vtt_file=str(DATA / "auto.vtt"))
        self.assertEqual(code, 3)
        self.assertIn("learn transcribe cap-set", out)

    def test_vtt_file_writes_captions(self):
        shutil.copy(DATA / "words.json", self.prof / "words.json")
        code, out = self.run_step(vtt_file=str(DATA / "auto.vtt"))
        self.assertEqual(code, 0)
        cap = refset.read_json(self.prof / "captions.json")
        self.assertEqual(cap["source"], "automatic")
        self.assertEqual(cap["lang"], "en")
        self.assertEqual(len(cap["markers"]), 2)
        self.assertTrue(cap["sentences"][0]["aligned"])
        self.assertIn("2 marker", out)
        self.assertTrue((self.prof / "captions.en.vtt").exists())

    def test_no_link_means_no_captions(self):
        shutil.copy(DATA / "words.json", self.prof / "words.json")
        code, out = self.run_step()
        self.assertEqual(code, 1)
        cap = refset.read_json(self.prof / "captions.json")
        self.assertEqual(cap["source"], "none")
        self.assertEqual(cap["sentences"], [])

    def test_fetch_prefers_uploader(self):
        self.assertEqual(captions._pick({"en-US": [{"ext": "vtt"}]}, "en", False), "en-US")
        self.assertEqual(captions._pick({"en": [{"ext": "vtt"}], "en-orig": [{"ext": "vtt"}]}, "en", True), "en-orig")
        self.assertIsNone(captions._pick({"fr": [{"ext": "vtt"}]}, "en", False))


if __name__ == "__main__":
    unittest.main()
