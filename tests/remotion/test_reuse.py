"""specs/050: the raw video and the sound are kept when nothing that makes them changed (US1, US2)."""
import json
import os
import subprocess
import sys
import unittest

import fixer
from rmfake import COUNT, ROOT, FakeEngine, F, add_sound, frame_md5, make_film

from ae import splice

quiet = lambda m: None  # noqa: E731


class Base(unittest.TestCase):
    def setUp(self):
        self.ctx = FakeEngine()
        self.tmp = self.ctx.__enter__()
        self.d = make_film(self.tmp)
        add_sound(self.d)
        self.doc = F.load(self.d)

    def tearDown(self):
        self.ctx.__exit__()

    def edit(self, name, fn):
        p = self.d / "episode" / name
        p.write_text(fn(p.read_text() if p.is_file() else ""))
        self.doc = F.load(self.d)

    def recolor(self, shot, color):
        self.edit("shots.tsx", lambda src: "\n".join(
            (l.split("// ")[0] + "// " + color) if l.startswith(f"export const {shot}:") else l
            for l in src.splitlines()) + "\n")

    def timeline(self, fn):
        def go(src):
            tl = json.loads(src)
            fn(tl)
            return json.dumps(tl)
        self.edit("timeline.json", go)


class KeyTest(Base):
    def test_shot_body_is_not_shared(self):
        k, h = F.reuse_key(self.doc), F.shot_hashes(self.doc)
        self.recolor("S2", "yellow")
        self.assertEqual(F.reuse_key(self.doc), k)
        self.assertNotEqual(F.shot_hashes(self.doc)["S2"], h["S2"])

    def test_shared_parts_change_the_key(self):
        k = F.reuse_key(self.doc)
        self.edit("shots.tsx", lambda s: "// helper\n" + s)
        k2 = F.reuse_key(self.doc)
        self.assertNotEqual(k2, k)
        self.edit("parts.tsx", lambda s: s + "\n// x\n")
        k3 = F.reuse_key(self.doc)
        self.assertNotEqual(k3, k2)
        s = F.segments_key(self.doc)
        self.timeline(lambda tl: tl["segments"][1].update(b=40) or tl["segments"][2].update(a=40))
        self.assertNotEqual(F.reuse_key(self.doc), k3)
        self.assertNotEqual(F.segments_key(self.doc), s)

    def test_sound_only_changes_keep_the_picture_key(self):
        k, a = F.reuse_key(self.doc), F.audio_key(self.doc)
        self.timeline(lambda tl: tl["audio"].update(sfxVol=0.5))
        self.edit("episode.json", lambda s: json.dumps({**json.loads(s), "sound": {"events": [["S1", "x", 1]]}}))
        self.assertEqual(F.reuse_key(self.doc), k)
        a2 = F.audio_key(self.doc)
        self.assertNotEqual(a2, a)
        with open(self.d / "public" / "sfx.wav", "ab") as fh:
            fh.write(b"\0\0")
        self.assertNotEqual(F.audio_key(self.doc), a2)

    def test_sound_in_shot_code_is_never_cached(self):
        self.assertTrue(F.audio_cacheable(self.doc))
        self.edit("shots.tsx", lambda s: s + "export const S9: React.FC = () => <Audio src='x.wav' />;\n")
        self.assertFalse(F.audio_cacheable(self.doc))
        self.assertIsNone(F.audio_key(self.doc))

    def test_unknown_sound_file_is_not_sure(self):
        self.timeline(lambda tl: tl["audio"].update(sfx="other/sfx.wav"))
        self.assertIsNone(F.audio_key(self.doc))
        self.timeline(lambda tl: tl["audio"].update(sfx="demo/missing.wav"))
        self.assertIsNone(F.audio_key(self.doc))


