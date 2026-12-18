"""specs/076 R5: approvals that follow the pictures (picapprove), shared by Board parts, Design groups, part videos."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from filmcheck import picapprove, points  # noqa: E402


def png(p: Path, extra: str = "") -> Path:
    vf = "drawbox=x=200:y=200:w=400:h=300:color=red:t=fill" + extra
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0xEFE7D4:s=1920x1080", "-frames:v", "1",
                    "-vf", vf, str(p)], check=True)
    return p


class PicApprove(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "f"
        self.d.mkdir()
        (self.d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": "f", "fps": 30}))
        self.a = png(self.d / "a.png")
        self.snap = self.d / "x" / ".approved" / "k.json"
        picapprove.snapshot(self.snap, {"D1": self.a}, "aux1")
        points._save(self.d, lambda rv: rv["approved"].__setitem__("design@sets", {"fingerprint": "old", "at": "t"}))

    def tearDown(self):
        self.tmp.cleanup()

    def fp(self):
        return points.load(self.d)["approved"]["design@sets"]["fingerprint"]

    def test_same_picture_carries(self):
        b = png(self.d / "b.png")
        self.assertTrue(picapprove.carry(self.d, "design@sets", self.snap, {"D1": b}, "aux1", "new"))
        self.assertEqual(self.fp(), "new")
        self.assertIn("carried_at", points.load(self.d)["approved"]["design@sets"])

    def test_a_thin_line_refuses_and_is_remembered(self):
        b = png(self.d / "b.png", ",drawbox=x=900:y=0:w=3:h=1080:color=black:t=fill")
        self.assertFalse(picapprove.carry(self.d, "design@sets", self.snap, {"D1": b}, "aux1", "new"))
        self.assertEqual(self.fp(), "old")
        self.assertEqual(picapprove.load(self.snap)["no"], "new")

    def test_changed_aux_or_missing_picture_refuses(self):
        b = png(self.d / "b.png")
        self.assertFalse(picapprove.carry(self.d, "design@sets", self.snap, {"D1": b}, "aux2", "new"))
        self.assertFalse(picapprove.carry(self.d, "design@sets", self.snap, {"D1": None}, "aux1", "new2"))
        self.assertFalse(picapprove.carry(self.d, "design@sets", self.snap, {"D9": b}, "aux1", "new3"))
        self.assertEqual(self.fp(), "old")

    def test_matches_per_picture(self):
        b = png(self.d / "b.png")
        self.assertEqual(picapprove.matches(picapprove.load(self.snap), {"D1": b, "D2": b}), {"D1": True, "D2": False})


if __name__ == "__main__":
    unittest.main()
