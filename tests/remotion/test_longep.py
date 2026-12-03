"""A long What If episode (specs/049): chapters, voice by chapter (estimate, split, onset fix, join), chapter ranges,
the self-check by chapter, the mood bed, still holds, the stage's chapter links, fix on a long timeline."""
import json
import os
import unittest
import urllib.error
from pathlib import Path

import numpy as np

from rmfake import FakeEngine, make_film, F

import longep as L  # noqa: E402
import selfcheck as SC  # noqa: E402
import stage  # noqa: E402
import cli  # noqa: E402

SR = L.SR


def long_film(tmp, chapters=(("C01", 1), ("C02", 3), ("C03", 4)), shots=None, texts=None):
    shots = shots or (("S1", 0, 90), ("S2", 90, 200), ("S3", 200, 330), ("S4", 330, 450))
    d = make_film(tmp, shots=shots)
    doc = json.loads((d / "film.json").read_text())
    doc["method"] = "whatif"
    (d / "film.json").write_text(json.dumps(doc))
    texts = texts or {c: f"Câu một của {c}. Câu hai của {c}!" for c, _ in chapters}
    ep = {"slug": "demo", "chapters": [{"id": c, "beat": b, "title": c} for c, b in chapters],
          "script": [{"chapter": c, "text": texts[c]} for c, _ in chapters], "voice": {"model": "eleven_v3"}}
    (d / "episode" / "episode.json").write_text(json.dumps(ep, ensure_ascii=False))
    return d


def tone(secs, lead=0.0, f=220.0):
    t = np.arange(int(secs * SR)) / SR
    x = 0.5 * np.sin(2 * np.pi * f * t)
    x[: int(lead * SR)] = 0
    return x


def fake_voice(doc, calls, fail=None):
    """A stand-in for wi/voice.py: writes what it writes, a tone per chapter with 0.3 s of silence before each
    sentence counted into the first word, like eleven_v3."""
    def run(sub):
        calls.append(sub)
        u = next(u for u in L.units(doc) if u["slug"] == sub)
        d = u["dir"]
        if fail and u["uid"] == fail:
            return 1
        meta = d / "out" / "voice_meta.json"
        fresh = not L.cached(u)
        if fresh:
            x = np.concatenate([tone(1.0, lead=0.3), tone(1.0, lead=0.3)])
            L.write_wav(d / "public" / "voice_raw.mp3", x)            # ffmpeg reads it by content
            words = [{"w": "Câu", "s": 0.0, "e": 0.6, "p": ""}, {"w": "một", "s": 0.6, "e": 1.0, "p": "."},
                     {"w": "Câu", "s": 1.0, "e": 1.6, "p": ""}, {"w": "hai", "s": 1.6, "e": 2.0, "p": "!"}]
            (d / "out" / "words_raw.json").write_text(json.dumps(words))
            meta.write_text(json.dumps({"sig": u["sig"], "chars": u["chars"]}))
        words = json.loads((d / "out" / "words_raw.json").read_text())
        if fresh:                                                     # stops at the history 401: no voice.wav yet
            (d / "public" / "voice.wav").unlink(missing_ok=True)
            return 1
        L.write_wav(d / "public" / "voice.wav", tone(words[-1]["e"]))
        (d / "episode" / "words.json").write_text(json.dumps(words))
        return 0                                      # the history 401 after the audio is saved
    return run