class RenderReuseTest(Base):
    def render(self, **kw):
        return fixer.render(self.doc, log=quiet, **kw)

    def test_second_render_draws_nothing(self):
        self.render()
        raw = F.raw(self.doc)
        before = frame_md5(raw)
        COUNT.update(video_frames=0, audio=0)
        lines = []
        rec = fixer.render(self.doc, log=lines.append)
        self.assertEqual(COUNT["video_frames"], 0)
        self.assertEqual(COUNT["audio"], 0)
        self.assertEqual(frame_md5(raw), before)
        self.assertEqual(rec["drawn"], [])
        self.assertEqual(rec["reused"], 3)
        self.assertIn("render: reusing demo-raw.mp4: 0 shots to draw", lines)
        self.assertEqual(rec["sound"], "reused")

    def test_changed_shot_only(self):
        self.render()
        raw = F.raw(self.doc)
        before = frame_md5(raw)
        self.recolor("S2", "yellow")
        COUNT.update(video_frames=0)
        rec = self.render()
        self.assertEqual(COUNT["video_frames"], 30)
        after = frame_md5(raw)
        self.assertEqual(before[:30], after[:30])
        self.assertEqual(before[60:], after[60:])
        self.assertNotEqual(before[30:60], after[30:60])
        self.assertEqual((rec["kind"], rec["drawn"], rec["reused"]), ("render", ["S2"], 2))
        COUNT.update(video_frames=0)
        self.render()
        self.assertEqual(COUNT["video_frames"], 0)          # the record knows S2 is drawn now

    def full_because(self, why, **kw):
        COUNT.update(video_frames=0)
        lines = []
        rec = fixer.render(self.doc, log=lines.append, **kw)
        self.assertEqual(COUNT["video_frames"], self.doc["timeline"]["total"])
        self.assertEqual(rec["why_full"], why)
        self.assertTrue(any(f"(full: {why})" in l for l in lines), lines)

    def test_shared_code_changed(self):
        self.render()
        self.edit("parts.tsx", lambda s: s + "\n// x\n")
        self.full_because("kit or shared code changed")

    def test_lengths_changed(self):
        self.render()
        self.timeline(lambda tl: tl["segments"][1].update(b=40) or tl["segments"][2].update(a=40))
        self.full_because("shot lengths changed")

    def test_fresh(self):
        self.render()
        self.full_because("fresh", fresh=True)

    def test_software_record(self):
        self.render()
        rec = F.build_record(self.doc)
        rec["renderer"] = "software"
        F.write_record(self.doc, rec)
        self.full_because("software render")

    def test_old_record(self):
        self.render()
        rec = F.build_record(self.doc)
        rec.pop("reuse_key")
        F.write_record(self.doc, rec)
        self.full_because("no record")

    def test_scale_changed(self):
        self.render()
        self.full_because("scale changed", scale=0.5)

    def test_frame_count(self):
        self.render()
        raw = F.raw(self.doc)
        cut = raw.with_name("cut.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-frames:v", "60", "-c", "copy", str(cut)], check=True)
        os.replace(cut, raw)
        self.full_because("frame count")

    def test_stop_keeps_video_and_record(self):
        self.render()
        raw = F.raw(self.doc)
        before, rec0 = frame_md5(raw), F.build_record(self.doc)
        self.recolor("S2", "yellow")
        COUNT["fail_after"] = 0
        with self.assertRaises(F.RmError):
            self.render()
        COUNT["fail_after"] = None
        self.assertEqual(frame_md5(raw), before)
        self.assertEqual(F.build_record(self.doc), rec0)

    def test_broken_part_is_drawn_again(self):
        """A machine that stopped mid-write left an empty part under its final name: the next run draws it again."""
        COUNT["fail_after"] = 0
        with self.assertRaises(F.RmError):
            self.render()
        COUNT["fail_after"] = None
        work = next((self.d / "out" / ".parts").iterdir())
        (work / "p0000.mp4").write_bytes(b"")
        COUNT.update(video_frames=0)
        self.render()
        self.assertEqual(COUNT["video_frames"], 90)
        self.assertEqual(splice.frame_count(F.raw(self.doc)), 90)

    def test_fix_after_shared_change_forgets_the_key(self):
        self.render()
        self.edit("parts.tsx", lambda s: s + "\n// x\n")
        fixer.fix(self.doc, ["S1"], log=quiet)               # S2, S3 still drawn with the old parts.tsx
        self.assertIsNone(F.build_record(self.doc)["reuse_key"])
        self.full_because("no record")


