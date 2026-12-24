"""specs/082 T009: `fframes status` (tools/fframes/ff.py) with a fake config, folder and studio-ff."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "fframes"))
import ff  # noqa: E402

FAKE = str(Path(__file__).resolve().parent / "fffake.py")
FONTS = [f"{fam.replace(' ', '')}-{w}.ttf" for fam, ws in ff.FONTS.items() for w in ws] + ff.alias_names()


class FFConfigTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ffconf-"))
        self.win, self.conf, self.calls = self.tmp / "win", self.tmp / "fframes.json", self.tmp / "calls.log"
        (self.win / "bin").mkdir(parents=True)
        (self.win / "fonts").mkdir()
        tools = self.tmp / "path"
        tools.mkdir()
        for t in ("winget", "apt", "apt-get", "cmd.exe", "cargo", "rustup"):      # records any call of an installer
            (tools / t).write_text(f'#!/bin/sh\necho "{t} $*" >> "{self.calls}"\n')
            (tools / t).chmod(0o755)
        self.env = {**os.environ, "STUDIO_FF_FAKE": FAKE, "STUDIO_FF_WIN_DIR": str(self.win),
                    "STUDIO_FF_CONF": str(self.conf), "PATH": f"{tools}:{os.environ['PATH']}"}
        self.env.pop("STUDIO_FF_FAKE_DEVICE", None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def status(self, **env):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "fframes" / "ff.py"), "status", "--json"],
                           capture_output=True, text=True, env={**self.env, **env})
        st = json.loads(r.stdout)
        self.assertEqual(r.returncode, st["exit"], r.stderr)
        return st, {p["name"]: p for p in st["parts"]}

    def complete(self, src_hash=None):
        for f in ("studio-ff.exe", *ff.DLLS):
            (self.win / "bin" / f).write_bytes(b"x")
        for f in FONTS:
            (self.win / "fonts" / f).write_bytes(b"x")
        self.conf.write_text(json.dumps({"built": {"version": ff.VERSION, "src_hash": src_hash or ff.src_hash()}}))

    def test_missing_parts_named(self):
        st, p = self.status()
        self.assertEqual(st["exit"], 4)
        self.assertFalse(st["usable"])
        self.assertEqual(p["binary"]["fix"], "sh bin/studio fframes build")
        self.assertIn("avcodec-63.dll", p["ffmpeg"]["info"])
        self.assertEqual(p["fonts"]["fix"], "sh bin/studio fframes fonts")
        self.assertNotIn("gpu", p)                     # no probe before the parts are there

    def test_all_present(self):
        self.complete()
        st, p = self.status()
        self.assertEqual(st["exit"], 0)
        self.assertTrue(st["usable"])
        self.assertIn("Fake GPU", p["gpu"]["info"])

    def test_cpu_device(self):
        self.complete()
        st, p = self.status(STUDIO_FF_FAKE_DEVICE="cpu")
        self.assertEqual(st["exit"], 3)
        self.assertIn("llvmpipe", p["gpu"]["info"])
        st, p = self.status(STUDIO_FF_FAKE_DEVICE="none")
        self.assertEqual(st["exit"], 3)

    def test_sources_changed(self):
        self.complete(src_hash="old")
        st, p = self.status()
        self.assertEqual(st["exit"], 4)
        self.assertIn("older sources", p["binary"]["info"])
        self.assertEqual(p["binary"]["fix"], "sh bin/studio fframes build")

    def test_installs_nothing(self):
        self.status()
        self.complete()
        self.status()
        self.status(STUDIO_FF_FAKE_DEVICE="cpu")
        called = self.calls.read_text() if self.calls.is_file() else ""
        for t in ("winget", "apt", "cargo", "rustup"):
            self.assertNotIn(t, called)


class RenameFontTest(unittest.TestCase):
    """A fallback face (research R4 addendum): DejaVu renamed so fframes' generic families find what Chrome draws."""
    SRC = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")

    @unittest.skipUnless(SRC.is_file() and shutil.which("fc-scan"), "no DejaVu or fontconfig")
    def test_rename(self):
        out = Path(tempfile.mkdtemp()) / "a.ttf"
        out.write_bytes(ff.rename_font(self.SRC.read_bytes(), "Arial", "Bold"))
        r = subprocess.run(["fc-scan", "--format", "%{family}|%{style}", str(out)], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "Arial|Bold")
        shutil.rmtree(out.parent)

    def test_not_a_font(self):
        with self.assertRaises(ff.FFError):
            ff.rename_font(b"nope" * 10, "Arial", "Regular")


if __name__ == "__main__":
    unittest.main()
