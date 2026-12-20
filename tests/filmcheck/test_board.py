"""Board (specs/045 US1, T006–T008): the point, key-frame stills with fake AE and Blender builds, the 11-item check,
states, send, fingerprint, notes, the voice/draft gate, and old films left as they were."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import board, boardcheck, camsuggest, points, steps  # noqa: E402
import test_camsuggest as ts  # noqa: E402

ALL = list(boardcheck.ITEMS)


def whatif(d: Path, on: bool = True):
    doc = json.loads((d / "film.json").read_text())
    if on:
        doc["method"] = "whatif"
    else:
        doc.pop("method", None)
    (d / "film.json").write_text(json.dumps(doc))


class Film(ts.Base):
    def setUp(self):
        super().setUp()
        plan = {k: dict(v) for k, v in ts.PLAN.items()}
        plan["S2"].update(engine="blender", set="gym")
        plan["S1"]["camera"] = {"size": "med", "move": "push", "start": {"scale": 1.2, "cx": 50, "cy": 50}, "zoom_pct": 10, "rate_pct_s": 3.3, "drift_px": [0, 0]}
        self.d = ts.make_film(self.root, plan=plan)
        (self.d / "ae" / "shots.jsx").write_text("CU.shot1 = function () { CU.text('a'); };\nCU.shot3 = function () {};\n")
        (self.d / "blender").mkdir()
        (self.d / "blender" / "S2.py").write_text("k.cam()\n")
        whatif(self.d)
        from PIL import Image
        self.png = self.root / "frame.png"
        Image.new("RGB", (480, 270), (90, 120, 160)).save(self.png)
        self.ae_calls, self.bl_calls = [], []

    def fake_ae(self, d, shots):
        self.assertEqual(os.environ.get("STUDIO_AE_CAMSTILL"), "1")
        self.ae_calls.append(list(shots))
        mp4 = self.root / "m.mp4"
        if not mp4.is_file():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=480x270:r=30:d=5",
                            "-pix_fmt", "yuv420p", str(mp4)], check=True)
        return {"master": str(mp4), "marks": [[0, 3, "", "S1"], [3, 5, "", "S3"]]}

    def fake_blender(self, d, doc, shots, frames):
        self.assertEqual(doc["shot_plan"]["S2"]["move"], "static")
        self.assertEqual(frames["S2"], 37)                  # 90 frames × 0.4 + 1
        self.bl_calls.append(list(shots))
        return {"gpu": "OPTIX", "shots": {s: str(self.png) for s in shots}}

    def build(self, shots=None):
        return board.build(self.d, shots, say=lambda x: None, ae_build=self.fake_ae, blender_build=self.fake_blender)

    def check_all(self, sid, fail=None):
        for k in ALL:
            if k in (board.load(self.d)["shots"][sid]["items"]) and board.load(self.d)["shots"][sid]["items"][k]["by"] == "machine":
                continue
            board.record(self.d, sid, k, k != fail, "wrong" if k == fail else "")


class Point(Film):
    def test_new_film_has_board_on_old_film_off(self):
        self.assertIn("board", points.load(self.d)["on"])
        whatif(self.d, False)
        self.assertNotIn("board", points.load(self.d)["on"])
        self.assertEqual(points.gate(self.d, "board"), [])          # old film: voice not stopped (FR-017)
        self.assertEqual(steps.board_state(self.d)[0], "skipped")

    def test_order_and_gate(self):
        self.assertLess(points.POINTS.index("camera"), points.POINTS.index("board"))
        self.assertLess(points.POINTS.index("board"), points.POINTS.index("voice"))
        self.assertLess(steps.STEPS.index("Board"), steps.STEPS.index("Voice"))
        why = points.gate(self.d, "board")
        self.assertTrue(why and "board build" in why[0])

    def test_page_film_skips(self):
        d = ts.make_film(self.root, name="pg", page=True)
        self.assertEqual(points.skip_reason(d, "board"), "not an After Effects or Remotion film")


class Build(Film):
    def test_build_every_shot_then_only_changed(self):
        r = self.build()
        self.assertEqual(sorted(r["built"]), ["S1", "S2", "S3"])
        for s in ("S1", "S2", "S3"):
            p = self.d / "board" / f"{s}.jpg"
            self.assertTrue(p.is_file())
            from PIL import Image
            self.assertEqual(Image.open(p).size, board.SIZE)
        self.assertEqual(self.build()["built"], [])                 # nothing changed
        txt = (self.d / "blender" / "S2.py").read_text() + "# moved a chair\n"
        (self.d / "blender" / "S2.py").write_text(txt)
        self.ae_calls.clear()
        r = self.build()
        self.assertEqual(r["built"], ["S2"])                        # SC-004: only the changed shot
        self.assertEqual(self.ae_calls, [])

    def test_window_follows_camera(self):
        box = board.window({"start": {"scale": 2.0, "cx": 50, "cy": 50}}, 0.4, 480, 270)
        self.assertEqual(tuple(round(x) for x in box), (120, 68, 360, 202))
        box = board.window({"start": {"scale": 1.0, "cx": 50, "cy": 50}, "zoom_pct": 100}, 0.5, 480, 270)
        self.assertAlmostEqual(box[2] - box[0], 320, places=3)      # scale 1.5 at half way

    def test_no_blender_marks_missing_plate(self):
        class Missing(Exception):
            message = "Blender is not set up"

            def exit_code(self):
                return 3

        def no_blender(d, doc, shots, frames):
            raise Missing()
        r = board.build(self.d, say=lambda x: None, ae_build=self.fake_ae, blender_build=no_blender)
        self.assertIn("S2", r["missing"])
        self.assertIn("missing plate", r["missing"]["S2"])
        self.assertFalse((self.d / "board" / "S2.jpg").exists())    # never a stand-in picture
        self.assertEqual(board.summary(self.d)["shots"]["S2"]["state"], "missing")

    def test_ae_not_ready_is_3(self):
        class Missing(Exception):
            message = "After Effects is not ready"

            def exit_code(self):
                return 3

        def no_ae(d, shots):
            raise Missing()
        with self.assertRaises(board.BoardError) as e:
            board.build(self.d, ["S1"], say=lambda x: None, ae_build=no_ae)
        self.assertEqual(e.exception.exit_code(), 3)

    def test_software_render_stops(self):
        with self.assertRaises(board.BoardError) as e:
            board.build(self.d, ["S2"], say=lambda x: None, blender_build=lambda d, doc, s, f: {"gpu": "CPU", "shots": {}})
        self.assertEqual(e.exception.exit_code(), 3)


class Check(Film):
    def setUp(self):
        super().setUp()
        self.build()

    def test_states_send_and_history(self):
        self.assertEqual(board.summary(self.d)["state"], "unchecked")
        self.check_all("S1", fail="perspective")
        self.assertEqual(board.summary(self.d)["shots"]["S1"]["state"], "failing")
        with self.assertRaises(board.BoardError):
            board.send(self.d)                                      # FR-004: blocking item fails
        board.record(self.d, "S1", "perspective", True)
        self.check_all("S2")
        self.check_all("S3", fail="depth")                          # a reminder does not block
        s = board.summary(self.d)
        self.assertEqual(s["shots"]["S3"]["state"], "clean")
        self.assertEqual(s["shots"]["S3"]["remind"], 1)
        self.assertEqual(s["state"], "clean")
        b = board.send(self.d)
        self.assertEqual(b["round"], 1)
        self.assertEqual(board.summary(self.d)["state"], "sent")
        hist = (self.d / "board" / "history.jsonl").read_text().splitlines()
        self.assertGreater(len(hist), 20)
        self.assertEqual(points.checks_pass(self.d, "board"), [])
        code, why = points.approve(self.d, "board", source="ui", by="owner")
        self.assertEqual((code, why), (0, []))
        self.assertEqual(points.gate(self.d, "board"), [])          # voice may run now
        fp = board.fingerprint(self.d)
        (self.d / "ae" / "shots.jsx").write_text((self.d / "ae" / "shots.jsx").read_text() + "\n// change\n")
        self.assertNotEqual(board.fingerprint(self.d), fp)
        self.assertEqual(points.state(self.d, "board"), "stale")    # the shot changed: review again
        self.assertTrue(points.gate(self.d, "board"))

    def test_fail_needs_words_and_unknown_item(self):
        with self.assertRaises(board.BoardError):
            board.record(self.d, "S1", "perspective", False, "")
        with self.assertRaises(boardcheck.BoardCheckError):
            board.record(self.d, "S1", "nonsense", True)

    def test_machine_items(self):
        items = board.load(self.d)["shots"]["S1"]["items"]
        self.assertTrue(items["same_size_angle"]["ok"])             # med next to wide
        self.assertTrue(items["little_text"]["ok"])                 # one text layer
        self.assertEqual(items["little_text"]["by"], "machine")

    def test_notes_open_block_send(self):
        for s in ("S1", "S2", "S3"):
            self.check_all(s)
        n = board.note_add(self.d, "S2", "the chair floats", 40, 60, b=board.notes_base(self.d))
        self.assertIn("open Board note", " ".join(board.problems(self.d)))
        self.assertIn("1 Board note on: S2", board.notes_summary(self.d))
        board.note_reply(self.d, n["id"], "added the contact shadow", done=True, b=board.notes_base(self.d))
        self.assertEqual(board.problems(self.d), [])
        with self.assertRaises(board.BoardError) as e:
            board.note_add(self.d, "S2", "x", 1, 1, b="0000")
        self.assertEqual(e.exception.exit_code(), 4)

    def test_note_pictures(self):
        """specs/075: a picture pasted into a Board note is stored under a server name and kept on the note."""
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        name = board.save_image(self.d, png)
        self.assertRegex(name, r"^img-[0-9a-f]{12}\.png$")
        self.assertTrue((self.d / board.IMG_DIR / name).is_file())
        n = board.note_add(self.d, "S1", "", 10, 10, images=[name])
        self.assertEqual(n["images"], [name])
        self.assertEqual(n["text"], "(see the picture)")
        for bad in (["img-000000000000.png"], ["../notes.json"], [name, name]):
            with self.assertRaises(board.BoardError):
                board.note_add(self.d, "S1", "x", 1, 1, images=bad)
        with self.assertRaises(board.BoardError):
            board.save_image(self.d, b"not a picture")
        plain = board.note_add(self.d, "S1", "no picture", 1, 1)
        self.assertNotIn("images", plain)


class Rules(unittest.TestCase):
    def test_levels(self):
        self.assertEqual(set(boardcheck.BLOCK), {"perspective", "float_or_shadow", "hands_face_hero", "continuity",
                                                 "same_size_angle", "our_character"})
        self.assertEqual(len(boardcheck.ITEMS), 11)

    def test_same_size_angle(self):
        doc = {"shots": ["S1", "S2"], "shot_plan": {"S1": {"size": "med"}, "S2": {"size": "med"}}}
        ok, note = boardcheck.same_size_angle(doc, "S2")
        self.assertFalse(ok)
        self.assertIn("S1", note)
        doc["shot_plan"]["S2"]["cam_height"] = "high"
        self.assertTrue(boardcheck.same_size_angle(doc, "S2")[0])

    def test_traps_from_book(self):
        import tempfile
        p = Path(tempfile.mkdtemp()) / "TRAPS.md"
        p.write_text("# Traps\n\n## floating-cup: Cup floats\nNhận ra: x\nTránh: y\nMục: float_or_shadow\nNhóm: hình\n\n"
                     "## late-hit: Late hit\nNhận ra: x\nTránh: y\nMục: sound\nNhóm: âm thanh\n")
        t = boardcheck.traps(p)
        self.assertEqual(list(t), ["trap:floating-cup"])
        self.assertEqual(t["trap:floating-cup"][0], "remind")

    def test_world_rules(self):
        import tempfile
        d = Path(tempfile.mkdtemp())
        (d / "blender" / "check").mkdir(parents=True)
        (d / "blender" / "check" / "S2.json").write_text(json.dumps(
            {"objects": 12, "wide": True, "unshadowed": ["chair"], "lights": [{"name": "Key", "visible_source": False}],
             "foreground_blur": True}))
        doc = {"shots": ["S1", "S2"], "shot_plan": {"S2": {"size": "wide"}}}
        m = boardcheck.machine(d, doc, "S2", "blender")
        self.assertFalse(m["float_or_shadow"]["ok"])
        self.assertEqual(m["float_or_shadow"]["level"], "block")      # missing contact shadow blocks
        self.assertEqual(m["light_source"]["level"], "remind")
        self.assertFalse(m["enough_objects"]["ok"])
        share, n = boardcheck.fg_blur_share(d, doc)
        self.assertEqual((share, n), (1.0, 1))

    def test_real_book_has_ten_traps(self):
        text = (REPO / "tools" / "ae" / "TRAPS.md").read_text(encoding="utf-8")
        import re
        rows = re.findall(r"^## [a-z0-9-]+: ", text, re.M)
        self.assertGreaterEqual(len(rows), 10)
        for key in ("Nhận ra:", "Tránh:", "Mục:", "Nhóm:"):
            self.assertGreaterEqual(text.count(key), 10)


class Cli(Film):
    def test_check_list_and_record(self):
        self.build()
        r = self.cli("board", "check", "f1", "S1", "--item", "perspective", "--fail", "walls lean", "--at", "20,30")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.cli("board", "status", "f1")
        self.assertIn("perspective", r.stdout)
        r = self.cli("board", "send", "f1")
        self.assertEqual(r.returncode, 2)
        r = self.cli("board", "check", "f1", "S1", "--item", "perspective")
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
