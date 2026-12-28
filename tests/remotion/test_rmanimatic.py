"""specs/076 wave 2 (T038): the Animatic of a Remotion film on the workflow v2: one key frame per shot held for the
shot's exact length, voice + temp music, notes at a second mapped to the shot playing then, the animatic review point."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import edit, points, rmanimatic, workflow  # noqa: E402
from test_rmcamera import v2_film  # noqa: E402

quiet = lambda *_: None  # noqa: E731


def drawer(calls):
    from PIL import Image

    def draw(d, rows, out):
        calls.append([k for k, _t in rows])
        for k, _t in rows:
            Image.new("RGB", (192, 108), (60, 120, 200)).save(Path(out) / f"{k}.jpg")
    return draw


def seconds(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


class Build(unittest.TestCase):
    def test_whole_film_length_and_only_changed_stills(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            calls = []
            r = rmanimatic.build(d, draw=drawer(calls), say=quiet)
            self.assertEqual(r["shots"], 4)
            self.assertAlmostEqual(seconds(d / rmanimatic.VIDEO), 8.0, delta=0.1)     # 240 frames at 30 fps
            self.assertTrue(rmanimatic.fresh(d))
            rmanimatic.build(d, draw=drawer(calls), say=quiet)
            self.assertEqual(calls, [["S1", "S2", "S3", "S4"]])                         # nothing drawn again
            self.assertEqual(rmanimatic.problems(d), [])

    def test_silence_after_the_last_word_may_be_cut(self):                    # specs/088
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            rmanimatic.build(d, draw=drawer([]), say=quiet)
            film = 8.0                                                             # 240 frames at 30 fps
            with mock.patch.object(rmanimatic, "voice_seconds", return_value=film + 0.1), \
                    mock.patch.object(rmanimatic, "fresh", return_value=True):
                for end, ok in ((film - 1.4, True), (film + 0.09, False)):
                    (d / "episode" / "words.json").write_text(json.dumps([{"w": "cửa", "s": 1.0, "e": end}]))
                    self.assertEqual(not any("shorter than the voice" in w for w in rmanimatic.problems(d)), ok, end)
                (d / "episode" / "words.json").unlink()
                self.assertTrue(any("shorter than the voice" in w for w in rmanimatic.problems(d)))

    def test_a_changed_timeline_makes_it_old(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            rmanimatic.build(d, draw=drawer([]), say=quiet)
            p = d / "episode" / "timeline.json"
            tl = json.loads(p.read_text())
            tl["segments"][0]["b"], tl["segments"][1]["a"] = 50, 50
            p.write_text(json.dumps(tl))
            self.assertFalse(rmanimatic.fresh(d))
            self.assertTrue(any("build it again" in w for w in rmanimatic.problems(d)))


class Notes(unittest.TestCase):
    def test_note_at_a_second_goes_to_the_shot_playing(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            rmanimatic.build(d, draw=drawer([]), say=quiet)
            self.assertEqual(rmanimatic.shot_at(d, 4.2), "S3")                          # S3 = frames 120–180
            r = edit.run(d, "rmanim-note-add", {"t": 4.2, "text": "hold longer"}, base=rmanimatic.notes_base(d))
            self.assertTrue(r["ok"], r)
            n = [x for _k, x in rmanimatic.NOTES.all_notes(rmanimatic.NOTES.load(d))][0]
            self.assertEqual(n["shot"], "S3")
            self.assertTrue(any("open Animatic note" in w for w in rmanimatic.problems(d)))
            self.assertEqual(edit.run(d, "rmanim-note-add", {"t": 99, "text": "x"}, base=rmanimatic.notes_base(d))["code"], 2)
            r = edit.run(d, "rmanim-note-remove", {"note": n["id"]}, base=rmanimatic.notes_base(d))
            self.assertTrue(r["ok"], r)


class Point(unittest.TestCase):
    def test_v2_animatic_is_a_point_approved_on_its_fingerprint(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t))
            self.assertIn("animatic", points.load(d)["on"])
            self.assertIsNone(points.skip_reason(d, "animatic"))
            self.assertEqual(points.state(d, "animatic"), "not_reached")
            rmanimatic.build(d, draw=drawer([]), say=quiet)
            self.assertEqual(points.state(d, "animatic"), "ready")
            code, why = points.approve(d, "animatic", None, "chat", "owner")
            self.assertEqual((code, why), (0, []))
            self.assertEqual({s["id"]: s["state"] for s in workflow.steps(d)}["animatic"], "approved")
            # a shot's drawing changes later (Camera, Actions): the pacing stays approved, the video is drawn again
            sh = d / "episode" / "shots.tsx"
            sh.write_text(sh.read_text().replace("<rect x={t} />", "<rect x={t * 2} />"))
            self.assertFalse(rmanimatic.fresh(d))
            self.assertEqual(points.state(d, "animatic"), "approved")
            # specs/081: the Sound step writes the real music over the temp bed: the pacing stays approved
            (d / "public").mkdir(exist_ok=True)
            (d / "public" / "music.wav").write_bytes(b"RIFF-real-music")
            self.assertEqual(points.state(d, "animatic"), "approved")
            # the pacing changes: asked again
            p = d / "episode" / "timeline.json"
            tl = json.loads(p.read_text())
            tl["segments"][0]["b"], tl["segments"][1]["a"] = 50, 50
            p.write_text(json.dumps(tl))
            self.assertEqual(points.state(d, "animatic"), "stale")

    def test_v1_film_keeps_soon(self):
        with tempfile.TemporaryDirectory() as t:
            d = v2_film(Path(t), v=1)
            self.assertEqual({s["id"]: s["state"] for s in workflow.steps(d)}["animatic"], "soon")
            self.assertFalse(rmanimatic.applies(d))


if __name__ == "__main__":
    unittest.main()
