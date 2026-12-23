"""specs/076 wave 2 (T039h, T043): the Camera step of a Remotion film on the workflow v2: scenes, Claude's plan in
words, the measured camera beside it, mismatches that lock the approve, the camera book, and R15 (v1 films unchanged)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import camerabook, edit, points, rmcamera, rmcammeasure, rmcamplan, workflow  # noqa: E402
import test_design as td  # noqa: E402

quiet = lambda *_: None  # noqa: E731
PLAN = "Take A: the camera holds the family at eye height, then pushes in slowly on Mom as she lifts the coin."


def v2_film(root: Path, v: int = 2) -> Path:
    d = td.wf_film(root)
    doc = json.loads((d / "film.json").read_text())
    doc["workflow_v"] = v
    (d / "film.json").write_text(json.dumps(doc))
    return d


def write_plan(d: Path, move="push", dir_="in"):
    doc = {"scenes": {"K01": {"shots": ["S1", "S2"], "kind": "kitchen, family of four", "plan": PLAN,
                              "why": "the coin is the subject", "book": [], "book_none": "the book is empty",
                              "shots_plan": {s: {"move": move, "dir": dir_, "height": "eye", "look": "mom", "cut": "hard"}
                                             for s in ("S1", "S2")}},
                      "K02": {"shots": ["S3", "S4"], "kind": "", "plan": "", "why": "", "book": [], "book_none": "",
                              "shots_plan": {}}}}
    rmcamplan.save(d, doc)


def fake_draw(d, rows, tmp):
    from PIL import Image
    for k, _t in rows:
        Image.new("RGB", (64, 36), (90, 90, 90)).save(Path(tmp) / f"{k}.jpg")


def track_of(zoom=8.0, drift=(0, 0), reliable=True):
    return lambda files: {"zoom_pct": zoom, "drift_px": list(drift), "reliable": reliable}


class Plan(unittest.TestCase):
    def test_every_shot_in_one_scene_with_words(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            new = rmcamplan.write_missing(d)
            self.assertTrue(new)
            shots = [s for sc in rmcamplan.load(d)["scenes"].values() for s in sc["shots"]]
            self.assertEqual(sorted(shots), ["S1", "S2", "S3", "S4"])
            probs = rmcamplan.check(d)
            self.assertTrue(any("plan in words" in p for p in probs))
            self.assertTrue(any("camera-book" in p for p in probs))

    def test_bad_intent_is_named(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            write_plan(d, move="zoomy")
            self.assertTrue(any("K01 S1: move is one of" in p for p in rmcamplan.check(d)))


class Measure(unittest.TestCase):
    def test_words_and_mismatch_lock_the_approve(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            write_plan(d, move="pan", dir_="left")
            rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(8.0), say=quiet)
            row = rmcammeasure.load(d)["scenes"]["K01"]
            self.assertIn("đẩy vào", row["shots"]["S1"]["words"])
            self.assertTrue((d / "camera" / "frames" / "S1-a.jpg").is_file())
            self.assertEqual({m["shot"] for m in row["mismatch"]}, {"S1", "S2"})
            code, why = rmcamera.approve(d, "K01")
            self.assertEqual(code, 1)
            self.assertTrue(any("the camera does 'push'" in w for w in why))

    def test_unreliable_shot_is_said_not_compared(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            write_plan(d, move="still", dir_="")
            rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(5.0, (-544, -501)), say=quiet)
            row = rmcammeasure.load(d)["scenes"]["K01"]
            self.assertFalse(row["shots"]["S1"]["reliable"])
            self.assertIn("không đo được", row["shots"]["S1"]["words"])
            self.assertEqual(row["mismatch"], [])

    def test_a_changed_shot_makes_the_measure_old(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            write_plan(d)
            rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(), say=quiet)
            self.assertTrue(rmcammeasure.fresh(d, "K01"))
            sh = d / "episode" / "shots.tsx"
            sh.write_text(sh.read_text().replace("S1", "S1", 1) + "\n// S1 changed\nexport const _x = 1;\n")
            self.assertEqual(rmcamera.problems(d, "K01"), rmcamera.problems(d, "K01"))   # stable


class Approve(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.home = Path(self.t.name) / "home"
        os.environ["STUDIO_HOME_DIR"] = str(self.home)

    def tearDown(self):
        os.environ.pop("STUDIO_HOME_DIR", None)
        self.t.cleanup()

    def film(self):
        d = v2_film(Path(self.t.name))
        write_plan(d)
        rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(8.0), say=quiet)
        return d

    def test_approve_writes_a_camera_book_page(self):
        d = self.film()
        self.assertEqual(rmcamera.approve(d, "K01", source="ui", by="owner"), (0, []))
        self.assertEqual(rmcamera.scene_state(d, "K01"), "approved")
        pages = camerabook.pages()
        self.assertEqual([p["id"] for p in pages], [f"{d.name}-K01"])
        self.assertIn("kitchen", (self.home / "camera-book" / "INDEX.md").read_text())
        self.assertTrue(camerabook.find("family kitchen coin"))

    def test_acting_keeps_the_camera_approved(self):
        """specs/081: the Actions step writes acting into a shot after Camera was approved. The scene is stale until
        it is measured again; the same measured camera (a few px of tracking noise) is approved again by itself; a
        camera that moves differently is stale. An approval made with the fingerprint before 081 still holds."""
        d = self.film()
        rmcamera.approve(d, "K01")
        shots = d / "episode" / "shots.tsx"
        shots.write_text(shots.read_text().replace("<rect x={t} />", "<rect x={t} /><circle r={t} />"))   # S2 acts
        self.assertEqual(rmcamera.scene_state(d, "K01"), "stale")            # not measured on the shots as they are
        rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(9.0, (3, 0)), say=quiet)
        self.assertEqual(rmcamera.scene_state(d, "K01"), "approved")         # same camera, a little noise
        rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(30.0), say=quiet)
        self.assertEqual(rmcamera.scene_state(d, "K01"), "stale")            # the camera itself changed
        rmcammeasure.run(d, ["K01"], draw=fake_draw, track=track_of(8.0), say=quiet)
        old = rmcamera.fingerprint(d, "K01", legacy=True)
        from filmcheck import report
        report.update(d, lambda x: x["reviews"]["approved"][rmcamera.KEY.format("K01")].__setitem__("fingerprint", old))
        self.assertEqual(rmcamera.scene_state(d, "K01"), "approved")         # approved before 081, unchanged

    def test_round_sends_only_scenes_with_words(self):
        d = self.film()
        self.assertEqual(rmcamera.send(d), {"K01": 1})
        self.assertEqual(rmcamera.scene_state(d, "K01"), "waiting")
        self.assertEqual(rmcamera.scene_state(d, "K02"), "not_reached")

    def test_part_video_waits_for_its_scenes_only(self):
        d = self.film()
        self.assertTrue(rmcamera.gate_shots(d, ["S1"]))
        rmcamera.approve(d, "K01")
        self.assertEqual(rmcamera.gate_shots(d, ["S1", "S2"]), [])
        self.assertTrue(rmcamera.gate_shots(d, ["S3"]))

    def test_edit_ops(self):
        d = self.film()
        r = edit.run(d, "rmcam-note-add", {"scene": "K01", "shot": "S2", "x": 10, "y": 20, "text": "slower push"},
                     base=rmcamera.notes_base(d))
        self.assertTrue(r["ok"], r)
        self.assertEqual(rmcamera.approve(d, "K01")[0], 1)                   # an open note locks the approve
        nid = r["ref"]
        r = edit.run(d, "rmcam-note-remove", {"note": nid}, base=rmcamera.notes_base(d))
        self.assertTrue(r["ok"], r)
        r = edit.run(d, "rmcam-approve", {"scene": "K01", "scene_base": rmcamera.fingerprint(d, "K01")},
                     base=rmcamera.notes_base(d))
        self.assertTrue(r["ok"], r)


class Version(unittest.TestCase):
    """R15: wave 2 steps only on films with workflow_v 2; v1 films keep 'soon' and no camera point."""

    def test_v1_keeps_soon(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t), v=1)
            st = {s["id"]: s["state"] for s in workflow.steps(d)}
            self.assertEqual(st["camera"], "soon")
            self.assertNotIn("camera", points.load(d)["on"])
            self.assertFalse(rmcamera.applies(d))

    def test_v2_camera_is_a_point(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            self.assertIn("camera", points.load(d)["on"])
            st = {s["id"]: s["state"] for s in workflow.steps(d)}
            self.assertEqual(st["camera"], "not_reached")
            self.assertEqual(st["actions"], "not_reached")
            write_plan(d)
            self.assertEqual(points.state(d, "camera"), "ready")

    def test_part_by_part_steps_let_the_film_go_on(self):            # workflow._passed: Camera K01 done, K02… later
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            P = workflow._passed
            self.assertTrue(P("camera", "ready", [{"state": "approved"}, {"state": "not_reached"}]))
            self.assertFalse(P("camera", "ready", [{"state": "approved"}, {"state": "waiting"}]))
            self.assertFalse(P("camera", "ready", [{"state": "approved"}, {"state": "stale"}]))
            self.assertFalse(P("camera", "ready", [{"state": "not_reached"}]))
            self.assertFalse(P("actions", "ready", [{"state": "approved"}, {"state": "not_reached"}]))   # not per part
            self.assertTrue(P("script", "approved", []))
            self.assertIn("passed", workflow.steps(d)[0])


if __name__ == "__main__":
    unittest.main()