class SoundCacheTest(Base):
    def test_second_fix_reuses_sound(self):
        fixer.render(self.doc, log=quiet)
        raw = F.raw(self.doc)
        self.recolor("S2", "yellow")
        COUNT.update(audio=0)
        lines = []
        rec = fixer.fix(self.doc, ["S2"], log=lines.append)
        self.assertEqual(COUNT["audio"], 0)
        self.assertEqual(rec["sound"], "reused")
        self.assertTrue(any(l.startswith("sound: reused") for l in lines), lines)
        self.assertTrue(splice.has_audio(raw))
        self.assertEqual(len(list((F.out_dir(self.doc) / ".cache").glob("*.aac"))), 1)

    def test_sound_input_changed(self):
        fixer.render(self.doc, log=quiet)
        for change in (lambda: self.timeline(lambda tl: tl["audio"].update(sfxVol=0.6)),
                       lambda: (self.d / "public" / "music.wav").write_bytes((self.d / "public" / "music.wav").read_bytes() + b"\0\0")):
            change()
            COUNT.update(audio=0)
            rec = fixer.fix(F.load(self.d), ["S1"], log=quiet)
            self.assertEqual((COUNT["audio"], rec["sound"]), (1, "rendered"))
        self.assertEqual(len(list((F.out_dir(self.doc) / ".cache").glob("*.aac"))), 1)

    def test_sound_only_change_remuxes_without_drawing(self):
        fixer.render(self.doc, log=quiet)
        before = frame_md5(F.raw(self.doc))
        self.timeline(lambda tl: tl["audio"].update(musicVol=0.2))
        COUNT.update(video_frames=0, audio=0)
        rec = fixer.render(self.doc, log=quiet)
        self.assertEqual((COUNT["video_frames"], COUNT["audio"], rec["sound"]), (0, 1, "rendered"))
        self.assertEqual(frame_md5(F.raw(self.doc)), before)
        self.assertEqual(rec["audio_key"], F.audio_key(self.doc))

    def test_cut_cache_is_made_again(self):
        fixer.render(self.doc, log=quiet)
        c = next((F.out_dir(self.doc) / ".cache").glob("*.aac"))
        c.write_bytes(c.read_bytes()[:2000])
        COUNT.update(audio=0)
        rec = fixer.fix(self.doc, ["S1"], log=quiet)
        self.assertEqual((COUNT["audio"], rec["sound"]), (1, "rendered"))

    def test_sound_in_shot_is_always_made(self):
        fixer.render(self.doc, log=quiet)
        self.edit("shots.tsx", lambda s: s.replace("export const S1: React.FC = () => <g />;",
                                                   "export const S1: React.FC = () => <Audio src='x' />;"))
        COUNT.update(audio=0)
        rec = fixer.fix(self.doc, ["S1"], log=quiet)
        self.assertEqual((COUNT["audio"], rec["sound"], rec["audio_key"]), (1, "rendered", None))


class SilentFilmTest(unittest.TestCase):
    """specs/065: a film with no sound file and no <Audio> gets its silent track from ffmpeg, not from the browser (a
    heavy 3D-camera film timed out there)."""
    def setUp(self):
        self.ctx = FakeEngine()
        self.tmp = self.ctx.__enter__()
        self.d = make_film(self.tmp)
        self.doc = F.load(self.d)

    def tearDown(self):
        self.ctx.__exit__()

    def test_no_audio_job_and_the_track_is_kept(self):
        lines = []
        fixer.render(self.doc, log=lines.append)
        self.assertEqual(COUNT["audio"], 0)
        self.assertTrue(any(l.startswith("sound: silent") for l in lines), lines)
        self.assertTrue(splice.has_audio(F.raw(self.doc)))
        rec = fixer.fix(self.doc, ["S1"], log=quiet)
        self.assertEqual((COUNT["audio"], rec["sound"]), (0, "reused"))

    def test_sound_in_shot_still_goes_to_the_browser(self):
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("export const S1: React.FC = () => <g />;",
                                           "export const S1: React.FC = () => <Audio src='x' />;"))
        rec = fixer.render(F.load(self.d), log=quiet)
        self.assertEqual((COUNT["audio"], rec["audio_key"]), (1, None))


class CounterTest(Base):
    """T022: the monthly render count holds the frames really drawn."""
    def count(self):
        import cli
        import counter
        os.chdir(self.tmp)
        cli.main(["render", "demo", "--no-mix"])
        rows = json.loads(counter.path().read_text())["rows"] if counter.path().is_file() else []
        return [r["frames"] for r in rows if r["kind"] == "render"]

    def test_counts_drawn_frames(self):
        here = os.getcwd()
        try:
            self.assertEqual(self.count(), [90])
            self.assertEqual(self.count(), [90])                  # nothing drawn: nothing counted
            self.recolor("S3", "yellow")
            self.assertEqual(self.count(), [90, 30])
        finally:
            os.chdir(here)


class CliFixTest(unittest.TestCase):
    """FR-013: the path the app and "Fix with Claude" use (cli.py fix) keeps the sound on the second fix."""
    def test_cli_fix_reuses_sound(self):
        code = (
            "import sys; sys.path.insert(0, %r); sys.path.insert(0, %r)\n"
            "import rmfake, fixer, cli\n"
            "from pathlib import Path\n"
            "with rmfake.FakeEngine() as tmp:\n"
            "    d = rmfake.make_film(tmp); rmfake.add_sound(d)\n"
            "    doc = rmfake.F.load(d); fixer.render(doc, log=lambda m: None)\n"
            "    p = d / 'episode' / 'shots.tsx'; p.write_text(p.read_text().replace('// blue', '// pink'))\n"
            "    import os; os.chdir(tmp)\n"
            "    cli.main(['fix', 'demo', 'S2', '--no-mix'])\n"
        ) % (str(ROOT / "tests" / "remotion"), str(ROOT / "tools" / "remotion"))
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertIn("sound: reused", r.stdout + r.stderr, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
