"""specs/067 US2 (T011): compare verdicts on synthetic measurements (move, zoom ±1, ease ±0.10, drift sign) and the
compare step end to end with a fake tracker (no video decoding, no GPU)."""
import json
import subprocess
import unittest
from pathlib import Path

from rmfake import F
from test_follow import SET, Base

import compare as CP  # noqa: E402


def m(move="push", zoom=10.0, ease=(0.15, 0.5, 0.85), drift=(40.0, -5.0)):
    return {"move": move, "zoom_pct": zoom, "ease": list(ease) if ease else None, "drift_px": list(drift)}


class Verdict(unittest.TestCase):
    def test_same_passes(self):
        d, ok, why = CP.verdict(m(), m())
        self.assertTrue(ok, why)
        self.assertEqual(d["zoom"], 0)

    def test_move(self):
        self.assertFalse(CP.verdict(m(), m(move="pull", zoom=-10))[1])

    def test_zoom_one_point(self):
        self.assertTrue(CP.verdict(m(zoom=10.0), m(zoom=10.95))[1])
        ok, why = CP.verdict(m(zoom=10.0), m(zoom=11.2))[1:]
        self.assertFalse(ok)
        self.assertIn("zoom", why[0])
        self.assertTrue(CP.verdict(m("pull", -14.6), m("pull", -14.0))[1])     # |zoom| compared

    def test_ease_tenth(self):
        self.assertTrue(CP.verdict(m(), m(ease=(0.24, 0.5, 0.85)))[1])
        ok, why = CP.verdict(m(), m(ease=(0.15, 0.62, 0.85)))[1:]
        self.assertFalse(ok)
        self.assertIn("quarter 2", why[0])

    def test_drift_sign(self):
        self.assertFalse(CP.verdict(m(drift=(40, 0)), m(drift=(-30, 0)))[1])
        self.assertTrue(CP.verdict(m(drift=(10, 0)), m(drift=(-30, 0)))[1])     # small reference drift: no sign rule
        ok, why = CP.verdict(m(drift=(0, 60)), m(drift=(0, -2)))[1:]
        self.assertFalse(ok)
        self.assertIn("drift y", why[0])


class Step(Base):
    def test_compare_writes_file_and_marks_out(self):
        self.follow({"S1": {"ref": "v01:S010"}, "S2": {"ref": "v01:S020"}})
        (self.d / "out").mkdir(exist_ok=True)
        video = self.d / "out" / "fol-final.mp4"
        video.write_bytes(b"x")
        film = {0.0: m(zoom=10.3, ease=(0.16, 0.5, 0.84), drift=(19.0, -9.0)),             # S1 follows S010
                1.0: m(move="pull", zoom=-12.0, ease=(0.38, 1.0, 1.0), drift=(80.0, 12.0))}  # S2: 2.6 points short
        calls = []

        def fake(path, t0, t1):
            calls.append((t0, t1))
            return {**film[round(t0, 2)], "start_speed": 0.1, "reliable": True}
        res = CP.compare(self.d, measure=fake)
        self.assertEqual(calls, [(0.0, 1.0), (1.0, 2.0)])                 # shots cut by the timeline, S3 own
        self.assertEqual(res["summary"]["move"], "2/2")
        self.assertEqual(res["summary"]["out"], ["S2"])
        self.assertEqual(res["summary"]["own"], ["S3"])
        saved = json.loads((self.d / "out" / "compare.json").read_text())
        self.assertFalse(saved["shots"][1]["ok"])
        self.assertTrue(any("zoom" in w for w in saved["shots"][1]["why"]))
        self.assertTrue(CP.table(res)[-1].startswith("move 2/2"))

    def test_no_video(self):
        self.follow({"S1": {"ref": "v01:S010"}})
        with self.assertRaises(CP.FW.FollowError) as e:
            CP.compare(self.d, measure=lambda *a: {})
        self.assertEqual(e.exception.exit, 3)


def clip(path: Path, seconds: float, color: str, size="640x360") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s={size}:r=30:d={seconds}",
                    "-pix_fmt", "yuv420p", str(path)], check=True)


class Files(Base):
    """US2 AC4: strip and side-by-side write their files (stills drawn by a fake renderer, no browser)."""
    def setUp(self):
        super().setUp()
        self.follow({"S1": {"ref": "v01:S010"}, "S2": {"ref": "v01:S020"}})
        self.doc = F.load(self.d)

    def test_missing_reference_video(self):
        import strip as ST
        with self.assertRaises(ST.FW.FollowError) as e:
            ST.strip(self.doc, ["S1"], 3, run=lambda *a: None)
        self.assertEqual(e.exception.exit, 3)
        self.assertIn("learn refetch", e.exception.message)

    def test_strip_and_sbs(self):
        import sbs as SB
        import strip as ST
        clip(self.base / "references" / SET / "videos" / "v01.mp4", 4, "green")
        clip(self.d / "out" / "fol-final.mp4", 3, "red", "1920x1080")

        def fake(doc, jobs, br):
            self.assertEqual(br["renderer"], "software")                 # FR-011: stills on the CPU
            for j in jobs:
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=480x270", "-frames:v", "1",
                                j["out"]], check=True)
        made = ST.strip(self.doc, ["S1"], 3, run=fake)
        self.assertEqual([m[0] for m in made], ["S1"])
        self.assertTrue((self.d / "out" / "strips" / "S1.jpg").stat().st_size > 0)
        out = SB.sbs(self.doc)
        self.assertTrue(out.is_file())
        n = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_frames,width", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout
        w, frames = n.strip().split(",")
        self.assertEqual((int(w), int(frames)), (1920, 90))              # every film frame, reference beside it


if __name__ == "__main__":
    unittest.main()
