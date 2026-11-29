"""specs/042 US2: strips per shot and two-pass strip labels with agreement (T006, T008, T010)."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from PIL import Image

from helpers import REPO, Project
from sl import refset, shots, strips

sys.path.insert(0, str(REPO / "tools"))
from filmcheck import labeler  # noqa: E402

FAKE = REPO / "tests/online/fake_claude"


def make_set(p: Project):
    d = p.dir / "references" / "demo"
    (d / "videos").mkdir(parents=True)
    prof = d / "profile" / "v01"
    prof.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=6",
                    "-pix_fmt", "yuv420p", str(d / "videos" / "v01.mp4")], check=True)
    data = refset.new_set("demo", "files", [])
    data["videos"] = [{"id": "v01", "file": "v01.mp4", "state": "measured", "fps": 30.0, "duration": 6.0}]
    refset.save("demo", data)
    (prof / "video.json").write_text(json.dumps({"fps": 30.0, "segments": [[0, 6]]}))
    rows = [{"id": "S001", "t0": 0.0, "t1": 3.0}, {"id": "S002", "t0": 3.0, "t1": 4.2},
            {"id": "S003", "t0": 4.2, "t1": 4.5, "short": True}, {"id": "S004", "t0": 4.5, "t1": 6.0}]
    (prof / "shots.json").write_text(json.dumps({"video": "v01", "shots": rows}))
    return d, prof


class Strips(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        self.old = {k: os.environ.get(k) for k in ("STUDIO_CLAUDE_BIN", "FAKE_STRIP_LABELS")}
        os.environ["STUDIO_CLAUDE_BIN"] = str(FAKE)

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.p.close()

    def test_times(self):
        self.assertEqual(len(strips.times(0, 3)), 5)
        self.assertEqual(len(strips.times(0, 1.2)), 3)
        t = strips.times(10, 12)
        self.assertGreater(t[0], 10)
        self.assertLess(t[-1], 12)

    def test_strips_and_two_pass_labels(self):
        d, prof = make_set(self.p)
        self.assertEqual(strips.strips_set("demo", log=lambda *_: None), 3)
        im = Image.open(prof / "shot-strips" / "S001.jpg")
        self.assertEqual(im.size, (5 * 320 + 4 * 4, 180))
        self.assertEqual(Image.open(prof / "shot-strips" / "S002.jpg").size, (3 * 320 + 2 * 4, 180))   # 1.2 s → 3 frames
        self.assertFalse((prof / "shot-strips" / "S003.jpg").exists())                                  # short: none
        fake = self.p.dir / "fake.json"
        fake.write_text(json.dumps({"S001": {"a": ["wide", "med", "eye"], "b": ["wide", "med", "eye"]},
                                    "S002": {"a": ["wide", "wide", "eye"], "b": ["cu", "cu", "eye"]}}))
        os.environ["FAKE_STRIP_LABELS"] = str(fake)
        self.assertTrue(shots.has_strips("demo"))
        t = shots.label_strips_set("demo", workers=2, log=lambda *_: None)
        self.assertEqual((t["shots"], t["agree"]), (3, 2))
        rows = {r["id"]: r for r in json.loads((prof / "shots.json").read_text())["shots"]}
        self.assertEqual((rows["S001"]["scale"], rows["S001"]["scale_end"]), ("wide", "med"))      # push-in kept
        self.assertNotIn("scale", rows["S002"])                                                    # disagree: out
        self.assertFalse(rows["S002"]["labels"]["agree"])
        rev = json.loads((d / "profile" / "label-review.json").read_text())
        self.assertEqual([x["ref"] for x in rev], ["v01:S002"])
        self.assertTrue(list((d / "profile" / "label-review").glob("review-*.jpg")))

    def test_agree_rule(self):
        a = {"scale": "wide", "scale_end": "med", "angle": "eye"}
        self.assertTrue(labeler.agree(a, {**a, "scale": "med"}))                 # one step
        self.assertFalse(labeler.agree(a, {**a, "scale": "cu"}))                 # two steps
        self.assertFalse(labeler.agree(a, {**a, "angle": "low"}))
        self.assertFalse(labeler.agree(a, {**a, "scale": "insert"}))
        self.assertFalse(labeler.agree(a, None))

    def test_sheet_reversed_caption(self):
        d, prof = make_set(self.p)
        strips.strips_set("demo", log=lambda *_: None)
        rows = [r for r in json.loads((prof / "shots.json").read_text())["shots"] if r.get("strip")]
        g = strips.sheets(prof, rows, prof / "x", "t", reverse=True)
        self.assertEqual(g[0][1], ["S001", "S002", "S004"])
        self.assertTrue(Path(g[0][0]).exists())


if __name__ == "__main__":
    unittest.main()
