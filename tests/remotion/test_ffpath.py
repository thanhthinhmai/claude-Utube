"""specs/082: the fframes render path with a fake studio-ff and fake SVG frames (no Windows, GPU or Node needed)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from rmfake import COUNT, F, ROOT, add_sound, engine, fake_run, frame_md5, make_film

sys.path.insert(0, str(ROOT / "tools" / "fframes"))
import ff  # noqa: E402
import ffpath  # noqa: E402
import fixer  # noqa: E402
from ae import splice  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fffake.py")
FONTS = [f"{fam.replace(' ', '')}-{w}.ttf" for fam, ws in ff.FONTS.items() for w in ws] + ff.alias_names()


def rgb(video, n):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", f"select=eq(n\\,{n}),scale=1:1",
                        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return tuple(r.stdout[:3])


def is_red(c):
    return c[0] > 200 and c[1] < 60 and c[2] < 60


def is_blue(c):
    return c[2] > 200 and c[0] < 60 and c[1] < 60


class FFPathTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fftest-"))
        self.win = self.tmp / "win"
        (self.win / "fonts").mkdir(parents=True)
        for f in FONTS:
            (self.win / "fonts" / f).write_bytes(b"ttf")
        (self.win / "bin").mkdir()
        for f in ("studio-ff.exe", *ff.DLLS):
            (self.win / "bin" / f).write_bytes(b"x")
        conf = self.tmp / "fframes.json"
        conf.write_text(json.dumps({"built": {"version": ff.VERSION, "src_hash": ff.src_hash(), "at": "now"}}))
        self.log = self.tmp / "ff.log"
        self.env_keys = {"STUDIO_FF_FAKE": FAKE, "STUDIO_FF_FRAMES_FAKE": FAKE, "STUDIO_FF_WIN_DIR": str(self.win),
                         "STUDIO_RM_BROWSER": "", "FF_FAKE_LOG": str(self.log), "STUDIO_DATA": str(self.tmp / "data"),
                         "STUDIO_FF_CONF": str(conf)}
        self.old_env = {k: os.environ.get(k) for k in [*self.env_keys, "FF_FAKE_COLOR", "FF_FAKE_UNSUPPORTED",
                                                        "STUDIO_FF_FAKE_DEVICE"]}
        os.environ.update(self.env_keys)
        self.old_run, self.old_avail = engine.run, ffpath.available
        engine.run = self.run_jobs
        COUNT.update(video_frames=0, audio=0, fail_after=None)
        ffpath._STATE.update(lock=None, gpu=None, bundles={})
        self.d = make_film(self.tmp)
        self.says = []

    def tearDown(self):
        engine.run, ffpath.available = self.old_run, self.old_avail
        ffpath.release()
        for k, v in self.old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    @staticmethod
    def run_jobs(doc, jobs, br=None, on_line=None, comp=None):
        """engine.run: the real routing to the fast path, the fake Remotion renderer for the rest."""
        br = br or engine.browser()
        if br.get("path") == "fframes":
            return engine._run_ff(doc, jobs, br, on_line, comp)
        return fake_run(doc, jobs, br, on_line)

    def set_renderer(self, r):
        p = self.d / "film.json"
        doc = json.loads(p.read_text())
        if r:
            doc["renderer"] = r
        else:
            doc.pop("renderer", None)
        p.write_text(json.dumps(doc))

    def doc(self):
        return F.load(self.d)

    def say(self, m):
        self.says.append(m)

    def calls(self):
        return [json.loads(x) for x in self.log.read_text().splitlines()] if self.log.is_file() else []

    # (a) SC-007
    def test_a_default_is_remotion(self):
        rec = fixer.render(self.doc(), log=self.say)
        self.assertEqual(rec["path"], "remotion")
        self.assertEqual(self.calls(), [])
        self.assertEqual(COUNT["video_frames"], 90)

    # (b)
    def test_b_render_on_fast_path(self):
        self.set_renderer("fframes")
        rec = fixer.render(self.doc(), log=self.say)
        raw = F.raw(self.doc())
        self.assertEqual(splice.frame_count(raw), 90)
        self.assertEqual(rec["path"], "fframes")
        self.assertEqual(rec["gpu"], "Fake GPU")
        self.assertEqual(set(rec["stages"]), {"svg", "transfer", "draw", "sound"})
        self.assertEqual(COUNT["video_frames"], 0)
        self.assertIn("path fframes · gpu Fake GPU", self.says)
        self.assertTrue(any(s.startswith("stages: ") for s in self.says))
        self.assertTrue(is_red(rgb(raw, 45)))
        self.assertFalse((self.win / "lock").exists())
        self.assertEqual(list((self.win / "jobs").rglob("*.svg.gz")), [])
        self.assertEqual(F.renderer(self.doc()), "fframes")
        self.assertEqual(rec["encoder"], "nvenc")                       # specs/083 R1

    # specs/083 T004: a fast-path video of the old encoder (082: no "encoder" = x264) is drawn again in full
    def test_b2_encoder_in_job_and_record(self):
        self.set_renderer("fframes")
        fixer.render(self.doc(), log=self.say)
        runs = [json.loads(x) for x in self.log.read_text().splitlines() if x.strip()]
        self.assertTrue(runs and all(r["encoder"] == "nvenc" for r in runs))
        mode, _, why = fixer.reuse_plan(self.doc())
        self.assertNotEqual(why, "drawn by the other encoder")
        p = self.d / "out" / "build.json"
        rec = json.loads(p.read_text()); rec.pop("encoder")
        p.write_text(json.dumps(rec))
        self.assertEqual(fixer.reuse_plan(self.doc()), ("all", [], "drawn by the other encoder"))

    def test_b_bad_renderer(self):
        self.set_renderer("chrome")
        with self.assertRaises(F.RmError) as e:
            F.renderer(self.doc())
        self.assertEqual(e.exception.code, "bad")

    # (c)
    def test_c_one_clip_per_job_and_fix(self):
        self.set_renderer("fframes")
        old = fixer.parts
        fixer.parts = lambda doc, size=30: old(doc, size)
        try:
            fixer.render(self.doc(), log=self.say)
            calls = self.calls()
            self.assertEqual(len(calls), 3)
            self.assertTrue(all(len(c["clips"]) == 1 for c in calls))
            raw = F.raw(self.doc())
            keys = splice.key_frames(raw, 30)
            self.assertTrue({0, 30, 60} <= set(keys), keys)
            src = (self.d / "episode" / "shots.tsx").read_text().replace("// blue", "// blue2")
            (self.d / "episode" / "shots.tsx").write_text(src)
            os.environ["FF_FAKE_COLOR"] = "blue"
            rec = fixer.fix(self.doc(), ["S2"], log=self.say)
        finally:
            fixer.parts = old
        self.assertEqual(splice.frame_count(raw), 90)
        self.assertEqual(rec["path"], "fframes")
        self.assertTrue(is_red(rgb(raw, 29)) and is_red(rgb(raw, 60)))
        self.assertTrue(is_blue(rgb(raw, 30)) and is_blue(rgb(raw, 59)))

    # US2 (T020): a fix draws the whole part and splices at its edges, frame-exact outside it; several jobs, one run
    def test_c2_fix_whole_part(self):
        self.set_renderer("fframes")
        old = fixer.parts
        fixer.parts = lambda doc, size=60: old(doc, size)        # parts: [S1 S2] [S3]
        try:
            fixer.render(self.doc(), log=self.say)
            raw = F.raw(self.doc())
            before = frame_md5(raw)
            src = (self.d / "episode" / "shots.tsx").read_text().replace("// blue", "// blue2")
            (self.d / "episode" / "shots.tsx").write_text(src)
            os.environ["FF_FAKE_COLOR"] = "blue"
            n = len(self.calls())
            rec = fixer.fix(self.doc(), ["S2", "S3"], log=self.say)
        finally:
            fixer.parts = old
        after = frame_md5(raw)
        self.assertEqual(len(after), 90)
        self.assertEqual(len(self.calls()), n + 1)                 # both parts in one studio-ff run
        self.assertEqual(len(self.calls()[-1]["clips"]), 2)
        self.assertTrue(rec["exact"])                              # copied, not encoded again
        self.assertTrue(any("whole part(s) P0" in m for m in self.says))
        self.assertTrue(is_blue(rgb(raw, 0)) and is_blue(rgb(raw, 89)))
        self.assertTrue((F.out_dir(self.doc()) / ".prev" / raw.name).is_file())
        self.assertEqual(rec["shot_hashes"]["S1"], F.shot_hashes(self.doc())["S1"])

    def test_c3_fix_keeps_other_parts(self):
        self.set_renderer("fframes")
        old = fixer.parts
        fixer.parts = lambda doc, size=60: old(doc, size)
        try:
            fixer.render(self.doc(), log=self.say)
            raw = F.raw(self.doc())
            before = frame_md5(raw)
            os.environ["FF_FAKE_COLOR"] = "blue"
            rec = fixer.fix(self.doc(), ["S3"], log=self.say)
        finally:
            fixer.parts = old
        after = frame_md5(raw)
        self.assertEqual(after[:60], before[:60])                  # SC-005: the other part, every frame the same
        self.assertNotEqual(after[60:], before[60:])
        self.assertTrue(rec["exact"])

    def test_c4_parts_and_master(self):
        self.set_renderer("fframes")
        doc = self.doc()
        a = fixer.render_part(doc, "P1", ["S1", "S2"], log=self.say)
        b = fixer.render_part(self.doc(), "P2", ["S3"], log=self.say)
        self.assertEqual((a["frames"], b["frames"]), (60, 30))
        self.assertEqual(a["path"], "fframes")
        rec = fixer.master_from_parts(self.doc(), ["P1", "P2"], log=self.say)
        raw = F.raw(self.doc())
        self.assertEqual(splice.frame_count(raw), 90)
        self.assertEqual(rec["path"], "fframes")
        self.assertTrue({0, 60} <= set(splice.key_frames(raw, 30)))

    # (d)
    def test_d_unsupported_names_the_shot(self):
        self.set_renderer("fframes")
        os.environ["FF_FAKE_UNSUPPORTED"] = "40"
        with self.assertRaises(F.RmError) as e:
            fixer.render(self.doc(), log=self.say)
        self.assertEqual(e.exception.code, "check")
        self.assertIn("S2", e.exception.message)
        self.assertIn("foreignObject", e.exception.message)
        self.assertEqual(e.exception.exit if hasattr(e.exception, "exit") else 1, 1)

    # (e) FR-004, SC-006
    def test_e_missing_part_and_cpu(self):
        self.set_renderer("fframes")
        fixer.render(self.doc(), log=self.say)
        raw = F.raw(self.doc())
        before = frame_md5(raw)
        (self.win / "fonts" / FONTS[0]).unlink()
        ffpath._STATE.update(gpu=None)
        with self.assertRaises(F.RmError) as e:
            fixer.render(self.doc(), fresh=True, log=self.say)
        self.assertEqual(e.exception.code, "deps")
        self.assertIn("fonts", e.exception.message)
        (self.win / "fonts" / FONTS[0]).write_bytes(b"ttf")
        os.environ["STUDIO_FF_FAKE_DEVICE"] = "cpu"
        ffpath._STATE.update(gpu=None)
        n = len(self.calls())
        with self.assertRaises(F.RmError) as e:
            fixer.render(self.doc(), fresh=True, log=self.say)
        self.assertEqual(e.exception.code, "software")
        self.assertEqual(len(self.calls()), n)
        self.assertEqual(frame_md5(raw), before)

    # (f) research R8
    def test_f_sound(self):
        self.set_renderer("fframes")
        add_sound(self.d)
        doc = self.doc()
        cmd = ffpath.sound_cmd(doc, self.tmp / "s.aac")
        self.assertEqual(sum(1 for x in cmd if x == "-i"), 3)
        flt = cmd[cmd.index("-filter_complex") + 1]
        for v in ("volume=0.800000", "volume=0.300000", "volume=0.100000", "normalize=0", "apad=whole_dur=3.000000"):
            self.assertIn(v, flt)
        self.assertEqual(cmd[cmd.index("-t") + 1], "3.000000")
        fixer.render(doc, log=self.say)
        self.assertEqual(COUNT["audio"], 0)
        self.assertTrue(splice.has_audio(F.raw(doc)))
        (self.d / "episode" / "shots.tsx").write_text((self.d / "episode" / "shots.tsx").read_text()
                                                       + "// <Audio src='x' />\n")
        fixer.render(self.doc(), fresh=True, log=self.say)
        self.assertEqual(COUNT["audio"], 1)

    # (g)
    def test_g_switch_draws_again(self):
        fixer.render(self.doc(), log=self.say)
        self.set_renderer("fframes")
        self.assertEqual(fixer.reuse_plan(self.doc()), ("all", [], "drawn by the other path"))

    # (h) US1 scenario 5
    def test_h_not_available(self):
        self.set_renderer("fframes")
        ffpath.available = lambda: False
        br = engine.browser(self.doc(), log=self.say)
        self.assertNotEqual(br.get("path"), "fframes")
        self.assertIn(ffpath.notice(), self.says)

    # (i) the lock
    def test_i_lock(self):
        self.set_renderer("fframes")
        live = subprocess.Popen(["sleep", "30"])
        try:
            (self.win / "lock").write_text(json.dumps({"film": "other", "pid": live.pid}))
            with self.assertRaises(F.RmError) as e, mock.patch.object(ff, "LOCK_WAIT", 0.2):
                engine.browser(self.doc())
            self.assertIn("a fast-path render is running (other)", e.exception.message)
        finally:
            live.kill()
            live.wait()
        (self.win / "lock").write_text(json.dumps({"film": "other", "pid": live.pid}))
        br = engine.browser(self.doc())
        self.assertEqual(br["path"], "fframes")
        self.assertEqual(json.loads((self.win / "lock").read_text())["pid"], os.getpid())


if __name__ == "__main__":
    unittest.main()
