"""specs/045 US5 (T047): a sound for a word lands at the word's end + 4–6 frames (default 5) and never on the next
word (no gap → +4 and warn "no_gap"); the mix report marks words where the voice is under 3 dB over sounds + music.
Synthetic signals only — no Sonniss sound and no model ever (the fake library of soundfix is made of tones)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
sys.path.insert(0, str(HERE))

import soundfilm  # noqa: E402
import soundfix  # noqa: E402
from filmcheck import soundlib, soundmix, soundplan  # noqa: E402

FPS = 30.0
WS = [["a", 0.0, 0.2], ["boom", 0.2, 0.5], ["then", 1.0, 1.3], ["crash", 1.3, 1.6], ["now", 1.65, 1.9]]


class AfterWord(unittest.TestCase):
    def test_default_and_clamp(self):
        t, n, w = soundplan._after_word(WS, "boom", FPS, None)
        self.assertEqual((n, w), (5, None))
        self.assertAlmostEqual(t, 0.5 + 5 / FPS)
        self.assertEqual(soundplan._after_word(WS, "boom", FPS, 9)[1], 6)     # clamped to 4–6
        self.assertEqual(soundplan._after_word(WS, "boom", FPS, 1)[1], 4)
        self.assertEqual(soundplan._after_word(WS, "Boom!", FPS, 6)[1], 6)

    def test_never_on_the_next_word(self):
        ws = [["boom", 0.2, 0.5], ["next", 0.5 + 5.5 / FPS, 1.0]]               # room for 5 frames, not 6
        t, n, w = soundplan._after_word(ws, "boom", FPS, 6)
        self.assertEqual((n, w), (5, None))
        self.assertLess(t, ws[1][1])

    def test_no_gap(self):
        t, n, w = soundplan._after_word(WS, "crash", FPS, None)                # next word 1.5 frames later
        self.assertEqual((n, w), (4, "no_gap"))
        self.assertAlmostEqual(t, 1.6 + 4 / FPS)
        self.assertEqual(soundplan._after_word(WS, "nope", FPS, None), (None, None, None))

    def test_last_word(self):
        self.assertEqual(soundplan._after_word(WS, "now", FPS, None)[1:], (5, None))


class Resolve(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {"STUDIO_DATA": str(t / "data"), "STUDIO_ROOT": str(t / "repo"),
                                                "FREESOUND_API_KEY": ""})
        self.env.start()
        self.noenv = mock.patch("filmcheck.eleven.load_env", return_value={})
        self.noenv.start()
        (t / "repo" / "references").mkdir(parents=True)
        soundlib.add_root(soundfix.make(t / "Sonniss" / "GDC2024"))
        soundlib.index()
        self.d = soundfilm.make(t / "films" / "f1")

    def tearDown(self):
        self.noenv.stop()
        self.env.stop()
        self.tmp.cleanup()

    def whatif(self):
        f = self.d / "film.json"
        doc = json.loads(f.read_text())
        doc["method"] = "whatif"
        f.write_text(json.dumps(doc))

    def cue(self, cid):
        return next(c for c in soundplan.resolve(self.d)["cues"] if c["id"] == cid)

    def test_rule_only_for_whatif_films(self):
        soundplan.add_cue(self.d, "S1", "glass", {"line": "l01", "word": "breaks.", "offset_f": 0}, "bottle smash")
        old = self.cue("c01")                                                  # old film: the word's start, as before
        self.assertAlmostEqual(old["at"], 0.3 + 0.5, delta=1 / FPS)
        self.assertNotIn("offset_used", old)
        self.whatif()
        c = self.cue("c01")                                                    # last word of l01: end 0.9 + 5 f
        self.assertAlmostEqual(c["at"], 0.3 + 0.9 + 5 / FPS, delta=0.5 / FPS)
        self.assertEqual((c["offset_used"], c["warn"]), (5, None))

    def test_no_gap_warns_in_the_plan_and_check(self):
        self.whatif()
        soundplan.add_cue(self.d, "S1", "glass", {"line": "l01", "word": "window", "offset_f": 0}, "bottle smash")
        c = self.cue("c01")                                                    # "breaks." starts as "window" ends
        self.assertEqual((c["offset_used"], c["warn"]), (4, "no_gap"))
        r = soundmix.check(self.d)
        self.assertEqual(r["no_gap"], ["c01"])
        self.assertFalse(r["report"])
        self.assertFalse(r["ok"])                                             # no mix yet


try:
    import numpy as np
except ImportError:                                                            # pragma: no cover
    np = None


@unittest.skipUnless(np is not None, "needs numpy")
class Margin(unittest.TestCase):
    SR = 48000

    def sig(self, secs, hz, amp):
        t = np.arange(int(secs * self.SR)) / self.SR
        return amp * np.sin(2 * np.pi * hz * t)

    def test_margins(self):
        voice = np.zeros(int(2.0 * self.SR))
        voice[:self.SR] = self.sig(1.0, 220, 0.3)                              # a word 0.0–1.0 s
        voice[self.SR:] = self.sig(1.0, 260, 0.3)                              # a word 1.0–2.0 s
        bed = np.concatenate([self.sig(1.0, 90, 0.03),                         # −20 dB under the voice: fine
                              self.sig(1.0, 90, 0.25)])                        # ~1.6 dB under: too loud
        words = [{"line": "l01", "word": "quiet", "t0": 0.0, "t1": 1.0},
                 {"line": "l01", "word": "loud", "t0": 1.0, "t1": 2.0}]
        r = soundmix.margins(np.stack([voice, voice], 1), np.stack([bed, bed], 1), words, sr=self.SR)
        self.assertEqual([w["word"] for w in r["words"]], ["quiet", "loud"])
        self.assertAlmostEqual(r["words"][0]["margin_db"], 20.0, delta=0.3)
        self.assertAlmostEqual(r["words"][1]["margin_db"], 1.6, delta=0.3)
        self.assertEqual([w["word"] for w in r["low"]], ["loud"])
        self.assertFalse(r["ok"])
        r = soundmix.margins(voice, np.zeros_like(voice), words[:1], sr=self.SR)    # silence under the voice
        self.assertTrue(r["ok"])
        self.assertEqual(r["words"][0]["margin_db"], 99.0)

    def test_report_through_check(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "sound").mkdir()
            rep = {"words": [{"line": "l01", "word": "x", "t": 0.1, "voice_db": -12, "bed_db": -13, "margin_db": 1.0}]}
            rep["low"] = rep["words"]
            (d / "sound" / "mix_report.json").write_text(json.dumps(rep))
            with mock.patch.object(soundplan, "resolve", return_value={"cues": []}), \
                    mock.patch.object(soundplan, "after_word_rule", return_value=True):
                r = soundmix.check(d)
            self.assertEqual((r["report"], len(r["low"]), r["ok"]), (True, 1, False))


if __name__ == "__main__":
    unittest.main()
