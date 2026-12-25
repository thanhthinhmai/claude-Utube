"""specs/085: the real Node program draws <Plate> and at(): the picture of each tick of the shot's clock, the drawn
thing on its metre, and a clear stop outside the pictures or behind the camera."""
import gzip
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from rmfake import F, ROOT

import engine
import ffpath
import platefake as PF
import plates


class PlateNode(unittest.TestCase):
    NAME = "rmtest-plates-node"

    @classmethod
    def setUpClass(cls):
        cls.d = ROOT / "films" / cls.NAME
        shutil.rmtree(cls.d, ignore_errors=True)
        cls.tmp = Path(tempfile.mkdtemp(prefix="platenode-"))
        subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "new", cls.NAME, "--renderer", "remotion"], check=True,
                       capture_output=True)

    @classmethod
    def tearDownClass(cls):
        ffpath._STATE["bundles"] = {}
        shutil.rmtree(cls.d, ignore_errors=True)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def draw(self, body: str, only: list, n=5, first=0):
        """S1 drawn as `body` with a view of n pictures from tick `first`; the SVGs and the view."""
        v = PF.view(self.d, "yard/pan", n, first=first)
        plates.write(F.load(self.d), {"yard_pan": v})
        PF.shots(self.d, {"S1": ("red", body), "S2": ("blue", "<g />")})
        doc = F.load(self.d)
        ffpath._STATE["bundles"] = {}
        prog = ffpath.bundle(doc, engine.bundle_key(doc, F.hashes(doc)))
        out = Path(tempfile.mkdtemp(dir=self.tmp)) / "svg"
        ffpath.frames(doc, prog, 0, 0, out, only=only)
        return [gzip.decompress((out / f"f{i:06d}.svg.gz").read_bytes()).decode() for i in range(len(only))], v, out

    def fails(self, body: str, only: list, **kw) -> str:
        with self.assertRaises(F.RmError) as e:
            self.draw(body, only, **kw)
        return e.exception.message

    def test_each_tick_its_picture_and_the_metre(self):
        dot = "const p = at(P.yard_pan, t, 1, 0, 2.5); return <Plate view={P.yard_pan} t={t}><circle cx={p.x} cy={p.y} r={p.s / 10} /></Plate>;"
        svgs, v, out = self.draw("{ " + dot + " }", [0, 3])
        got = json.loads((out / "hrefs.json").read_text())
        self.assertEqual([got["0"], got["1"]], [[plates.href(v["src"][0])], [plates.href(v["src"][3])]])
        # 5 m in front of the camera, 1 m right and 1 m up of it: 300 / 5 = 60 px per metre from the middle of the frame
        for s in svgs:
            c = {k: float(x) for k, x in re.findall(r'\b(cx|cy|r)="([-\d.]+)"', re.search(r"<circle[^>]*>", s).group(0))}
            self.assertAlmostEqual(c["cx"], 368 / 1.15 / 2 + 60, places=3)
            self.assertAlmostEqual(c["cy"], 208 / 1.15 / 2 - 60, places=3)
            self.assertAlmostEqual(c["r"], 6, places=3)

    def test_clock_backwards_and_not_from_zero(self):
        _, v, out = self.draw("<Plate view={P.yard_pan} t={14 - t} />", [0, 4], first=10)
        got = json.loads((out / "hrefs.json").read_text())
        self.assertEqual([got["0"], got["1"]], [[plates.href(v["src"][4])], [plates.href(v["src"][0])]])

    def test_clock_past_the_pictures(self):
        m = self.fails("<Plate view={P.yard_pan} t={t} />", [0, 5])
        self.assertIn("S1", m)
        self.assertIn("plate yard/pan has no picture for t = 5 (it has 0..4)", m)

    def test_clock_before_the_pictures(self):
        self.assertIn("no picture for t = 2 (it has 3..7)", self.fails("<Plate view={P.yard_pan} t={t} />", [2], first=3))

    def test_point_behind_the_camera(self):
        m = self.fails("<circle r={at(P.yard_pan, t, 0, -9, 1).s} />", [0])
        self.assertIn("behind the camera at t = 0", m)


if __name__ == "__main__":
    unittest.main()
