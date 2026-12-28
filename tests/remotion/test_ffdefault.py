"""specs/083 T009: new Remotion films get the machine's renderer (`remotion new`, `--renderer`, templates, the check
cache, team mode) and `remotion renderer` shows and switches it. A fake studio-ff and a plain folder stand for Windows."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fframes"))
import ff  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fffake.py")
FONTS = [f"{fam.replace(' ', '')}-{w}.ttf" for fam, ws in ff.FONTS.items() for w in ws] + ff.alias_names()


class FFDefaultTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ffdef-"))
        self.win, self.conf = self.tmp / "win", self.tmp / "studio" / "fframes.json"
        (self.win / "bin").mkdir(parents=True)
        (self.win / "fonts").mkdir()
        self.conf.parent.mkdir()
        self.root = self.tmp / "root"
        (self.root / "films").mkdir(parents=True)
        self.env = {**os.environ, "STUDIO_FF_FAKE": FAKE, "STUDIO_FF_WIN_DIR": str(self.win),
                    "STUDIO_FF_CONF": str(self.conf), "STUDIO_ROOT": str(self.root)}
        for k in ("STUDIO_FF_FAKE_DEVICE", "STUDIO_MODE", "RUNNER"):
            self.env.pop(k, None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def ready(self):
        for f in ("studio-ff.exe", *ff.DLLS):
            (self.win / "bin" / f).write_bytes(b"x")
        for f in FONTS:
            (self.win / "fonts" / f).write_bytes(b"x")
        self.conf.write_text(json.dumps({"built": {"version": ff.VERSION, "src_hash": ff.src_hash()}}))

    def studio(self, *args, **env):
        return subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", *args], capture_output=True, text=True,
                              env={**self.env, **env}, cwd=str(ROOT))

    def film(self, name):
        return json.loads((self.root / "films" / name / "film.json").read_text())

    def test_ready_machine_gets_fframes(self):
        self.ready()
        r = self.studio("new", "a1")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("renderer: fframes (gpu Fake GPU)", r.stdout)
        self.assertEqual(self.film("a1")["renderer"], "fframes")
        r = self.studio("new", "a2", "--whatif")
        self.assertEqual(self.film("a2")["renderer"], "fframes")
        self.assertEqual(self.film("a2")["method"], "whatif")

    def test_failing_machine_gets_remotion_with_reason(self):
        r = self.studio("new", "b1")                       # nothing installed
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.film("b1")["renderer"], "remotion")
        line = next(x for x in r.stdout.splitlines() if x.startswith("renderer: "))
        self.assertIn("program", line)
        self.assertIn("→", line)                          # the fix is named

    def test_flag_wins(self):
        self.ready()
        r = self.studio("new", "c1", "--renderer", "remotion")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.film("c1")["renderer"], "remotion")

    def test_asking_fframes_on_failing_machine_makes_nothing(self):
        r = self.studio("new", "c2", "--renderer", "fframes")
        self.assertEqual(r.returncode, 4)
        self.assertIn("not usable", r.stderr + r.stdout)
        self.assertFalse((self.root / "films" / "c2").exists())

    def test_flat_characters_in_3d_sets(self):             # specs/087
        self.ready()
        r = self.studio("new", "s1", "--look", "stage")
        self.assertEqual(r.returncode, 0, r.stderr)
        d = self.root / "films" / "s1"
        f = self.film("s1")
        self.assertEqual(("stage", "fframes", True), (f["look"], f["renderer"], f["board"]))
        self.assertEqual("s1", json.loads((d / "episode" / "episode.json").read_text())["slug"])
        for p in ("episode/stage/S1.tsx", "episode/stage/cast.ts", "blender/sets/kitchen.py", "public"):
            self.assertTrue((d / p).exists(), p)
        self.assertEqual(2, self.studio("new", "s2", "--look", "stage", "--whatif").returncode)
        self.assertFalse((self.root / "films" / "s2").exists())

    def test_3d_sets_need_the_fast_path(self):
        for args in ((), ("--renderer", "remotion")):
            r = self.studio("new", "s3", "--look", "stage", *args)
            self.assertEqual(4, r.returncode, r.stdout + r.stderr)
            self.assertIn("fframes", r.stderr + r.stdout)
            self.assertFalse((self.root / "films" / "s3").exists())

    def test_cache_and_its_key(self):
        self.ready()
        t0 = time.time()
        self.assertEqual(self.studio("new", "d1").returncode, 0)
        for f in ("studio-ff.exe",):
            (self.win / "bin" / f).unlink()
        r = self.studio("new", "d2")                       # within 10 minutes and the config unchanged: cached
        self.assertEqual(self.film("d2")["renderer"], "fframes")
        self.assertLess(time.time() - t0, 10)
        time.sleep(0.05)
        self.conf.write_text(self.conf.read_text())        # the config changed: checked again
        os.utime(self.conf, None)
        self.studio("new", "d3")
        self.assertEqual(self.film("d3")["renderer"], "remotion")

    def test_check_adds_little_time(self):
        self.ready()
        t = time.time()
        self.studio("new", "e1")                           # a cold cache: status + the fake probe
        cold = time.time() - t
        self.assertLess(cold, 5)                           # SC-005

    def test_team_mode_never_probes(self):
        self.ready()
        r = self.studio("new", "f1", STUDIO_MODE="online")
        self.assertEqual(self.film("f1")["renderer"], "remotion")
        self.assertIn("team server", r.stdout)
        self.assertFalse((self.conf.parent / "fframes-check.json").exists())
        r = self.studio("new", "f2", STUDIO_MODE="online", RUNNER="local")     # the desktop app (host.py)
        self.assertEqual(self.film("f2")["renderer"], "fframes")

    def test_template_does_not_carry_renderer(self):
        t = self.root / "my-styles" / "tpl"
        (t / "remotion" / "episode").mkdir(parents=True)
        (t / "remotion" / "template.json").write_text("{}")
        (t / "remotion" / "film.json").write_text(json.dumps({"engine": "remotion", "fps": 30, "renderer": "remotion"}))
        (t / "style.json").write_text(json.dumps({"source": "remotion-template"}))
        self.ready()
        r = self.studio("new", "g1", "--template", "tpl")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.film("g1")["renderer"], "fframes")       # the machine decides (FR-013)

    def test_renderer_show_and_switch(self):
        self.ready()
        self.studio("new", "h1", "--renderer", "remotion")
        r = self.studio("renderer", "h1")
        self.assertIn("renderer: remotion", r.stdout)
        self.assertIn("last video: none yet", r.stdout)
        r = self.studio("renderer", "h1", "fframes")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("draws the whole video again", r.stdout)
        self.assertEqual(self.film("h1")["renderer"], "fframes")
        for f in ("studio-ff.exe",):
            (self.win / "bin" / f).unlink()
        self.conf.write_text(self.conf.read_text()); os.utime(self.conf, None)
        self.studio("renderer", "h1", "remotion")
        r = self.studio("renderer", "h1", "fframes")       # this machine cannot: refused, film unchanged
        self.assertEqual(r.returncode, 4)
        self.assertEqual(self.film("h1")["renderer"], "remotion")


if __name__ == "__main__":
    unittest.main()


class CmdExeTest(unittest.TestCase):
    """The app's Linux (ClaudeUtube) has appendWindowsPath=false: no cmd.exe on PATH, yet it is at its fixed place."""

    def test_fixed_place_when_path_has_none(self):
        from unittest import mock
        real = Path.exists
        with mock.patch.object(ff.shutil, "which", return_value=None), \
             mock.patch.object(Path, "exists", lambda p: True if str(p) == "/mnt/c/Windows/System32/cmd.exe" else real(p)):
            self.assertEqual(ff.cmd_exe(), "/mnt/c/Windows/System32/cmd.exe")

    def test_none_off_windows(self):
        from unittest import mock
        real = Path.exists
        with mock.patch.object(ff.shutil, "which", return_value=None), \
             mock.patch.object(Path, "exists", lambda p: False if str(p).startswith("/mnt/c/") else real(p)):
            self.assertIsNone(ff.cmd_exe())

    def test_path_first(self):
        from unittest import mock
        with mock.patch.object(ff.shutil, "which", return_value="/usr/bin/cmd.exe"):
            self.assertEqual(ff.cmd_exe(), "/usr/bin/cmd.exe")
