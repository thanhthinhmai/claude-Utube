"""engine.run drains render.mjs's stderr while it reads stdout: a browser console that prints more than a pipe holds
must not hang the render after the last job (bunker-dark, 2026-12-04: ~90 KB of console lines, node blocked)."""
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from rmfake import engine, F

# A stand-in for render.mjs: 300 KB of console noise on stderr, then the done and ok lines on stdout.
LOUD = """
const big = '[Tab 0, react-dom-client.production.js:940] \\n'.repeat(5000);
process.stderr.write(big);
process.stdout.write(JSON.stringify({done: 'x.aac', frames: 0}) + '\\n');
process.stdout.write(JSON.stringify({ok: true}) + '\\n');
"""
FAIL = """
process.stderr.write('noise\\n'.repeat(3000));
process.stderr.write('Error: the real cause\\n');
process.exit(1);
"""


@unittest.skipUnless(shutil.which("node"), "needs node")
class StderrDrainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_with(self, script: str):
        (self.tmp / "render.mjs").write_text(script, encoding="utf-8")
        doc = {"dir": self.tmp, "slug": "x"}
        with mock.patch.object(engine, "HERE", self.tmp), mock.patch.object(engine, "deps_ok", lambda: None), \
                mock.patch.object(engine.stage, "build", lambda d, s: self.tmp), \
                mock.patch.object(engine, "F", mock.Mock(hashes=lambda d: {"kit_hash": "a", "film_hash": "b"}, uses_cam=lambda d: False, stage_sheets=lambda d: "", RmError=F.RmError)):
            out = {}
            t = threading.Thread(target=lambda: out.update(r=self._call(doc)), daemon=True)
            t.start()
            t.join(timeout=30)
            self.assertFalse(t.is_alive(), "engine.run hung on a full stderr pipe")
            return out["r"]

    def _call(self, doc):
        try:
            return engine.run(doc, [{"kind": "audio", "out": "x.aac"}], br={"browser": "", "gl": None}, comp="X")
        except F.RmError as e:
            return e

    def test_loud_console_does_not_hang(self):
        r = self.run_with(LOUD)
        self.assertEqual(r, [{"done": "x.aac", "frames": 0}])

    def test_failure_keeps_the_last_lines(self):
        r = self.run_with(FAIL)
        self.assertIsInstance(r, F.RmError)
        self.assertIn("the real cause", str(r))


if __name__ == "__main__":
    unittest.main()
