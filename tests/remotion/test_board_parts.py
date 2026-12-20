"""specs/075: the Board of a Remotion film in parts. Each part is approved on its own, fix waits only for the parts of
its shots, a change in one part never makes another approve again, and films without parts work as before."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "remotion"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import board, boardcheck, boardparts, points  # noqa: E402
from test_board import drawer, fake_film  # noqa: E402

quiet = lambda *_: None  # noqa: E731


def set_parts(d: Path, parts) -> None:
    p = d / "episode" / "episode.json"
    ep = json.loads(p.read_text())
    ep["board"] = {"parts": parts}
    p.write_text(json.dumps(ep))


def clean(d: Path, shots) -> None:
    for s in shots:
        for k in boardcheck.RM_ITEMS:
            board.record(d, s, k, True)


class Parts(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = fake_film(Path(self.t.name))
        set_parts(self.d, {"P1": "S1-S2", "P2": {"shots": "S3-S4", "title": "End"}})
        board.build(self.d, blender_build=drawer(), say=quiet)
        clean(self.d, ["S1", "S2", "S3", "S4"])

    def tearDown(self):
        self.t.cleanup()

    def test_parts_from_runs(self):
        pp = boardparts.parts(self.d)
        self.assertEqual(list(pp), ["P1", "P2"])
        self.assertEqual(pp["P2"], {"title": "End", "shots": ["S3", "S4"]})

    def test_approve_one_part_and_fix_waits_only_for_its_parts(self):           # SC-002
        self.assertEqual(boardparts.approve(self.d, "P1", source="chat")[0], 0)
        self.assertEqual(boardparts.state(self.d, "P1"), "approved")
        self.assertEqual(boardparts.gate(self.d, ["S1", "S2"]), [])
        why = boardparts.gate(self.d, ["S3"])
        self.assertEqual(len(why), 1)
        self.assertIn("part P2", why[0])
        self.assertIn("P2", " ".join(boardparts.gate(self.d, None)))
        self.assertNotEqual(points.state(self.d, "board"), "approved")
        self.assertTrue(points.gate(self.d, "board"))

    def test_change_in_one_part_keeps_the_other_approved(self):                # SC-001, FR-003
        boardparts.approve(self.d, "P1")
        boardparts.approve(self.d, "P2")
        self.assertEqual(points.state(self.d, "board"), "approved")
        self.assertEqual(points.gate(self.d, "board"), [])
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("<circle r={t} />", "<circle r={t * 3} />"))       # S4 only
        self.assertEqual(boardparts.state(self.d, "P1"), "approved")
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")
        self.assertEqual(points.state(self.d, "board"), "stale")
        self.assertEqual(boardparts.gate(self.d, ["S1"]), [])

    def test_open_note_blocks_only_its_part(self):
        board.note_add(self.d, "S3", "the cup floats")
        self.assertEqual(boardparts.approve(self.d, "P2")[0], 1)
        self.assertEqual(boardparts.approve(self.d, "P1")[0], 0)
        with self.assertRaises(board.BoardError):
            boardparts.send(self.d, "P2")
        self.assertEqual(boardparts.send(self.d, "P1")["round"], 1)

    def test_approving_the_board_approves_every_clean_part(self):
        board.note_add(self.d, "S4", "wrong hand")
        code, why = points.approve(self.d, "board", source="chat")
        self.assertEqual(code, 1)
        self.assertIn("P2", " ".join(why))
        self.assertEqual(boardparts.state(self.d, "P1"), "approved")

    def test_bad_declaration(self):
        set_parts(self.d, {"P1": "S1-S2"})
        with self.assertRaises(board.BoardError) as e:
            boardparts.parts(self.d)
        self.assertIn("S3", e.exception.message)
        set_parts(self.d, {"P1": "S1-S3", "P2": "S3-S4"})
        with self.assertRaises(board.BoardError):
            boardparts.parts(self.d)
        self.assertTrue(boardparts.gate(self.d, ["S1"]))                   # a bad declaration never lets video through

    def test_summary_for_the_app(self):
        boardparts.approve(self.d, "P1")
        rows = {r["id"]: r for r in boardparts.summary(self.d)}
        self.assertEqual(rows["P1"]["state"], "approved")
        self.assertEqual(rows["P2"]["state"], "ready")
        self.assertEqual(rows["P2"]["problems"], 0)


def colour_drawer(rgb):
    from PIL import Image, ImageDraw

    def draw(film, job):
        j = json.loads(Path(job).read_text())
        for f in j["frames"]:
            im = Image.new("RGB", (480, 270), (40, 90, 160))
            ImageDraw.Draw(im).rectangle([200, 100, 280, 170], fill=rgb)
            im.save(Path(j["out"]) / f"{f['key']}.jpg")
        return {"mode": "gpu", "renderer": "gpu", "frames": j["frames"]}
    return draw


class SamePicture(unittest.TestCase):                                        # FR-011
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.d = fake_film(Path(self.t.name))
        set_parts(self.d, {"P1": "S1-S2", "P2": "S3-S4"})
        board.build(self.d, blender_build=colour_drawer((240, 200, 40)), say=quiet)
        clean(self.d, ["S1", "S2", "S3", "S4"])
        self.assertEqual(boardparts.approve(self.d, "P2")[0], 0)
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("<circle r={t} />", "<circle r={t * 3} />"))       # S4's code changes

    def tearDown(self):
        self.t.cleanup()

    def redraw(self, rgb):
        board.build(self.d, ["S4"], blender_build=colour_drawer(rgb), say=quiet)
        clean(self.d, ["S4"])

    def test_old_still_waits(self):
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")

    def test_same_picture_keeps_the_approval(self):
        self.redraw((240, 200, 40))
        self.assertEqual(boardparts.state(self.d, "P2"), "approved")
        a = points.load(self.d)["approved"]["board@P2"]
        self.assertEqual(a["fingerprint"], boardparts.fingerprint(self.d, "P2"))
        self.assertIn("carried_at", a)
        self.assertEqual(boardparts.gate(self.d, ["S4"]), [])

    def test_changed_picture_asks_again(self):
        self.redraw((200, 40, 40))
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")
        self.assertTrue(boardparts.gate(self.d, ["S4"]))
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")          # the answer is remembered, not recomputed

    def test_resent_after_a_change_can_be_approved(self):              # coin-flip 2026-12-20: C01 stuck as "stale"
        self.redraw((200, 40, 40))
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")
        boardparts.send(self.d, "P2")
        self.assertEqual(boardparts.state(self.d, "P2"), "waiting")
        self.assertEqual(boardparts.approve(self.d, "P2")[0], 0)
        self.assertEqual(boardparts.state(self.d, "P2"), "approved")

    def test_changed_check_or_note_asks_again(self):
        self.redraw((240, 200, 40))
        board.record(self.d, "S4", "light", False, "no light source")
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")

    def test_an_approval_from_before_has_no_copy(self):
        boardparts._pics_path(self.d, "P2").unlink()
        self.redraw((240, 200, 40))
        self.assertEqual(boardparts.state(self.d, "P2"), "stale")


class Chapters(unittest.TestCase):
    def test_parts_by_chapter(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            ep = json.loads((d / "episode" / "episode.json").read_text())
            ep["chapters"] = [{"id": "C01", "beat": 1, "title": "One"}, {"id": "C02", "beat": 2, "title": "Two"}]
            ep["board"] = {"parts": "chapters"}
            (d / "episode" / "episode.json").write_text(json.dumps(ep))
            tp = d / "episode" / "timeline.json"
            tl = json.loads(tp.read_text())
            tl["shots"] = [{"id": g["shot"]} for g in tl["segments"]]
            tp.write_text(json.dumps(tl))
            (d / "episode" / "chapters.json").write_text(json.dumps(
                [{"id": "C01", "beat": 1, "title": "One", "s": 0.0, "e": 4.0}, {"id": "C02", "beat": 2, "title": "Two", "s": 4.0, "e": 8.0}]))
            pp = boardparts.parts(d)
            self.assertEqual({k: v["shots"] for k, v in pp.items()}, {"C01": ["S1", "S2"], "C02": ["S3", "S4"]})
            self.assertEqual(pp["C02"]["title"], "Two")


class NoParts(unittest.TestCase):                                            # US2: as before
    def test_film_without_parts_keeps_one_review(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            board.build(d, blender_build=drawer(), say=quiet)
            clean(d, ["S1", "S2", "S3", "S4"])
            self.assertFalse(boardparts.declared(d))
            self.assertEqual(boardparts.parts(d), {})
            self.assertEqual(boardparts.summary(d), [])
            self.assertEqual(points.state(d, "board"), "ready")
            self.assertTrue(points.gate(d, "board"))
            self.assertEqual(points.approve(d, "board", source="chat")[0], 0)
            self.assertEqual(points.state(d, "board"), "approved")
            self.assertEqual(points.gate(d, "board"), [])
            self.assertFalse(any(k.startswith("board@") for k in points.load(d)["approved"]))


if __name__ == "__main__":
    unittest.main()
