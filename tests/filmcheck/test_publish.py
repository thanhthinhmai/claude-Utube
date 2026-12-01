"""The publish pack (specs/011): chapters, subtitles, description, every check rule (T004, T006, T018; SC-002, SC-003,
SC-006). No browser: thumbnails here are plain pictures with a hand-written thumbs.json (test_thumbs draws real ones)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from filmcheck import publish, report  # noqa: E402

import samples  # noqa: E402

TMP = Path(__file__).resolve().parent / ".tmp"


def studio(*args):
    return subprocess.run(["sh", str(REPO / "bin" / "studio"), *map(str, args)], capture_output=True, text=True,
                          env={**os.environ, "STUDIO_LIB": "/nonexistent"})


def made(root, name="honey", **kw):
    d = samples.make_publish_film(root, name, **kw)
    samples.fake_thumbs(d)
    publish.build(d, None, draw=False)
    return d


def codes(result):
    return sorted({p.split(":")[0] for p in result["problems"]})


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TMP.mkdir(exist_ok=True)
        cls.root = Path(tempfile.mkdtemp(dir=TMP))
        cls.good = made(cls.root)

    def copy(self, name):
        dst = self.root / "films" / name
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(self.good, dst)
        (dst / f"{self.good.name}.mp4").rename(dst / f"{name}.mp4")
        return dst


class Pack(Base):
    def test_files(self):
        pub = self.good / "publish"
        for f in ("thumbnail-1.png", "thumbnail-2.png", "thumbnail-3.png", "thumbs.json", "titles.md", "description.md",
                  "subtitles.srt", "PUBLISH.md"):
            self.assertTrue((pub / f).is_file(), f)

    def test_good_pack_passes(self):
        r = publish.check(self.good)
        self.assertEqual(r["problems"], [])
        self.assertEqual(r["applicable"], {"chapters": True, "subtitles": True})

    def test_chapters_from_paragraph_starts(self):
        r = publish.check(self.good)
        ch = r["measures"]["chapters"]
        self.assertEqual(len(ch), 3)
        self.assertEqual(ch[0]["at"], 0.0)
        nar = json.loads((self.good / "narration.json").read_text())
        p3 = next(x["at"] for x in nar["lines"] if x["para"] == "P03")
        self.assertAlmostEqual(ch[1]["at"], p3)
        self.assertTrue(all(c["length"] >= 10 for c in ch))
        desc = (self.good / "publish" / "description.md").read_text()
        self.assertIn("0:00 The tomb", desc)
        self.assertIn(f"{publish.stamp(p3)} Too dry for germs", desc)

    def test_short_film_has_no_chapters(self):
        d = made(self.root, "short", seconds=25)
        r = publish.check(d)
        self.assertFalse(r["applicable"]["chapters"])
        self.assertNotIn("chapters", codes(r))
        self.assertNotIn("0:00", (d / "publish" / "description.md").read_text())

    def test_subtitles_match_script_and_timing(self):
        cues = publish.read_srt(self.good / "publish" / "subtitles.srt")
        text = " ".join(" ".join(c["lines"]) for c in cues)
        script = " ".join(s for _, ss in samples.PUB_PARAS for s in ss)
        self.assertEqual(text, script)
        words = json.loads((self.good / "voices" / "words.json").read_text())
        nar = json.loads((self.good / "narration.json").read_text())
        starts = [ln["at"] + words[ln["id"]][0][1] for ln in nar["lines"]]
        for c in cues:      # every cue starts with the first word of a line, here one line is one sentence (SC-006)
            self.assertLessEqual(min(abs(c["start"] - s) for s in starts), 0.3)
            self.assertLessEqual(len(c["lines"]), 2)
            self.assertTrue(all(publish.units(x) <= 42 for x in c["lines"]))
            self.assertTrue(1.0 - 1e-3 <= c["end"] - c["start"] <= 7.0 + 1e-3)

    def test_long_sentence_is_split(self):
        words = [[f"w{i}", i * 0.4, i * 0.4 + 0.35] for i in range(30)]
        text = " ".join(f"word{i}," if i == 14 else f"word{i}" for i in range(30)) + "."
        cues = publish._cues_for_line(text, words)
        self.assertGreater(len(cues), 1)
        self.assertEqual(" ".join(" ".join(c["lines"]) for c in cues), text)
        self.assertTrue(all(c["end"] - c["start"] <= 7.0 + 1e-3 for c in cues))

    def test_split_leaves_no_cue_too_short(self):        # a comma near the start must not make a 0.7 s cue
        text = ("In about three years, it bought nearly five billion dollars of Nvidia chips and hardware, "
                "which made it one of the biggest foreign customers of the company.")
        words = [[w, i * 0.33, i * 0.33 + 0.3] for i, w in enumerate(text.split())]
        cues = publish._cues_for_line(text, words)
        self.assertGreater(len(cues), 1)
        self.assertEqual(" ".join(" ".join(c["lines"]) for c in cues), text)
        self.assertTrue(all(c["end"] - c["start"] >= 1.0 - 1e-3 for c in cues), [(c["lines"], c["end"] - c["start"]) for c in cues])

    def test_split_when_the_recogniser_heard_fewer_words(self):   # "five billion" heard as "$5 billion"
        text = "In about three years, it bought nearly five billion dollars of Nvidia chips and hardware."
        heard = "In about three years, it bought nearly $5 billion dollars of Nvidia chips and hardware.".split()
        words = [[w, i * 0.4, i * 0.4 + 0.35] for i, w in enumerate(heard)]
        cues = publish._cues_for_line(text, words)
        for a, b in zip(cues, cues[1:]):
            self.assertGreaterEqual(b["start"] - a["start"], 1.0 - 1e-3, [c["lines"] for c in cues])

    def test_short_cue_joins_its_line(self):             # specs/046 FR-004: "Nothing." 0.3 s before the next sentence
        text = "Ms. Reyes smacks it twice. Nothing. You look at it for one second."
        ts = [0.0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0, 3.3, 3.6]
        words = [[w, t, t + 0.25] for w, t in zip(text.split(), ts)]
        raw = [dict(c, line=0, join=" ") for c in publish._cues_for_line(text, words)]
        self.assertTrue(any(c["lines"] == ["Nothing."] for c in raw), [c["lines"] for c in raw])
        cues = publish._merge_short(raw)
        self.assertFalse(any(" ".join(c["lines"]) == "Nothing." for c in cues), [c["lines"] for c in cues])
        self.assertEqual(" ".join(" ".join(c["lines"]) for c in cues), text)
        for a, b in zip(cues, cues[1:]):
            self.assertGreaterEqual(b["start"] - a["start"], 1.0 - 1e-3)

    def test_short_cue_takes_the_last_sentence_before(self):   # "…free throw. Twelve in a row." is full: rebalance
        cues = [{"start": 35.1, "end": 38.46, "lines": ["In gym, you work out the perfect angle",
                                                        "for a free throw from the line. Twelve in a row."], "line": 0, "join": " "},
                {"start": 38.65, "end": 39.1, "lines": ["Swish."], "line": 0, "join": " "},
                {"start": 39.28, "end": 40.4, "lines": ["Then everyone finds out."], "line": 1, "join": " "}]
        got = publish._merge_short(cues)
        self.assertEqual([" ".join(c["lines"]) for c in got],
                         ["In gym, you work out the perfect angle for a free throw from the line.", "Twelve in a row. Swish.",
                          "Then everyone finds out."])
        for a, b in zip(got, got[1:]):
            self.assertGreaterEqual(b["start"] - a["start"], 1.0 - 1e-3)

    def test_short_cue_alone_in_its_line_stays(self):    # FR-005: nothing in the same line to join, so it stays short
        cues = [{"start": 0.0, "end": 0.4, "lines": ["Swish."], "line": 0, "join": " "},
                {"start": 0.5, "end": 2.0, "lines": ["Then everyone finds out."], "line": 1, "join": " "}]
        self.assertEqual(publish._merge_short(cues), cues)

    def test_short_cue_too_long_to_join_stays(self):     # FR-005: joined text would not fit two lines of 42
        long = "an extremely long sentence that already fills two whole lines of the subtitle box"
        cues = [{"start": 0.0, "end": 0.4, "lines": ["Monday."], "line": 0, "join": " "},
                {"start": 0.5, "end": 4.0, "lines": publish.wrap(long), "line": 0, "join": " "}]
        self.assertEqual(publish._merge_short(cues), cues)

    def test_abbreviation_is_not_a_sentence_end(self):    # "U.S." stays with its sentence
        text = "U.S. investigators say she used her industry contacts and a chain of shell companies."
        words = [[w, i * 0.4, i * 0.4 + 0.35] for i, w in enumerate(text.split())]
        cues = publish._cues_for_line(text, words)
        self.assertNotEqual(cues[0]["lines"], ["U.S."])
        self.assertTrue(" ".join(cues[0]["lines"]).startswith("U.S. investigators"))

    def test_description_order_and_sources(self):
        desc = (self.good / "publish" / "description.md").read_text()
        i = [desc.index(x) for x in ("Archaeologists found", "A short look", "0:00", "Sources:", "#honey")]
        self.assertEqual(i, sorted(i))
        self.assertEqual(desc.count("https://example.org/acid"), 1)       # one line per source

    def test_fiction_and_provided_not_listed(self):
        d = self.copy("fiction")
        (d / "SOURCES.md").write_text('- [P01] "a tomb": fiction\n- [P02] "notes": Notes, 2024, provided:notes.pdf\n')
        publish.build(d, None, draw=False)
        self.assertNotIn("Sources:", (d / "publish" / "description.md").read_text())

    def test_titles_and_publish_md(self):
        t = (self.good / "publish" / "titles.md").read_text()
        self.assertIn("**Curiosity:**", t)
        self.assertIn("thumbnail-3.png", t)
        p = (self.good / "publish" / "PUBLISH.md").read_text()
        self.assertIn("# Publish: Honey Never Spoils", p)
        self.assertEqual(p.count("| thumbnail-"), 3)
        self.assertNotIn("## Missing", p)

    def test_old_film_without_narration(self):
        d = made(self.root, "old", narration=False, script=False)
        r = publish.check(d)
        self.assertEqual(r["applicable"], {"chapters": False, "subtitles": False})
        self.assertFalse(r["measures"]["numbers_checked"])
        self.assertEqual(r["problems"], [])
        p = (d / "publish" / "PUBLISH.md").read_text()
        self.assertIn("## Missing", p)
        self.assertFalse((d / "publish" / "subtitles.srt").exists())

    def test_cli_exit_codes(self):
        r = studio("publish", self.good, "--check-only", "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(json.loads(r.stdout)["pass"])
        d = self.copy("nopack")
        (d / "publish" / "pack.json").unlink()
        self.assertEqual(studio("publish", d).returncode, 2)

    def test_check_only_is_fast(self):
        d = made(self.root, "sixty", seconds=60)
        t0 = time.time()
        r = studio("publish", d, "--check-only")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertLess(time.time() - t0, 10)            # SC-003


class RemotionPage(unittest.TestCase):                             # specs/046 FR-001
    def test_page_from_master_frames(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            mp4 = t / "m.mp4"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=2",
                            "-pix_fmt", "yuv420p", str(mp4)], check=True)
            pack = {"titles": [{"thumb": {"t": 0.5}}, {"thumb": {"t": 1.5}}, {"thumb": {"t": 9.0}}]}
            page = publish._remotion_page(pack, mp4, t / "page", 640, 360)
            html = (page / "index.html").read_text()
            self.assertIn("window.render", html)
            self.assertIn("window.READY = true", html)
            frames = json.loads(html.split("const FR = ")[1].split(", keys")[0])
            self.assertEqual(sorted(frames), ["0.5", "1.5", "9.0"])
            for name in frames.values():                       # 9.0 s is past the end: the last frame, not an error
                self.assertTrue((page / name).stat().st_size > 0)
                p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0",
                                    str(page / name)], capture_output=True, text=True)
                self.assertEqual(p.stdout.strip(), "640,360")

    def test_page_film_has_no_stage(self):                         # FR-003: a page film draws from its own page
        with tempfile.TemporaryDirectory() as t:
            d = samples.make_publish_film(Path(t), "honey")
            self.assertTrue((d / "index.html").is_file() or not publish.rmfilm.is_remotion(d))
            self.assertFalse(publish.rmfilm.is_remotion(d))


class Chosen(Base):                                                # specs/026 T050
    def test_chosen_title_first(self):
        d = self.copy("chosen")
        pk = json.loads((d / "publish" / "pack.json").read_text())
        pk["chosen"] = 2
        (d / "publish" / "pack.json").write_text(json.dumps(pk))
        p = publish.read_pack(d)
        publish.write_publish_md(d, p, [], [])
        rows = [l for l in (d / "publish" / "PUBLISH.md").read_text().splitlines() if l.startswith("| ")]
        self.assertTrue(rows[1].startswith("| 2 (chosen) |"), rows)   # rows[0] is the header
        pk["chosen"] = 4
        (d / "publish" / "pack.json").write_text(json.dumps(pk))
        with self.assertRaises(publish.PublishError):
            publish.read_pack(d)

    def test_publish_edit(self):
        import os
        from filmcheck import edit, points
        d = self.copy("pub-edit")
        os.environ["STUDIO_EDIT_NO_RUN"] = "1"
        try:
            base = points.fingerprint(d, "publish")
            self.assertEqual(edit.run(d, "publish", {"hashtags": "#a,#b"}, base=base)["code"], 2)
            self.assertEqual(edit.run(d, "publish", {"chosen": "4"}, base=base)["code"], 2)
            r = edit.run(d, "publish", {"chosen": "3", "hashtags": "egypt,history,tombs"}, base=base)
            self.assertEqual(r["code"], 0, r)
            pk = json.loads((d / "publish" / "pack.json").read_text())
            self.assertEqual((pk["chosen"], pk["hashtags"]), (3, ["#egypt", "#history", "#tombs"]))
            self.assertEqual(r["stale"], [])
        finally:
            os.environ.pop("STUDIO_EDIT_NO_RUN", None)


class Report(Base):
    def test_publish_and_script_results_live_together(self):
        d = self.copy("report")
        r = studio("publish", d, "--check-only")
        self.assertEqual(r.returncode, 0, r.stdout)
        report.update(d, lambda x: x["script"].__setitem__("verdict", "pass"))
        data = report.load(d)
        self.assertTrue(data["publish"]["pass"])
        self.assertEqual(data["script"]["verdict"], "pass")
        self.assertIn("**Publish:** pass", (d / "CHECKS.md").read_text())
        studio("publish", d, "--check-only")
        self.assertEqual(report.load(d)["script"]["verdict"], "pass")


def _pack(d):
    return json.loads((d / "publish" / "pack.json").read_text())


def _save(d, pk):
    (d / "publish" / "pack.json").write_text(json.dumps(pk))


def _edit_srt(d, old, new):
    f = d / "publish" / "subtitles.srt"
    f.write_text(f.read_text().replace(old, new, 1))


def _set(path_fn):
    def go(d):
        pk = _pack(d)
        path_fn(pk)
        _save(d, pk)
        publish.build(d, None, draw=False)
    return go


def _thumbs(**row):
    return lambda d: samples.fake_thumbs(d, rows=[{}, row])


BAD = {   # code → how to break a good pack in exactly one way (contracts/cli.md)
    "files_missing": lambda d: (d / "publish" / "titles.md").unlink(),
    "thumb_size": lambda d: samples.fake_thumbs(d, size=(640, 360)),
    "thumb_text_words": _set(lambda pk: pk["titles"][1]["thumb"].__setitem__("text", "one two three four five six seven")),
    "thumb_text_height": _thumbs(text_height_ratio=0.05),
    "thumb_contrast": _thumbs(contrast=3.0),
    "thumb_glyphs": _thumbs(missing_glyphs=[{"char": "", "codepoint": "U+E000", "text": "x"}]),
    "thumb_font": _thumbs(font_loaded=False),
    "thumb_covers_text": _thumbs(texts_checked=True, covers=[{"text": "02:00", "ratio": 0.4}]),
    "thumb_repeats_title": _set(lambda pk: pk["titles"][2]["thumb"].__setitem__("text", "Honey really last")),
    "thumb_same_time": _set(lambda pk: pk["titles"][1]["thumb"].__setitem__("t", 5.5)),
    "thumb_not_rendered": lambda d: (d / "publish" / "thumbs.json").write_text('{"error": "no browser"}'),
    "title_count": _set(lambda pk: pk["titles"].reverse()),
    "title_length": _set(lambda pk: pk["titles"][0].__setitem__("text", "Honey: " + "very " * 20 + "old")),
    "title_break": _set(lambda pk: pk["titles"][0].__setitem__("text", "Why honey found in an old Egyptian tomb was still good to eat today")),
    "hook_length": _set(lambda pk: pk.__setitem__("hook", ["Archaeologists found honey in an Egyptian tomb."])),
    "description_length": _set(lambda pk: pk.__setitem__("summary", "Honey keeps. " * 50)),
    "hashtags": _set(lambda pk: pk.__setitem__("hashtags", ["#honey", "#science"])),
    "angle_brackets": _set(lambda pk: pk.__setitem__("summary", "Honey resists germs <for a long time>.")),
    "number_unsourced": _set(lambda pk: pk["titles"][0].__setitem__("text", "Why 5,000 Jars of Honey Were Still Good")),
    "language": _set(lambda pk: pk.__setitem__("language", "vi")),
    "chapters": _set(lambda pk: pk.__setitem__("chapters", pk["chapters"][1:])),
    "subtitles_text": lambda d: _edit_srt(d, "Egyptian", "Roman"),
    "subtitles_cue": lambda d: _edit_srt(d, "Archaeologists found", "Archaeologists\nfound"),
}


class Rules(Base):
    def test_each_bad_pack_fails_one_rule(self):
        for code, breakit in BAD.items():
            with self.subTest(code=code):
                d = self.copy("bad-" + code.replace("_", "-"))
                breakit(d)
                r = publish.check(d)
                self.assertEqual(codes(r), [code], r["problems"])

    def test_every_rule_has_a_bad_pack(self):
        rules = set()
        for line in (REPO / "specs/011-publish-pack/contracts/cli.md").read_text().splitlines():
            if line.startswith("| `") and "`" in line[3:]:
                rules.add(line[3:line.index("`", 3)])
        self.assertEqual(rules - {"Mã lỗi"}, set(BAD))


if __name__ == "__main__":
    unittest.main()
