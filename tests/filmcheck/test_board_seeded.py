"""specs/045 T054 (SC-003, SC-004): the Board seeded film. Every fault the studio can measure is caught on a build,
the clean shot stays clean, the foreground-blur share is counted, and drawing a key frame stays under 15 s a shot
(fake engines: this times the Board's own work; quickstart.md has the real-build run with Claude's look)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from filmcheck import board, boardcheck  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures" / "board_seeded"


class Seeded(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="seeded."))
        self.old = os.environ.get("STUDIO_ROOT")
        os.environ["STUDIO_ROOT"] = str(self.root)
        self.d = self.root / "films" / "seeded"
        shutil.copytree(FIX, self.d)
        self.exp = json.loads((FIX / "expected.json").read_text())
        from PIL import Image
        self.png = self.root / "plate.png"
        Image.new("RGB", (960, 540), (120, 110, 90)).save(self.png)
        self.mp4 = self.root / "ae.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=960x540:r=30:d=8",
                        "-pix_fmt", "yuv420p", str(self.mp4)], check=True)

    def tearDown(self):
        if self.old is None:
            os.environ.pop("STUDIO_ROOT", None)
        else:
            os.environ["STUDIO_ROOT"] = self.old
        shutil.rmtree(self.root, ignore_errors=True)

    def fake_ae(self, d, shots):
        return {"master": str(self.mp4), "marks": [[i * 1.5, i * 1.5 + 1.5, "", s] for i, s in enumerate(shots)]}

    def fake_blender(self, d, doc, shots, frames):
        return {"gpu": "OPTIX", "shots": {s: str(self.png) for s in shots}}

    def test_machine_faults_caught_and_time(self):
        t = time.time()
        r = board.build(self.d, say=lambda x: None, ae_build=self.fake_ae, blender_build=self.fake_blender)
        per_shot = (time.time() - t) / len(r["built"])
        self.assertEqual(sorted(r["built"]), sorted(json.loads((FIX / "film.json").read_text())["shots"]))
        self.assertLessEqual(per_shot, self.exp["build_seconds_per_shot_max"])
        shots = board.load(self.d)["shots"]

        def caught(f):                                       # failed on at least one of its shots
            return any(not ((shots[s]["items"].get(f["item"]) or {"ok": True})["ok"]) for s in f["shots"])

        faults = self.exp["faults"]
        self.assertGreaterEqual(len(faults), 10)
        self.assertTrue({f["item"] for f in faults} <= set(boardcheck.ITEMS))
        mach = [f for f in faults if f["by"] == "machine"]
        missed = [f["id"] for f in mach if not caught(f)]
        self.assertEqual(missed, [], "machine faults the Board did not catch")
        for s in self.exp["clean"]:                          # no false alarm on the clean shot
            self.assertTrue(all(x["ok"] for x in shots[s]["items"].values()), shots[s]["items"])
        share, n = boardcheck.fg_blur_share(self.d, board.film(self.d))
        self.assertEqual([round(share * n), n], self.exp["fg_blur_share"])
        # a blocking machine fault keeps the Board from being sent
        with self.assertRaises(board.BoardError):
            board.send(self.d)

    def test_claude_faults_complete_the_rate(self):
        """With Claude's look recorded for the faults only a real picture shows, the Board catches them all (SC-003 ≥ 90 %)."""
        board.build(self.d, say=lambda x: None, ae_build=self.fake_ae, blender_build=self.fake_blender)
        for f in self.exp["faults"]:
            if f["by"] == "claude":
                board.record(self.d, f["shots"][-1], f["item"], False, f["seeded"])
        shots = board.load(self.d)["shots"]
        hit = sum(1 for f in self.exp["faults"]
                  if any(not ((shots[s]["items"].get(f["item"]) or {"ok": True})["ok"]) for s in f["shots"]))
        self.assertGreaterEqual(hit / len(self.exp["faults"]), 0.9)


if __name__ == "__main__":
    unittest.main()
