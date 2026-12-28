"""specs/085 T014: tools/blender/views.py (remotion plates) with the fake Blender: which views are drawn, how long a
moving one is, what plates.ts and index.json hold, what stops."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "remotion")]

import film as F  # noqa: E402
import plates  # noqa: E402
from blender import config, views  # noqa: E402
from blender.config import BlenderError  # noqa: E402

STREET = '''"""A street."""
W = 4


def views(v):
    v.view("wide", loc=(-5.4, -3.1, 1.25), look=(2.0, 1.6, 1.9), lens=27, over=1.0,
           move=dict(loc=(-3.6, -2.0, 1.4), ease="inout"), focus=6.5, shots=["S1"])
    v.view("door", loc=(0.2, -4.0, 1.5), look=(0, 2, 1.4), lens=40)


def build(k, variant=None):
    k.box((0, 0, 0), (W, 1, 1), k.mat("#ff0000"))
'''
ENV = ("STUDIO_BLENDER_FAKE", "STUDIO_BLENDER_WORK", "STUDIO_BLENDER_CONFIG", "FAKE_BLENDER_MODE", "FAKE_BLENDER_STOP", "STUDIO_JOB")


@unittest.skipUnless(shutil.which("node") and shutil.which("ffmpeg"), "node or ffmpeg is missing")
class Plates(unittest.TestCase):
    def setUp(self):
        self.old = {k: os.environ.pop(k, None) for k in ENV}
        self.tmp = Path(tempfile.mkdtemp(prefix="views-"))
        os.environ.update(STUDIO_BLENDER_FAKE="1", STUDIO_BLENDER_WORK=str(self.tmp / "work"), STUDIO_BLENDER_CONFIG=str(self.tmp / "b.json"))
        self.d = self.tmp / "films" / "demo"
        shutil.copytree(ROOT / "tools" / "remotion" / "template" / "episode", self.d / "episode")
        (self.d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": "demo", "fps": 30}))
        idx = self.d / "episode" / "index.tsx"
        idx.write_text(idx.read_text().replace("bg:", "width: 320, height: 180, bg:", 1))
        self.time([("S1", 0, 8, 0, 8), ("S2", 8, 12, 0, 4)])
        self.script("street", STREET)
        self.says = []

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        shutil.rmtree(self.tmp, ignore_errors=True)

    def time(self, segs):
        (self.d / "episode" / "timeline.json").write_text(json.dumps({"slug": "demo", "title": "T", "fps": 30, "total": segs[-1][2], "fx": [],
            "audio": {}, "segments": [dict(zip(("shot", "a", "b", "t0", "t1"), s)) for s in segs],
            "shots": [{"id": i, "size": "wide", "key": 0, "len": 4, "first": 0} for i in dict.fromkeys(s[0] for s in segs)]}))

    def script(self, name, text):
        p = self.d / "blender" / "sets" / f"{name}.py"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def doc(self):
        return F.load(self.d)

    def make(self, *names, **k):
        self.says.clear()
        return views.make(self.doc(), names, say=self.says.append, **k)

    def stops(self, word, code=None, *names):
        with self.assertRaises((F.RmError, BlenderError)) as e:
            self.make(*names)
        self.assertIn(word, e.exception.message)
        if code:
            self.assertEqual(e.exception.code, code)

    # ---- what is written
    def test_pictures_and_plates_ts(self):
        self.assertEqual(self.make(), ["street/wide", "street/door"])
        got = plates.read(self.doc())
        w, d = got["street_wide"], got["street_door"]
        self.assertEqual((len(w["src"]), w["from"], w["w"], w["h"], w["over"]), (8, 0, 320, 180, 1.0))
        self.assertEqual((d["w"], d["h"], d["over"], d["cams"][0]["F"]), (368, 207, 1.15, round(40 / 36 * 320, 6)))
        self.assertEqual(d["src"], [f"demo/plates/street/door-{d['sha'][:8]}.jpg"])
        self.assertEqual(w["src"][3], f"demo/plates/street/wide-{w['sha'][:8]}/0003.jpg")
        for v in got.values():
            self.assertIsNone(plates.bad_view(self.doc(), v))
        self.assertEqual(list((self.tmp / "work").rglob("*.png")), [])             # the big PNGs do not stay
        self.assertEqual([p for p in self.d.rglob("*.tmp")], [])

    def test_only_what_changed(self):
        self.make()
        self.assertEqual(self.make(), [])
        self.script("street", STREET.replace("lens=40", "lens=41"))
        self.assertEqual(self.make(), ["street/door"])
        self.script("street", STREET.replace("W = 4", "W = 5"))
        self.assertEqual(self.make(), ["street/wide", "street/door"])
        self.assertEqual(self.make("street/door", force=True), ["street/door"])
        self.assertEqual(self.make("street/door"), [])

    def test_a_lost_or_edited_picture_is_made_again(self):
        self.make()
        p = plates.file_of(self.doc(), plates.read(self.doc())["street_wide"]["src"][2])
        good = p.read_bytes()
        p.unlink()
        self.assertEqual(self.make(), ["street/wide"])
        self.assertEqual(p.read_bytes(), good)                                    # the same bytes under the same name
        p.write_bytes(good + b"x")
        self.assertEqual(self.make(), ["street/wide"])

    def test_one_previous_version_stays(self):
        names = []
        for lens in (40, 41, 42):
            self.script("street", STREET.replace("lens=40", f"lens={lens}"))
            self.make()
            names.append(Path(plates.read(self.doc())["street_door"]["src"][0]).name)
        have = {p.name for p in (self.d / "public" / "plates" / "street").iterdir()}
        self.assertEqual(have & set(names), set(names[1:]))
        own = self.d / "public" / "plates" / "street" / "my-note.txt"
        own.write_text("mine")
        self.make(force=True)
        self.assertTrue(own.is_file())

    def test_view_taken_out(self):
        self.make()
        self.script("street", STREET.replace('    v.view("door", loc=(0.2, -4.0, 1.5), look=(0, 2, 1.4), lens=40)\n', ""))
        self.assertEqual(self.make("street/wide"), [])
        self.assertIn("street_door", plates.read(self.doc()))                     # a named run touches only what it names
        self.assertEqual(self.make(), [])
        self.assertEqual(list(plates.read(self.doc())), ["street_wide"])

    def test_alpha_is_png(self):
        self.script("street", STREET.replace("lens=40", "lens=40, alpha=True"))
        self.make("street/door")
        self.assertTrue(plates.read(self.doc())["street_door"]["src"][0].endswith(".png"))

    # ---- the clock
    def test_length_follows_the_clock(self):
        for segs, want in (([("S1", 0, 8, 0, 8)], (0, 7)), ([("S1", 0, 30, 10, 40)], (10, 39)), ([("S1", 0, 46, 45, -1)], (0, 45)),
                           ([("S1", 0, 10, 0, 5)], (0, 5))):
            self.time(segs)
            self.assertEqual(views.clock(self.doc(), "S1"), want, segs)

    def test_longer_shot_makes_the_view_old(self):
        self.make()
        self.time([("S1", 0, 10, -1, 9), ("S2", 10, 14, 0, 4)])
        out = dict(views.status(self.doc(), say=self.says.append))
        self.assertEqual(out, {"street/wide": "old, 2 pictures short of its shots", "street/door": "ok"})
        self.assertEqual(self.make(), ["street/wide"])
        self.assertEqual(plates.read(self.doc())["street_wide"]["from"], -1)

    # ---- variants, names
    def test_variants(self):
        self.script("room", 'VARIANTS = ("boy", "lead")\n\n\ndef views(v):\n    v.view("bed", loc=(0, -2, 1), look=(0, 1, 1), lens=30)\n\n\n'
                            'def build(k, variant=None):\n    pass\n')
        self.assertEqual(self.make("room"), ["room.boy/bed", "room.lead/bed"])
        self.assertEqual(sorted(plates.read(self.doc())), ["room_boy_bed", "room_lead_bed"])
        self.assertEqual(self.make("room.lead", force=True), ["room.lead/bed"])

    def test_two_ids_one_name(self):
        one = 'def views(v):\n    v.view("{}", loc=(0, -2, 1), look=(0, 1, 1), lens=30)\n\n\ndef build(k, variant=None):\n    pass\n'
        self.script("a", one.format("b_c"))
        self.script("a_b", one.format("c"))
        self.stops("a_b_c", "bad")

    def test_bad_input(self):
        self.stops("no set or view 'nope'", "bad", "nope")
        for old, new, word in (("lens=40", "lens=0", "lens"), ('shots=["S1"]', "shots=[]", "shots"), ('shots=["S1"]', 'shots=["S9"]', "S9"),
                               ("loc=(0.2, -4.0, 1.5)", "loc=(0.2, 1)", "three numbers"), ('"door"', '"wide"', "twice"), ("W = 4", "import os", "import"),
                               ("def build", "def bild", "build"), ('ease="inout"', 'ease="wild"', "ease"), ("W = 4", "W = (", "line")):
            with self.subTest(new=new):
                self.script("street", STREET.replace(old, new, 1))
                self.stops(word)
        self.script("street", STREET)
        with mock.patch.object(F, "uses_cam", lambda d: True):
            self.stops("withCam", "bad")
        self.assertFalse((self.d / "episode" / "plates.ts").exists())

    def test_warns_of_camera_numbers_outside_views(self):
        self.script("street", STREET.replace("lens=40", "lens=10 * W"))
        self.make()
        self.assertIn("views() reads W", " ".join(self.says))

    # ---- Blender
    def test_errors_keep_the_old_plates(self):
        self.make()
        before = (self.d / "episode" / "plates.ts").read_text()
        self.script("street", STREET.replace("W = 4", "W = 5"))
        for mode, code, rc in (("gpu_software", "gpu_software", 3), ("err", "script", 1)):
            with mock.patch.dict(os.environ, {"FAKE_BLENDER_MODE": mode}), self.assertRaises(BlenderError) as e:
                self.make()
            self.assertEqual((e.exception.code, e.exception.exit_code()), (code, rc))
        with mock.patch.object(config, "settings", lambda: {"kind": "windows", "argv": [], "exe": "", "work": "x"}):
            self.stops("not found", "no_blender")
        self.assertEqual((self.d / "episode" / "plates.ts").read_text(), before)

    def test_a_cut_off_run_goes_on(self):
        with mock.patch.dict(os.environ, {"FAKE_BLENDER_STOP": "3"}):
            self.stops("run again")
        self.assertEqual(len(list((self.tmp / "work").rglob("*.png"))), 3)
        self.make()
        self.assertEqual(len(plates.read(self.doc())["street_wide"]["src"]), 8)

    def test_a_job_asks_the_app_and_not_twice(self):
        with mock.patch.dict(os.environ, {"STUDIO_JOB": "j-1"}):          # specs/087: drawn by the core (tests/online/test_draw_api.py)
            self.stops("no line to it", "not_here")
            self.assertEqual(len(views.status(self.doc(), say=self.says.append)), 2)
        lock = self.tmp / "work" / "demo" / "plates" / "lock"
        lock.parent.mkdir(parents=True)
        lock.write_text(str(os.getppid()))
        self.stops("another remotion plates")

    def test_vertical_film(self):
        idx = self.d / "episode" / "index.tsx"
        idx.write_text(idx.read_text().replace("width: 320, height: 180", "width: 180, height: 320"))
        self.make("street/door")
        v = plates.read(self.doc())["street_door"]
        self.assertEqual((v["w"], v["h"], v["cams"][0]["F"]), (207, 368, round(40 / 36 * 320, 6)))


if __name__ == "__main__":
    unittest.main()
