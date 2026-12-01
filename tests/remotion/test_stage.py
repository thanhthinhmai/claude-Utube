"""The stage of links (research R2)."""
import os
import unittest

import stage
from rmfake import FakeEngine, RM, make_film


class StageTest(unittest.TestCase):
    def test_links(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            for _ in range(2):                                  # idempotent
                rm = stage.build(d, "demo")
            self.assertEqual(os.readlink(rm / "src" / "engine"), str(RM / "kit"))
            self.assertEqual(os.readlink(rm / "src" / "episodes" / "demo"), str(d / "episode"))
            self.assertEqual(os.readlink(rm / "public" / "demo"), str(d / "public"))
            self.assertEqual(os.readlink(rm / "out" / "demo"), str(d / "out"))
            self.assertTrue((rm / "library" / "sfx").is_dir())
            self.assertIn("EPISODES = [starter]", (rm / "src" / "episodes" / "index.ts").read_text())
            self.assertIn('"preserveSymlinks": true', (rm / "tsconfig.json").read_text())


if __name__ == "__main__":
    unittest.main()
