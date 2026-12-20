"""specs/073: the Board of a Remotion film (flipbooks, 15-item check, gate, shared parts).
No browser: the drawer is a stub that writes plain frames; the real GPU path is `remotion frames`."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "remotion"))
from filmcheck import board, boardcheck, points  # noqa: E402
import flipbook  # noqa: E402

SHOTS = """import React from 'react';
import { Bed } from './k01';
export const S1: React.FC<{t: number}> = ({ t }) => <g><Bed t={t} /></g>;
export const S2: React.FC<{t: number}> = ({ t }) => <g><rect x={t} /></g>;
export const S3: React.FC<{t: number}> = ({ t }) => <g><Bed t={t} /><circle r={2} /></g>;
export const S4: React.FC<{t: number}> = ({ t }) => <g><circle r={t} /></g>;
"""
HELPER = """import React from 'react';
export const Bed: React.FC<{t: number}> = ({ t }) => <rect width={300} height={40 + t * 0} />;
export const Sofa: React.FC<{t: number}> = ({ t }) => <rect width={260} height={50} />;
"""


def fake_film(root: Path, board_on: bool = True) -> Path:
    d = root / "films" / "board-fake"
    (d / "episode").mkdir(parents=True)
    doc = {"engine": "remotion", "slug": "board-fake", "fps": 30, "method": "whatif"}
    if board_on:
        doc["board"] = True
    (d / "film.json").write_text(json.dumps(doc))
    segs = [{"shot": f"S{i + 1}", "a": 60 * i, "b": 60 * (i + 1), "chapter": "C01" if i < 2 else "C02"} for i in range(4)]
    (d / "episode" / "timeline.json").write_text(json.dumps({"slug": "board-fake", "fps": 30, "total": 240,
                                                             "segments": segs}))
    (d / "episode" / "episode.json").write_text(json.dumps({"title": "x", "script": []}))
    (d / "episode" / "shots.tsx").write_text(SHOTS)
    (d / "episode" / "k01.tsx").write_text(HELPER)
    (d / "episode" / "index.tsx").write_text("export default 1;\n")
    (d / "episode" / "parts.tsx").write_text("export const P = 1;\n")
    return d


def drawer(mode="gpu", calls=None):
    from PIL import Image

    def draw(film, job):
        j = json.loads(Path(job).read_text())
        if calls is not None:
            calls.append([f["key"] for f in j["frames"]])
        for f in j["frames"]:
            Image.new("RGB", (480, 270), (40, 90, 160)).save(Path(j["out"]) / f"{f['key']}.jpg")
        return {"mode": mode, "renderer": mode, "frames": j["frames"]}
    return draw


class Frames(unittest.TestCase):
    def test_still_mode_is_one_mid_frame(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "episode").mkdir()
            (Path(t) / "episode" / "episode.json").write_text('{"board": {"frames": 1}}')
            self.assertEqual(flipbook.count({"dir": t}), 1)
        self.assertEqual(flipbook.frames_for({"dir": "/nowhere"}, [("S1", 0, 30)], 1)["S1"], [15])

    def test_five_frames_spread_inside_the_shot(self):
        fs = flipbook.frames_for({"dir": "/nowhere"}, [("S1", 100, 160)], 5)["S1"]
        self.assertEqual(len(fs), 5)
        self.assertTrue(all(100 <= f < 160 for f in fs))
        self.assertEqual(fs, sorted(fs))
        self.assertLess(fs[0], 110)
        self.assertGreater(fs[-1], 150)

    def test_short_shot_has_distinct_frames(self):
        fs = flipbook.frames_for({"dir": "/nowhere"}, [("S1", 10, 13)], 5)["S1"]
        self.assertEqual(len(fs), len(set(fs)))
        self.assertTrue(all(10 <= f < 13 for f in fs))


class Items(unittest.TestCase):
    def test_remotion_items_are_the_11_points_and_4_physical(self):
        it = boardcheck.items_for("remotion")
        self.assertEqual(len(it), 15)
        for k in ("contact", "cause", "task", "place"):
            self.assertEqual(it[k][0], "block")
        self.assertEqual(set(boardcheck.RM_WHATIF) | {"contact", "cause", "task", "place"}, set(it))

    def test_ae_items_unchanged(self):
        self.assertEqual(boardcheck.base_items("ae"), boardcheck.ITEMS)
        self.assertNotIn("contact", boardcheck.items_for("ae"))


class Build(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = fake_film(Path(self.t.name))

    def tearDown(self):
        self.t.cleanup()

    def test_build_all_then_only_changed(self):
        r = board.build(self.d, blender_build=drawer(), say=lambda *_: None)
        self.assertEqual(r["built"], ["S1", "S2", "S3", "S4"])
        from PIL import Image
        with Image.open(self.d / "board" / "S1.jpg") as im:
            self.assertGreater(im.width, 4 * im.height)                   # one strip of five frames
        self.assertEqual(board.build(self.d, blender_build=drawer(), say=lambda *_: None)["built"], [])
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("<rect x={t} />", "<rect x={t * 2} />"))
        self.assertEqual(board.stale(self.d, board.film(self.d)), ["S2"])

    def test_shared_part_reaches_every_shot_that_uses_it(self):           # SC-005
        board.build(self.d, blender_build=drawer(), say=lambda *_: None)
        p = self.d / "episode" / "k01.tsx"
        p.write_text(p.read_text().replace("height={40 + t * 0}", "height={44}"))
        self.assertEqual(board.stale(self.d, board.film(self.d)), ["S1", "S3"])

    def test_software_drawing_stops(self):
        with self.assertRaises(board.BoardError) as e:
            board.build(self.d, blender_build=drawer("software"), say=lambda *_: None)
        self.assertEqual(e.exception.exit_code(), 3)

    def test_check_send_and_selfcheck_write_through(self):
        board.build(self.d, ["S1"], blender_build=drawer(), say=lambda *_: None)
        board.record(self.d, "S1", "contact", False, "sits in the air above the bed")
        s = board.summary(self.d)["shots"]["S1"]
        self.assertEqual(s["state"], "failing")
        self.assertEqual(len(s["pending"]), 14)
        for k in boardcheck.RM_ITEMS:
            board.record(self.d, "S1", k, True)
        self.assertEqual(board.summary(self.d)["shots"]["S1"]["state"], "clean")
        sc = json.loads((self.d / "selfcheck.json").read_text())
        self.assertEqual(set(sc["shots"]["S1"]["points"].values()), {"pass"})
        self.assertIn("S2", " ".join(board.problems(self.d)))              # other shots have no flipbook yet
        with self.assertRaises(board.BoardError):
            board.send(self.d)

    def test_unknown_item_refused(self):
        board.build(self.d, ["S1"], blender_build=drawer(), say=lambda *_: None)
        with self.assertRaises(Exception):
            board.record(self.d, "S1", "perspective_x", True)

    def test_meta_has_chapter_start_len(self):
        m = board.shot_meta(board.film(self.d))
        self.assertEqual(m["S3"]["start"], 4.0)
        self.assertEqual(m["S3"]["len"], 2.0)


class Clips(unittest.TestCase):                                              # specs/075 FR-012
    def test_clip_per_shot_only_when_the_video_matches_the_code(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            board.build(d, blender_build=drawer(), say=lambda *_: None)
            F, _ = board._rm()
            rm = F.load(d)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=30:d=8",
                            "-f", "lavfi", "-i", "sine=f=440:d=8", "-shortest", "-pix_fmt", "yuv420p", str(F.raw(rm))],
                           check=True)
            h = F.shot_hashes(rm)
            h["S3"] = "older"                                    # S3 was drawn from other code
            F.write_record(rm, {"shot_hashes": h})
            r = board.cut_clips(d)
            self.assertEqual(r["cut"], ["S1", "S2", "S4"])
            self.assertEqual(r["old"], ["S3"])
            self.assertTrue((d / "board" / "clips" / "S1.mp4").is_file())
            rows = board.summary(d)["shots"]
            self.assertEqual(rows["S1"]["clip"], "board/clips/S1.mp4")
            self.assertIsNone(rows["S3"]["clip"])
            p = d / "episode" / "shots.tsx"                      # S4 changes after the cut: its clip is hidden
            p.write_text(p.read_text().replace("<circle r={t} />", "<circle r={t * 3} />"))
            self.assertIsNone(board.summary(d)["shots"]["S4"]["clip"])


class Point(unittest.TestCase):
    def test_board_on_for_new_films_only(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            self.assertIn("board", points.load(d)["on"])
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t), board_on=False)
            self.assertNotIn("board", points.load(d)["on"])
            self.assertIsNone(points.skip_reason(d, "board"))

    def test_gate_waits_for_the_board(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            self.assertTrue(points.gate(d, "board"))
            d2 = fake_film(Path(t) / "b", board_on=False)
            self.assertEqual(points.gate(d2, "board"), [])


if __name__ == "__main__":
    unittest.main()
