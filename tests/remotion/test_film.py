"""film.json + timeline.json checks, engine refusals (FR-004, FR-005, FR-020)."""
import json
import subprocess
import sys
import unittest

from rmfake import FakeEngine, ROOT, make_film, F

sys.path.insert(0, str(ROOT / "tools"))
from ae import film as aefilm  # noqa: E402


class FilmTest(unittest.TestCase):
    def test_load_and_ranges(self):
        with FakeEngine() as tmp:
            doc = F.load(make_film(tmp))
            self.assertEqual(F.shots(doc), ["S1", "S2", "S3"])
            self.assertEqual(F.ranges(doc, ["S3", "S1"]), [("S1", 0, 30), ("S3", 60, 90)])
            self.assertEqual(F.marks(doc)[1], [1.0, 2.0, "", "S2"])
            with self.assertRaises(F.RmError) as c:
                F.ranges(doc, ["S9"])
            self.assertEqual(c.exception.exit, 2)

    def test_bad_timelines(self):
        bad = [
            [("S1", 0, 30), ("S2", 31, 60)],          # gap
            [("S1", 0, 30), ("S2", 20, 60)],          # overlap
            [("S1", 0, 30), ("S1", 30, 60)],          # duplicate
        ]
        for i, shots in enumerate(bad):
            with FakeEngine() as tmp:
                d = make_film(tmp, f"bad{i}", shots=(("S1", 0, 30), ("S2", 30, 60)))
                tl = json.loads((d / "episode" / "timeline.json").read_text())
                tl["segments"] = [{"shot": s, "a": a, "b": b} for s, a, b in shots]
                (d / "episode" / "timeline.json").write_text(json.dumps(tl))
                with self.assertRaises(F.RmError, msg=str(shots)):
                    F.load(d)

    def test_engine_refusals(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            self.assertEqual(aefilm.load(d)["engine"], "remotion")
            with self.assertRaises(aefilm.FilmError) as c:
                aefilm.require_ae(d)
            self.assertIn("remotion", c.exception.message)
            (d / "film.json").write_text(json.dumps({"engine": "ae", "shots": ["S1"], "ae_files": []}))
            with self.assertRaises(F.RmError) as c:
                F.load(d)
            self.assertIn("ae build", c.exception.message)
            (d / "film.json").unlink()
            with self.assertRaises(F.RmError) as c:
                F.load(d)
            self.assertIn("bin/studio render", c.exception.message)

    def test_page_render_refuses(self):
        name = "rmtest-refuse"
        d = ROOT / "films" / name
        d.mkdir(parents=True, exist_ok=True)
        try:
            (d / "film.json").write_text('{"engine": "remotion", "slug": "x"}')
            r = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "render", name], capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("remotion render", r.stderr)
        finally:
            import shutil
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
