"""specs/085: Blender backgrounds of a Remotion film: the check before drawing on both paths, the pictures of each clip,
the split past the cap, what goes stale. Fake studio-ff and SVG frames; the real kit file at the end needs node."""
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

import platefake as PF
import test_ffpath
from rmfake import RM, ROOT, F, engine, frame_md5
from test_ffpath import ffpath, fixer

import plates


class PlatesTest(unittest.TestCase):
    setUpBase, tearDownBase = test_ffpath.FFPathTest.setUp, test_ffpath.FFPathTest.tearDown
    run_jobs = staticmethod(test_ffpath.FFPathTest.run_jobs)
    set_renderer, doc, calls, say = (test_ffpath.FFPathTest.set_renderer, test_ffpath.FFPathTest.doc,
                                     test_ffpath.FFPathTest.calls, test_ffpath.FFPathTest.say)

    def setUp(self):
        self.setUpBase()
        self.set_renderer("fframes")
        self.views = PF.film(self.d)
        self.hrefs = self.tmp / "hrefs-fake.json"
        PF.hrefs(self.d, self.views, self.hrefs)
        os.environ["FF_FAKE_HREFS"] = str(self.hrefs)

    def tearDown(self):
        os.environ.pop("FF_FAKE_HREFS", None)
        self.tearDownBase()

    def draw(self, a=0, b=89, name="x.mp4"):
        doc = self.doc()
        out = self.tmp / "o" / name
        engine._run_ff(doc, [{"kind": "video", "from": a, "to": b, "out": str(out), "scale": 1}], engine.browser(doc), None, None)
        return out

    def file(self, name, i=0):
        return plates.file_of(self.doc(), self.views[name]["src"][i])

    # ---- SC-005
    def stopped(self, *words, jobs=None, comp=None):
        """Both paths stop before anything is drawn, naming the words."""
        jobs = jobs or [{"kind": "video", "from": 0, "to": 89, "out": str(self.tmp / "no.mp4")}]
        for path in ("fframes", "remotion"):
            with self.subTest(path=path), mock.patch.object(engine, "deps_ok"), \
                    mock.patch.object(engine, "_run_ff", side_effect=AssertionError("drew")), \
                    mock.patch.object(engine.subprocess, "Popen", side_effect=AssertionError("drew")), \
                    mock.patch.object(engine.subprocess, "run", side_effect=AssertionError("drew")):
                with self.assertRaises(F.RmError) as e:
                    self.old_run(self.doc(), jobs, {"path": path, "browser": "", "gl": None}, None, comp)
                for w in words:
                    self.assertIn(w, e.exception.message)

    def test_ten_bad_pictures(self):
        p = self.file("street_wide", 7)
        keep = p.read_bytes()
        p.unlink()
        self.stopped("street/wide", "S2", "0007.jpg", "missing", "remotion plates demo street/wide")
        p.write_bytes(b"not a picture")
        self.stopped("0007.jpg", "cannot be read", "S2")
        p.write_bytes(b"")
        self.stopped("0007.jpg", "cannot be read")
        PF.picture(p, "navy", "320x180")
        self.stopped("0007.jpg", "320x180", "368x208")
        p.write_bytes(keep + b"x")
        self.stopped("street/wide", "changed since")
        p.write_bytes(keep)
        for src, word in (("demo/../../../film.json", "not a JPG"), ("demo/../../x.jpg", "outside"), ("other/plates/x.jpg", "outside"),
                          ("demo/plates/none.jpg", "missing")):
            v = {**self.views, "street_door": {**self.views["street_door"], "src": [src]}}
            plates.write(self.doc(), v)
            self.stopped("street/door", "S1", word)
        away = PF.picture(self.tmp / "away.jpg")
        link = self.d / "public" / "plates" / "link.jpg"
        link.symlink_to(away)
        plates.write(self.doc(), {**self.views, "street_door": {**self.views["street_door"], "src": ["demo/plates/link.jpg"]}})
        self.stopped("outside", "S1")

    def test_missing_view_and_broken_file(self):
        PF.shots(self.d, {"S1": ("red", "<Plate view={P.street_dor} t={t} />"), "S2": ("blue", "<g />"), "S3": ("green", "<g />")})
        self.stopped("street_dor", "S1", "remotion plates demo")
        plates.path(self.doc()).write_text("export const street_door = {id: 'x'};\n")
        self.stopped("street_door", "remotion plates")

    def test_cam_and_shared_files_are_refused(self):
        idx = self.d / "episode" / "index.tsx"
        src = idx.read_text()
        idx.write_text(src + "\nimport * as P from './plates';\nexport const X = P.street_door;\n")
        self.stopped("index.tsx", "street_door")
        idx.write_text(src)
        with mock.patch.object(F, "uses_cam", lambda d: True):
            self.stopped("withCam")

    def test_only_the_drawn_shots_are_checked(self):
        self.file("street_wide", 3).unlink()
        job = lambda a, b: [{"kind": "video", "from": a, "to": b}]  # noqa: E731
        plates.check(self.doc(), job(0, 29))
        plates.check(self.doc(), job(60, 89))
        plates.check(self.doc(), [{"kind": "still", "frame": 0}, {"kind": "still", "frame": 2}], "DemoBoard")
        plates.check(self.doc(), [{"kind": "audio"}])
        self.stopped("S2", jobs=[{"kind": "still", "frame": 1, "out": "x"}], comp="DemoBoard")
        self.stopped("S2", jobs=[{"kind": "still", "frame": 59, "out": "x"}])

    # ---- the pictures of a clip
    def test_clip_gets_its_own_pictures(self):
        self.assertEqual(len(frame_md5(self.draw(20, 39))), 20)
        c = self.calls()[-1]
        self.assertEqual(c["clips"], [[20, 39]])
        self.assertEqual(c["images"], [[plates.href(s) for s in self.views["street_door"]["src"] + self.views["street_wide"]["src"][:10]]])
        self.assertEqual(list((self.win / "jobs").rglob("*.jpg")), [])

    def test_split_past_the_cap(self):
        with mock.patch.object(plates, "CAP", 368 * 208 * 4 * 12):
            out = self.draw()
        c = self.calls()[-1]
        self.assertEqual([x for a, b in c["clips"] for x in range(a, b + 1)], list(range(90)))
        self.assertEqual(c["clips"], [[0, 40], [41, 52], [53, 89]])
        self.assertTrue(all(len(i) <= 12 for i in c["images"]))
        self.assertEqual(len(frame_md5(out)), 90)

    def test_split_edges(self):
        show = {0: ["a"], 1: ["a", "b"], 2: ["c"], 3: ["a"]}
        size = dict.fromkeys("abc", 1)
        self.assertEqual(plates.split(0, 4, show, size, 2), [(0, 1, ["a", "b"]), (2, 4, ["c", "a"])])
        self.assertEqual(plates.split(0, 1, {}, size, 2), [(0, 1, [])])
        self.assertEqual(plates.split(0, 1, {0: ["a"], 1: ["b"]}, size, 0.5), [(0, 0, ["a"]), (1, 1, ["b"])])

    def test_stills_batch(self):
        doc = self.doc()
        with mock.patch.object(plates, "CAP", 368 * 208 * 4):
            engine._run_ff(doc, [{"kind": "still", "frame": f, "out": str(self.tmp / "o" / f"{f}.png"), "scale": 1} for f in (5, 31, 44, 80)],
                           engine.browser(doc), None, None)
        c = self.calls()[-1]
        self.assertEqual(c["clips"], [[0, 0], [1, 1], [2, 3]])
        w = self.views["street_wide"]["src"]
        self.assertEqual(c["images"], [[plates.href(self.views["street_door"]["src"][0])], [plates.href(w[1])], [plates.href(w[14])]])
        self.assertTrue(all((self.tmp / "o" / f"{f}.png").is_file() for f in (5, 31, 44, 80)))

    def test_picture_the_code_does_not_name(self):
        PF.shots(self.d, {"S1": ("red", "<Plate view={P.street_door} t={t} />"), "S2": ("blue", "<Plate view={(P as any)[`street_${t}`]} t={t} />"),
                          "S3": ("green", "<g />")})
        with self.assertRaises(F.RmError) as e:
            self.draw()
        self.assertIn("S2", e.exception.message)
        self.assertIn("P.street_wide", e.exception.message)

    def test_foreign_picture(self):
        for h in ("/demo/photo.png", "data:image/png;base64,AAAA", "https://x.test/a.png"):
            self.hrefs.write_text(json.dumps({"61": [h]}))
            with self.assertRaises(F.RmError) as e:
                self.draw()
            self.assertIn("S3", e.exception.message)

    def test_picture_studio_ff_cannot_read(self):
        v = self.views["street_door"]
        p = self.file("street_door")
        p.write_bytes(p.read_bytes() + b"bad")
        plates.write(self.doc(), {**self.views, "street_door": {**v, "sha": plates.view_sha([p])}})
        with self.assertRaises(F.RmError) as e:
            self.draw()
        self.assertIn("not a picture", e.exception.message)
        self.assertEqual(len(self.calls()), 1)                              # exit 2: not tried again

    # ---- FR-007
    def stale(self, act):
        a = F.shot_hashes(self.doc())
        act()
        b = F.shot_hashes(self.doc())
        return sorted(s for s in b if a[s] != b[s])

    def write(self, **changes):
        self.views.update(changes)
        plates.write(self.doc(), {k: v for k, v in self.views.items() if v})

    def test_only_the_shots_of_a_view_go_stale(self):
        self.assertEqual(self.stale(lambda: self.write(street_door=PF.view(self.d, "street/door", 1, "red", tag="b"))), ["S1"])
        self.assertEqual(self.stale(lambda: self.write(street_high=PF.view(self.d, "street/high", 1, "red", tag="b"))), [])
        self.assertEqual(self.stale(lambda: self.write(street_new=PF.view(self.d, "street/new"))), [])
        self.assertEqual(self.stale(lambda: self.write(street_high=None)), [])
        self.assertEqual(self.stale(lambda: self.write(street_door=PF.view(self.d, "street/door", 5))), ["S1"])

    def test_view_through_a_helper(self):
        (self.d / "episode" / "helpers.tsx").write_text(PF.HEAD + "export const Walk: React.FC<any> = ({ t }) => <Plate view={P.street_high} t={t} />;\n")
        PF.shots(self.d, {"S1": ("red", "<Plate view={P.street_door} t={t} />"), "S2": ("blue", "<Plate view={P.street_wide} t={t} />"),
                          "S3": ("green", "<Walk t={t} />")})
        self.assertEqual(plates.reach(self.doc())["S3"], {"street_high"})
        self.assertEqual(self.stale(lambda: self.write(street_high=PF.view(self.d, "street/high", 1, "red", tag="b"))), ["S3"])
        self.file("street_high").unlink()
        self.stopped("street/high", "S3")

    def test_written_file_reads_back(self):
        self.assertEqual(plates.read(self.doc()), self.views)
        self.assertFalse(plates.write(self.doc(), self.views))