class Chapters(unittest.TestCase):
    def test_validate(self):
        ep = {"chapters": [{"id": "C01", "beat": 1}, {"id": "C02", "beat": 3}],
              "script": [{"chapter": "C01", "text": "a"}, {"chapter": "C02", "text": "b"}]}
        self.assertEqual(L.validate(ep), [])
        bad = {"chapters": [{"id": "C1", "beat": 2}, {"id": "C02", "beat": 1}, {"id": "C02", "beat": 9}],
               "script": [{"chapter": "C02", "text": "a"}, {"chapter": "C09", "text": "b"}]}
        errs = " | ".join(L.validate(bad))
        for want in ("C and two digits", "beats never go back", "C02 twice", "must be 1 to 7", "C09"):
            self.assertIn(want, errs)
        apart = {"chapters": [{"id": "C01", "beat": 1}, {"id": "C02", "beat": 2}],
                 "script": [{"chapter": "C01", "text": "a"}, {"chapter": "C02", "text": "b"}, {"chapter": "C01", "text": "c"}]}
        self.assertIn("not together", " ".join(L.validate(apart)))
        self.assertEqual([L.mood_of({"beat": b}) for b in (1, 3, 4, 6, 7)], ["fun", "fun", "dark", "dark", "climax"])
        self.assertEqual(L.mood_of({"beat": 4, "mood": "curious"}), "curious")

    def test_split_long(self):
        blocks = [{"text": " ".join(f"Câu số {i} dài vừa phải để đếm ký tự." for i in range(300))}]
        parts = L.split_long(blocks, 4500)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p[0]["text"]) <= 4500 for p in parts))
        self.assertTrue(all(p[0]["text"].endswith(".") for p in parts))
        self.assertEqual(" ".join(p[0]["text"] for p in parts), blocks[0]["text"])
        self.assertEqual(L.split_long([{"text": "Ngắn."}]), [[{"text": "Ngắn."}]])

    def test_chapter_ranges(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            rows = [{"id": "C01", "beat": 1, "title": "", "mood": "fun", "s": 0.0, "e": 3.4},
                    {"id": "C02", "beat": 3, "title": "", "mood": "fun", "s": 3.85, "e": 8.0},
                    {"id": "C03", "beat": 4, "title": "", "mood": "dark", "s": 8.45, "e": 15.0}]
            L.chapters_file(doc).write_text(json.dumps(rows))
            r = L.chapter_ranges(doc)                      # S2 starts at 3.0 s, S3 at 6.67 s, S4 at 11 s
            self.assertEqual({c: v["shots"] for c, v in r.items()}, {"C01": ["S1", "S2"], "C02": ["S3"], "C03": ["S4"]})
            self.assertEqual(L.chapter_at(rows, 3.6), "C01")           # the gap belongs to the chapter before
            self.assertEqual(L.shot_chapters(doc)["S4"], "C03")


class Voice(unittest.TestCase):
    def test_estimate_read_fix_join(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            calls = []
            run = fake_voice(doc, calls)
            self.assertEqual(L.voice(doc, False, None, run), 1)        # no --yes: nothing read
            self.assertEqual(calls, [])
            self.assertEqual(L.voice(doc, True, None, run), 0)
            self.assertEqual(calls[:3], ["demo--c01", "demo--c02", "demo--c03"])
            raw = json.loads((d / "chapters" / "C01" / "out" / "words_raw.json").read_text())
            self.assertAlmostEqual(raw[0]["s"], 0.3, delta=0.02)        # onset moved past the silence
            self.assertAlmostEqual(raw[2]["s"], 1.3, delta=0.02)
            self.assertEqual(raw[1]["s"], 0.6)                          # not a sentence start: unchanged
            self.assertTrue((d / "chapters" / "C01" / "out" / "words_raw.orig.json").is_file())
            self.assertEqual(L.fix_onsets(d / "chapters" / "C01"), 0)    # fixed once
            words = json.loads((d / "episode" / "words.json").read_text())
            starts = [w["s"] for w in words]
            self.assertEqual(starts, sorted(starts))
            self.assertEqual(len(words), 12)
            rows = json.loads((d / "episode" / "chapters.json").read_text())
            self.assertEqual([r["id"] for r in rows], ["C01", "C02", "C03"])
            self.assertEqual([r["mood"] for r in rows], ["fun", "fun", "dark"])
            each = [r["e"] - r["s"] for r in rows]
            total = L.read_wav(d / "public" / "voice.wav").size / SR
            self.assertAlmostEqual(total, sum(each) + 2 * 0.45, delta=0.01)
            self.assertAlmostEqual(rows[1]["s"], rows[0]["e"] + 0.45, delta=0.001)
            self.assertAlmostEqual(words[4]["s"], rows[1]["s"] + raw[0]["s"], delta=0.01)
            costs = json.loads((d / "out" / "costs-long.json").read_text())
            self.assertEqual([c["chapter"] for c in costs], ["C01", "C02", "C03"])
            # edit one chapter: only it is read again
            ep = json.loads((d / "episode" / "episode.json").read_text())
            ep["script"][1]["text"] = "Câu mới của C02. Câu hai!"
            (d / "episode" / "episode.json").write_text(json.dumps(ep, ensure_ascii=False))
            plan = L.voice_plan(doc)
            self.assertEqual([u["cached"] for u in plan], [True, False, True])
            calls.clear()
            self.assertEqual(L.voice(doc, True, None, run), 0)
            self.assertEqual(calls[0], "demo--c02")
            self.assertNotIn("demo--c01", calls)

    def test_failure_keeps_chapters_read(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            calls = []
            self.assertEqual(L.voice(doc, True, None, fake_voice(doc, calls, fail="C02")), 3)
            self.assertTrue((d / "chapters" / "C01" / "out" / "voice_meta.json").is_file())
            self.assertFalse((d / "episode" / "chapters.json").exists())
            calls.clear()
            self.assertEqual(L.voice(doc, True, None, fake_voice(doc, calls)), 0)
            self.assertEqual(calls[0], "demo--c02")

    def test_only(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            calls = []
            self.assertEqual(L.voice(doc, True, ["C02"], fake_voice(doc, calls)), 1)   # others not read: no join
            self.assertEqual(calls, ["demo--c02"])
            with self.assertRaises(F.RmError):
                L.voice(doc, True, ["C09"], fake_voice(doc, calls))

    def test_stage_links(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            (d / "episode" / "index.tsx").write_text("export const demo = defineEpisode({});\n")
            rm = stage.build(d, "demo")
            sub = stage.link_chapter(d, "demo", "C02")
            self.assertEqual(sub, "demo--c02")
            self.assertEqual((rm / "src" / "episodes" / sub).resolve(), (d / "chapters" / "C02" / "episode").resolve())
            self.assertEqual((rm / "out" / sub).resolve(), (d / "chapters" / "C02" / "out").resolve())
            stage.build(d, "demo")                                      # a chapter of the film stays linked
            self.assertTrue((rm / "public" / sub).is_symlink())
            import shutil
            shutil.rmtree(d / "chapters" / "C02")
            stage.build(d, "demo")                                      # gone from the film: unlinked
            self.assertFalse((rm / "public" / sub).is_symlink())


class SelfCheckByChapter(unittest.TestCase):
    def test_summary_pass_gate(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            L.chapters_file(doc).write_text(json.dumps([
                {"id": "C01", "beat": 1, "title": "", "mood": "fun", "s": 0.0, "e": 5.0},
                {"id": "C02", "beat": 3, "title": "", "mood": "fun", "s": 5.4, "e": 10.0},
                {"id": "C03", "beat": 4, "title": "", "mood": "dark", "s": 10.5, "e": 15.0}]))
            SC.init(doc)
            old, F.ROOT = F.ROOT, tmp
            self.addCleanup(setattr, F, "ROOT", old)
            cwd = os.getcwd()
            os.chdir(tmp)
            self.addCleanup(os.chdir, cwd)
            self.assertEqual(cli.main(["selfcheck", "demo", "--pass", "C02"]), 1)
            rows = SC.status(doc)
            self.assertEqual([s for s, st, _, _ in rows if st == "pass"], ["S3"])
            summ = SC.chapter_summary(doc, rows)
            self.assertEqual([(c, a, n) for c, a, n, _ in summ], [("C01", 0, 2), ("C02", 1, 1), ("C03", 0, 1)])
            with self.assertRaises(F.RmError) as c:
                SC.gate(doc)
            self.assertIn("C01: 2 shots (S1, S2)", c.exception.message)
            self.assertIn("C03: 1 shots (S4)", c.exception.message)
            self.assertEqual(cli.main(["selfcheck", "demo", "--chapter", "C02"]), 0)    # this chapter passes
            self.assertEqual(cli.main(["selfcheck", "demo", "--pass", "C01,C03"]), 0)
            SC.gate(doc)


class Music(unittest.TestCase):
    ROWS = [{"id": "C01", "mood": "fun", "s": 0.0, "e": 40.0}, {"id": "C02", "mood": "dark", "s": 40.45, "e": 85.0},
            {"id": "C03", "mood": "dark", "s": 85.45, "e": 120.0}, {"id": "C04", "mood": "fun", "s": 120.45, "e": 170.0},
            {"id": "C05", "mood": "climax", "s": 170.45, "e": 215.0}]

    def clips(self):
        return {m: tone(90.0, f=f) for m, f in (("fun", 300.0), ("dark", 110.0), ("climax", 520.0))}

    @staticmethod
    def freq(x):
        sp = np.abs(np.fft.rfft(x))
        return np.fft.rfftfreq(len(x), 1 / SR)[int(np.argmax(sp))]

    def test_bed(self):
        clips = self.clips()
        y, plan = L.bed(self.ROWS, clips, 0.0, 216.0)
        self.assertEqual(len(y), int(216.0 * SR))
        self.assertEqual([p["mood"] for p in plan], ["fun", "dark", "fun", "climax"])     # C02+C03 are one run
        for r in self.ROWS:                                           # each chapter sounds its mood
            mid = (r["s"] + r["e"]) / 2
            f = self.freq(y[int((mid - 1) * SR): int((mid + 1) * SR)])
            self.assertAlmostEqual(f, {"fun": 300, "dark": 110, "climax": 520}[r["mood"]], delta=2)
        self.assertGreater(plan[2]["from"], 30)                       # fun goes on from where it stopped
        self.assertTrue(all(p["loops"] <= 1 for p in plan))           # never more than twice through in a row
        at = int(40.45 * SR)                                          # a crossfade at the change: both sound
        w = y[at - int(0.4 * SR): at + int(0.4 * SR)]
        sp = np.abs(np.fft.rfft(w))
        fr = np.fft.rfftfreq(len(w), 1 / SR)
        self.assertGreater(sp[np.argmin(np.abs(fr - 300))], 0.1 * sp.max())
        self.assertGreater(sp[np.argmin(np.abs(fr - 110))], 0.1 * sp.max())
        self.assertLess(np.abs(np.diff(y)).max(), 0.1)                # no click
        s1 = L.bed_sig(plan, {"fun": "a.mp3"}, 0.0, 216.0)
        _, plan2 = L.bed(self.ROWS[:4], clips, 0.0, 216.0)
        self.assertNotEqual(s1, L.bed_sig(plan2, {"fun": "a.mp3"}, 0.0, 216.0))

    def test_music_paid_flag_and_refusal(self):
        with FakeEngine() as tmp:
            d = long_film(tmp)
            doc = F.load(d)
            ep = json.loads((d / "episode" / "episode.json").read_text())
            ep["sound"] = {"moods": {"fun": ["light pizzicato", 20], "dark": ["low drone", 20]}}
            (d / "episode" / "episode.json").write_text(json.dumps(ep))
            L.chapters_file(doc).write_text(json.dumps([dict(r, mood=m) for r, m in zip(self.ROWS[:3], ("fun", "fun", "dark"))]))
            got = []

            def gen(p, s, fb):
                got.append(p)
                L.write_wav(Path(os.environ["STUDIO_DATA"]) / "t.wav", tone(s, f=200 if "pizz" in p else 90))
                return (Path(os.environ["STUDIO_DATA"]) / "t.wav").read_bytes()
            self.assertEqual(L.music(doc, dry=True, gen=gen), 0)
            self.assertEqual(L.music(doc, paid=False, gen=gen), 1)
            self.assertEqual(got, [])

            def refuse(p, s, fb):
                raise urllib.error.HTTPError("u", 402, "payment", {}, None)
            self.assertEqual(L.music(doc, paid=True, gen=refuse), 3)
            doc["timeline"]["total"] = 150 * 30
            self.assertEqual(L.music(doc, paid=True, gen=gen), 0)
            self.assertEqual(len(got), 2)
            ep = json.loads((d / "episode" / "episode.json").read_text())
            name = ep["sound"]["music"]["clip"]
            self.assertEqual(name, "bed_demo")
            prompt, secs = ep["sound"]["clips"][name]
            self.assertTrue(L.clip_path(name, prompt, secs).is_file())   # where wi/sfx.py looks
            self.assertEqual(L.music(doc, paid=False, gen=gen), 0)        # clips in the library: free


class Holds(unittest.TestCase):
    def test_still_windows(self):
        d = [2.0] * 8 + [0.1] * 14 + [3.0] * 4 + [0.2] * 6 + [1.5] * 3
        self.assertEqual(L.still_windows(d, fps=4), [(2.0, 3.5)])
        self.assertEqual(L.still_windows([1.0] * 40, fps=4), [])


class Report(unittest.TestCase):
    def test_report_and_long_fix(self):
        with FakeEngine() as tmp:
            n = 200                                                  # 200 shots of 3 s: a 10 minute timeline
            shots = tuple((f"S{i + 1}", i * 90, (i + 1) * 90) for i in range(n))
            d = long_film(tmp, shots=shots)
            doc = F.load(d)
            r = L.report(doc)
            self.assertEqual((r["seconds"], r["shots"], r["chapters"]), (600.0, 200, 3))
            self.assertAlmostEqual(r["opening_cuts_per_min"], 19.3, delta=0.1)
            self.assertAlmostEqual(r["rest_cuts_per_min"], 20.0, delta=0.1)
            self.assertTrue((d / "out" / "report-long.json").is_file())
            rows = F.ranges(doc, ["S150", "S151"])                   # fix finds a few shots of a long timeline
            self.assertEqual([(s, a) for s, a, _ in rows], [("S150", 149 * 90), ("S151", 150 * 90)])


if __name__ == "__main__":
    unittest.main()
