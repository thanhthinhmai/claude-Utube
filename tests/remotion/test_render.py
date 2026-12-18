"""A real build and render of the starter film (FR-007, FR-009, FR-010). Skipped without Remotion installed; uses the
GPU when the machine has one, else the CPU (allowed here: STUDIO_RENDER_MODE is not touched, the test sets the browser)."""
import json
import os
import shutil
import subprocess
import unittest

from rmfake import ROOT, RM, F

NAME = "rmtest-starter"


@unittest.skipUnless((RM / "node_modules" / "@remotion" / "renderer").is_dir() and shutil.which("node"),
                     "Remotion not installed (sh bin/studio deps remotion)")
class RenderTest(unittest.TestCase):
    def setUp(self):
        self.d = ROOT / "films" / NAME
        shutil.rmtree(self.d, ignore_errors=True)
        self.env = {**os.environ, "STUDIO_RM_BROWSER": "", "STUDIO_RM_GL": "swangle"}   # CPU: the test runs anywhere

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def studio(self, *a):
        return subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", *a], capture_output=True, text=True, env=self.env)

    def test_new_build_render(self):
        r = self.studio("new", NAME)
        self.assertEqual(r.returncode, 0, r.stderr)
        fj = self.d / "film.json"   # specs/073: a new film waits for its Board; this test is about render, not the Board
        doc = json.loads(fj.read_text())
        self.assertTrue(doc.pop("board"))
        fj.write_text(json.dumps(doc))
        r = self.studio("build", NAME, "--cpu")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(sorted(p.name for p in (self.d / "out" / ".stills").iterdir()), ["S1.png", "S2.png"])
        r = self.studio("render", NAME, "--no-mix", "--scale", "0.25")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        from ae import splice
        self.assertEqual(splice.frame_count(self.d / "out" / f"{NAME}-raw.mp4"), 120)
        r = self.studio("fix", NAME)
        self.assertEqual(r.returncode, 2)
        self.assertIn("no shot code changed", r.stdout)


if __name__ == "__main__":
    unittest.main()