GOLD = ("1d7210fad0bdad4048f5b3fbb1fde44d99bd71fad2729ace5a788ba55f5cec0d")


class OldFilms(unittest.TestCase):
    """SC-006: a film without plates keeps every hash (main f90ca11, before specs/085)."""

    def test_helpers_as_before(self):
        import hashlib
        files = [("shots.tsx", "import React from 'react';\nimport { Walk } from './helpers';\nconst SKY = '#abc';\n"
                               "export const S1: React.FC = () => <Walk c={SKY} />;\nexport const S2: React.FC = () => <g fill={SKY} />;\n"),
                 ("helpers.tsx", "import React from 'react';\nconst STEP = 4;\nexport const Walk: React.FC<any> = ({ c }) => <g fill={c} x={STEP} />;\n"
                                 "export const ORDER = ['S1', 'S2'];\n")]
        self.assertEqual(hashlib.sha256(json.dumps(F._helpers(files), sort_keys=True, default=sorted).encode()).hexdigest(), GOLD)

    def test_plate_kit_file_counts_only_when_imported(self):
        from rmfake import make_film
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        try:
            d = make_film(tmp)
            self.assertNotIn(F.PLATE, F.kit_files(F.load(d)))
            self.assertFalse(plates.uses(F.load(d)))
            plates.check(F.load(d), [{"kind": "video", "from": 0, "to": 89}])
            before = F.hashes(F.load(d))["kit_hash"]
            (d / "episode" / "shots.tsx").write_text(PF.HEAD + "export const S1 = () => <g />;\n")
            self.assertIn(F.PLATE, F.kit_files(F.load(d)))
            self.assertNotEqual(F.hashes(F.load(d))["kit_hash"], before)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
