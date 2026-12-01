"""angles map / place / board / CLI (specs/043 T008, T024): the map draws, the placement matches the projection, the
qc angles exit codes, the storyboard has one cell per shot."""
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import PIL  # noqa: F401
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False
from filmcheck import blocking as bk  # noqa: E402
import anglesynth as syn  # noqa: E402

TWO = ["mom", "kid"]


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="anglemap."))
        self._env = {k: os.environ.get(k) for k in ("STUDIO_ROOT", "STUDIO_JOB")}
        os.environ.pop("STUDIO_JOB", None)
        os.environ["STUDIO_ROOT"] = str(self.root)
        syn.style(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        for k, v in self._env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def cli(self, *argv):
        from filmcheck import cli
        o, e = io.StringIO(), io.StringIO()
        with redirect_stdout(o), redirect_stderr(e):
            code = cli.main(list(argv))
        return code, o.getvalue(), e.getvalue()


class Place(Base):
    def test_place_matches_projection_and_flip(self):
        from filmcheck import anglemap
        d = syn.make(self.root, "p", [("S1", "wide", TWO), ("S2", "reverse", TWO)], style="sty")
        b = bk.load(d)
        p = anglemap.place(b, "S1")
        v = bk.View.of("wide", syn.VIEWS["wide"])
        foot = v.project((-0.8, 2.6, 0.0))
        self.assertAlmostEqual(p["mom"]["x"], foot[0], delta=1)
        self.assertAlmostEqual(p["mom"]["y"], foot[1], delta=1)
        self.assertEqual(p["mom"]["flip"], 1)                          # mom looks +x: screen right from side B
        self.assertEqual(p["kid"]["flip"], -1)
        self.assertEqual(anglemap.place(b, "S2")["mom"]["flip"], -1)  # from side A the screen sides swap
        kid = b.cast_at(b.scene_of["S1"], "S1")["kid"]
        self.assertAlmostEqual(p["kid"]["scale"], v.person(kid["at"], kid["h"])["px"] / bk.KID_PX, places=3)


@unittest.skipUnless(HAVE_PIL, "Pillow (tools/.venv)")
class Draw(Base):
    def test_map_board_and_cli(self):
        from PIL import Image
        d = syn.make(self.root, "m", [("S1", "wide", TWO), ("S2", "ots_kid", TWO), ("S3", "reverse", TWO)], style="sty")
        code, out, _ = self.cli("angles", "map", "m")
        self.assertEqual(code, 0)
        self.assertIn("S3: scene A · reverse · side A", out)
        im = Image.open(d / "angles" / "map-A.png")
        self.assertEqual(im.size, (1000, 800))
        self.assertGreater(len(im.convert("RGB").getcolors(maxcolors=1 << 20) or []), 5)
        code, out, _ = self.cli("qc", "angles", "m")
        self.assertEqual(code, 1)
        self.assertIn("S2>S3 cut_180 @6.0s", out)
        self.assertEqual(self.cli("angles", "board", "m")[0], 0)
        self.assertTrue((d / "angles" / "board-A.jpg").is_file())
        self.assertEqual(self.cli("angles", "place", "m", "--write")[0], 0)
        self.assertEqual(sorted(json.loads((d / "ae" / "data" / "place.json").read_text())), ["S1", "S2", "S3"])

    def test_board_has_one_cell_per_shot(self):
        from PIL import Image
        from filmcheck import anglecli
        shots = [("S1", "wide", TWO), ("S2", "ots_kid", TWO), ("S3", "ots_mom", TWO), ("S4", "two", TWO),
                 ("S5", "wide", TWO)]
        d = syn.make(self.root, "b", shots, style="sty")
        anglecli.board(d)
        im = Image.open(d / "angles" / "board-A.jpg")
        self.assertEqual(im.size, (600 + 40 + 4 * (360 + 16) + 20, max(480 + 80, 70 + 2 * (203 + 56))))   # 5 cells: 2 rows of 4
        v = anglecli.view(d)
        self.assertEqual([x["shot"] for x in v["scenes"][0]["shots"]], ["S1", "S2", "S3", "S4", "S5"])

    def test_no_blocking_is_exit_2(self):
        d = syn.make(self.root, "n", [("S1", "wide", TWO)], style="sty")
        (d / "blocking.json").unlink()
        code, _, err = self.cli("angles", "map", "n")
        self.assertEqual(code, 2)
        self.assertIn("no blocking.json", err)


if __name__ == "__main__":
    unittest.main()
