"""specs/076 US2: default parts, the video of each part (Board first), notes at a second, approvals, and the master
joined from the parts frame exact. No browser: part videos are made with ffmpeg."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "remotion"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import board, boardcheck, boardparts, partvideo, points  # noqa: E402
from test_board import drawer, fake_film  # noqa: E402
from test_board_parts import clean, set_parts  # noqa: E402
import film as F  # noqa: E402
import fixer  # noqa: E402
from ae import splice  # noqa: E402

quiet = lambda *_: None  # noqa: E731


def wf(root: Path) -> Path:
    d = fake_film(root)
    doc = json.loads((d / "film.json").read_text())
    doc["workflow"] = "full"
    (d / "film.json").write_text(json.dumps(doc))
    set_parts(d, {"P1": "S1-S2", "P2": "S3-S4"})
    return d


def fake_video(path: Path, frames: int, color="blue", sound=True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={color}:s=320x180:r=30"]
    if sound:
        cmd += ["-f", "lavfi", "-i", f"sine=f=440:d={frames / 30}"]
    subprocess.run(cmd + ["-frames:v", str(frames), "-pix_fmt", "yuv420p", str(path)], check=True)


def fake_draw(d: Path, pid: str, color="blue"):
    def draw():
        rm = F.load(d)
        pp = boardparts.parts(d)
        rows = F.ranges(rm, pp[pid]["shots"])
        f0, f1 = rows[0][1], rows[-1][2] - 1
        pd = d / "out" / "parts"
        out, prev = pd / f"{pid}.mp4", pd / f"{pid}.prev.mp4"
        if out.is_file():
            out.rename(prev)
        fake_video(out, f1 - f0 + 1, color)
        fake_video(pd / ".video" / f"{pid}.mp4", f1 - f0 + 1, color, sound=False)
        return {"from": f0, "to": f1, "frames": f1 - f0 + 1, "video": f"out/parts/{pid}.mp4",
                "prev": f"out/parts/{pid}.prev.mp4" if prev.is_file() else None, "renderer": "gpu", "seconds": 0.1}
    return draw


def approve_board(d: Path, pid: str) -> None:
    board.build(d, blender_build=drawer(), say=quiet)
    clean(d, boardparts.parts(d)[pid]["shots"])
    code, why = boardparts.approve(d, pid)
    assert code == 0, why


class Drawing(unittest.TestCase):
    def test_sent_with_what_drawing_took(self):                                    # specs/089 US3
        x = {"frames": 1500, "seconds": 750, "per_frame": .5, "left_frames": 15000, "left_s": 7500}
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            approve_board(d, "P1")
            partvideo.render(d, "P1", draw=fake_draw(d, "P1"), say=quiet)
            self.assertNotIn("draw", partvideo.send(d, "P1"), "a film without stage scenes")
            with mock.patch.object(partvideo, "drawing", return_value=x):
                self.assertEqual(x, partvideo.send(d, "P1")["draw"])
            line = partvideo.summary(d)["parts"][0]["drawing"]
            self.assertEqual("1500 pictures drawn at 0.50 s each; left: 15000 pictures, about 2.1 h", line)
        self.assertIn("about 2 min", partvideo.drawing_line({**x, "left_frames": 240, "left_s": 120}))
        self.assertIn("every scene is drawn", partvideo.drawing_line({**x, "left_frames": 0, "left_s": 0}))


class Propose(unittest.TestCase):
    def test_chapters_and_runs(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            ch = {"S1": "C01", "S2": "C01", "S3": "C02", "S4": "C02"}
            with mock.patch.object(board, "chapters", lambda doc: ch):
                p = boardparts.propose(d)
            self.assertEqual(boardparts.propose(d), {"P1": {"title": "", "shots": "S1-S4", "count": 4, "seconds": 8.0}})
            self.assertEqual({k: v["shots"] for k, v in p.items()}, {"C01": "S1-S2", "C02": "S3-S4"})
            boardparts.write_parts(d, p)
            self.assertEqual(list(boardparts.parts(d)), ["C01", "C02"])

    def test_split_at_set_change_near_the_middle(self):
        secs = {f"S{i}": 10.0 for i in range(1, 17)}
        sets = {f"S{i}": ("A" if i <= 6 else "B") for i in range(1, 17)}
        pieces = boardparts._split([f"S{i}" for i in range(1, 17)], secs, sets, 120, 35)
        self.assertEqual([p[0] for p in pieces], ["S1", "S7"])
        self.assertTrue(all(sum(secs[s] for s in p) <= 120 for p in pieces))


class PartVideo(unittest.TestCase):
    def test_waits_for_its_board_then_renders_and_keeps_prev(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            with self.assertRaises(partvideo.PartError):
                partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
            approve_board(d, "P1")
            r = partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
            self.assertFalse(r["unchanged"])
            self.assertEqual(splice.frame_count(d / r["video"]), 120)
            self.assertTrue(partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))["unchanged"])
            r = partvideo.render(d, "P1", force=True, say=quiet, draw=fake_draw(d, "P1", "red"))
            self.assertTrue((d / "out" / "parts" / "P1.prev.mp4").is_file())
            with self.assertRaises(partvideo.PartError):          # P2's Board is not approved
                partvideo.render(d, "P2", say=quiet, draw=fake_draw(d, "P2"))

    def test_approve_stale_and_carry(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            approve_board(d, "P1")
            partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
            self.assertEqual(partvideo.state(d, "P1"), "ready")
            self.assertEqual(partvideo.approve(d, "P1")[0], 0)
            self.assertEqual(partvideo.state(d, "P1"), "approved")
            partvideo.render(d, "P1", force=True, say=quiet, draw=fake_draw(d, "P1"))   # drawn again, same picture
            self.assertEqual(partvideo.state(d, "P1"), "approved")
            s = d / "episode" / "shots.tsx"                         # S2's code changes: the video is older than it
            s.write_text(s.read_text().replace("<rect x={t} />", "<rect x={t * 2} />"))
            self.assertEqual(partvideo.state(d, "P1"), "stale")
            self.assertEqual(partvideo.stale_shots(d, "P1"), ["S2"])
            self.assertTrue(partvideo.gate(d))

    def test_resent_after_a_change_can_be_approved(self):            # coin-flip 2026-12-20: C03 stuck as "stale"
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            approve_board(d, "P1")
            partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
            self.assertEqual(partvideo.approve(d, "P1")[0], 0)
            time.sleep(1.1)                                         # rendered_at is to the second
            partvideo.render(d, "P1", force=True, say=quiet, draw=fake_draw(d, "P1", "red"))   # a new picture
            self.assertEqual(partvideo.state(d, "P1"), "stale")
            partvideo.send(d, "P1")
            self.assertEqual(partvideo.state(d, "P1"), "waiting")
            self.assertEqual(partvideo.approve(d, "P1")[0], 0)
            self.assertEqual(partvideo.state(d, "P1"), "approved")

    def test_video_review_closes_with_the_parts_sent(self):        # coin-flip 2026-12-21: C07+ had no video yet
        sys.path.insert(0, str(ROOT / "tools" / "studio"))
        from studio import reviews
        from studio.store import StudioError
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            r = {"kind": "video", "job_id": "j-test", "id": "r-test"}
            with mock.patch.object(reviews, "film_folder", lambda _j: d), \
                    mock.patch.object(reviews.jobs, "load", lambda _id: {}):
                with self.assertRaises(StudioError):               # nothing sent yet
                    reviews.point_decision(r, "approve", "", "ui", None, "owner")
                approve_board(d, "P1")
                partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
                partvideo.send(d, "P1")
                reviews.point_decision(r, "approve", "", "ui", None, "owner")      # P2 has no video: left alone
            self.assertEqual(partvideo.state(d, "P1"), "approved")
            self.assertEqual(partvideo.state(d, "P2"), "not_reached")

    def test_note_at_a_second_names_the_shot(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            approve_board(d, "P1")
            partvideo.render(d, "P1", say=quiet, draw=fake_draw(d, "P1"))
            n = partvideo.note_add(d, "P1", 2.5, "the hand misses the coin", 30, 40)
            self.assertEqual(n["shot"], "S2")                       # P1 = S1 (0–2 s), S2 (2–4 s)
            self.assertEqual(partvideo.note_add(d, "P1", 0.2, "x")["shot"], "S1")
            with self.assertRaises(partvideo.PartError):
                partvideo.note_add(d, "P1", 9, "after the end")
            self.assertEqual(partvideo.state(d, "P1"), "ready")


class Master(unittest.TestCase):
    def test_gap_or_unapproved_refused_then_joined_frame_exact(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            self.assertTrue(partvideo.gate(d))
            for pid in ("P1", "P2"):
                approve_board(d, pid)
                partvideo.render(d, pid, say=quiet, draw=fake_draw(d, pid))
                self.assertEqual(partvideo.approve(d, pid)[0], 0)
            self.assertEqual(partvideo.gate(d), [])
            self.assertEqual(points.state(d, "video"), "approved")
            os.environ["STUDIO_RM_BROWSER"] = ""
            try:
                rm = F.load(d)
                rec = fixer.master_from_parts(rm, ["P1", "P2"], log=quiet)
            finally:
                os.environ.pop("STUDIO_RM_BROWSER", None)
            self.assertEqual(splice.frame_count(F.raw(rm)), 240)
            self.assertEqual(rec["from_parts"], ["P1", "P2"])
            self.assertEqual(F.build_record(rm)["shot_hashes"], F.shot_hashes(rm))

    def test_part_sound_cut_from_the_voice(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf(Path(t))
            (d / "public").mkdir()
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=300:d=8", str(d / "public" / "voice.wav")],
                           check=True)
            out = d / "x.aac"
            fixer.part_sound(F.load(d), 60, 179, out)
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                               capture_output=True, text=True)
            self.assertAlmostEqual(float(r.stdout), 4.0, delta=0.1)
            self.assertEqual(fixer._range_plan(F.load(d), 60, 179)[0][0], 60)


if __name__ == "__main__":
    unittest.main()
