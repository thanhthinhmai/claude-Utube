"""specs/086: remotion stage: only what changed is drawn, a stopped run goes on, an edited scene that was not drawn again stops
the film, a finished scene keeps its previous version; the projection of the kit, of Blender's camera and of <Plate> agree.
fframes and Blender are fakes here; Node solves the scenes for real."""
import json
import math
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from rmfake import RM, F

import plates
import stagecheck
import setprobe
import stagefaults as X
import stageshots as S
from blender import config, local, views
from filmcheck import blocking as bk

HAVE_NODE = bool(shutil.which("node")) and (RM / "node_modules").exists()
KEEP = ("S4", "S9a", "S9b", "S32")


def _quiet(*_):
    pass


@unittest.skipUnless(HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class StageShotsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.d = self.tmp / "films" / "st"
        X.film(self.d, "right")
        for p in (self.d / "episode" / "stage").glob("S*.tsx"):
            if p.stem not in KEEP:
                p.unlink()
        tl = json.loads((self.d / "episode" / "timeline.json").read_text())
        tl["segments"] = [{**s, "a": 60 * i, "b": 60 * i + 60} for i, s in enumerate(x for x in tl["segments"] if x["shot"] in KEEP)]
        tl.update(total=60 * len(KEEP), shots=[{**s, "first": 60 * i} for i, s in enumerate(x for x in tl["shots"] if x["id"] in KEEP)])
        (self.d / "episode" / "timeline.json").write_text(json.dumps(tl))
        (self.d / "episode" / "stage" / "ledger.json").write_text(json.dumps({k: {"time": True, "why": "another case"} for k in ("S4>S9a", "S9b>S32")}))
        s = (self.d / "episode" / "shots.tsx").read_text().splitlines(True)
        (self.d / "episode" / "shots.tsx").write_text("".join(l for l in s if not l.startswith("export") or l.split()[2].rstrip(":") in KEEP))
        self.drawn, self.stop, self.sheets, self.fine = [], None, [], None
        self.looked, self.faults = [], []
        env = {k: v for k, v in os.environ.items() if k != "STUDIO_JOB"}
        for p in (mock.patch.dict(os.environ, env, clear=True), mock.patch.object(config, "settings", return_value={}), mock.patch.object(config, "check"),
                  mock.patch.object(local, "work_root", return_value=self.tmp / "work"), mock.patch.object(views, "blender_version", return_value="5.2.5"),
                  mock.patch.object(S, "draw_cards", side_effect=lambda work, got, say, film: self.sheets.append([x["id"] for x in got])), mock.patch.object(S, "draw_set", side_effect=self.blender),
                  mock.patch.object(setprobe, "look", side_effect=lambda *a, **k: self.looked.append(1) or self.faults)):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def blender(self, s, doc, work, batch, quality, say, fine, cards, times, then=None):
        import cv2
        import numpy as np
        self.fine = fine
        self.assertEqual({r["shot"] for r, _ in batch}, set(cards))
        times.update(cards_s=1, blender_s=2)
        for r, ticks in batch:
            for t in ticks:
                if self.stop is not None and len(self.drawn) >= self.stop:
                    raise F.RmError("check", "Blender stopped")
                h = int(S.scene(work / "scenes", r["shot"])["hashes"][t][:6], 16)
                im = np.zeros((108, 192, 3), np.uint8) + np.array([h & 255, h >> 8 & 255, h >> 16], np.uint8)
                cv2.imwrite(str(work / "out" / r["shot"] / f"{t:04d}.png"), im)
                self.drawn.append((r["shot"], t))

    def doc(self):
        return F.load(self.d)

    def make(self, *shots, **k):
        self.drawn = []
        S.make(self.doc(), shots, say=_quiet, **k)
        return self.drawn

    def edit(self, shot, a, b):
        p = self.d / "episode" / "stage" / f"{shot}.tsx"
        s = p.read_text()
        self.assertIn(a, s)
        p.write_text(s.replace(a, b))

    def pics(self, shot):
        r = S.index(self.doc())["scenes"][shot]
        d = S.pics_dir(self.doc(), shot, r["key"])
        return {p.name: (p.read_bytes(), p.stat().st_ino) for p in d.glob("*.jpg")}

    # ---- draft, full, nothing
    def test_draft_then_full(self):
        n = len(self.make(draft=True))
        self.assertLess(n, 7 * len(KEEP))
        before = (self.d / "episode" / "plates.ts").read_bytes(), (F.hashes(self.doc()), F.shot_hashes(self.doc()))
        self.assertEqual(60 * len(KEEP), len(self.make()))
        self.assertEqual(before, ((self.d / "episode" / "plates.ts").read_bytes(), (F.hashes(self.doc()), F.shot_hashes(self.doc()))), "an approval of the draft holds")
        self.assertEqual([], self.make())
        self.assertEqual([], self.make(draft=True))
        for s in KEEP:
            self.assertEqual({"full"}, {p["q"] for p in S.index(self.doc())["scenes"][s]["pics"].values()})

    def test_places_are_drawn_together(self):                                    # specs/089
        g = lambda *n: [({"shot": f"S{i}"}, None, list(range(x))) for i, x in enumerate(n)]  # noqa: E731
        size = lambda bs: [sum(len(x) for _, _, x in b) for b in bs]  # noqa: E731
        self.assertEqual([600, 650, 900, 10], size(S._batches([g(300), g(200, 100), g(650), g(900), g(10)])))
        self.assertEqual([], S._batches([]))
        calls = []
        with mock.patch.object(S, "draw_set", side_effect=lambda s, doc, work, batch, *a, **k: calls.append([r["place"] for r, _ in batch]) or
                               self.blender(s, doc, work, batch, *a, **k)):
            self.make()
        self.assertEqual(1, len(calls))
        for q in calls:                                            # the scenes of a place stay side by side: loaded once
            self.assertEqual(len(set(q)), 1 + sum(a != b for a, b in zip(q, q[1:])))

    def test_pictures_are_taken_while_blender_draws(self):                        # specs/089
        seen, old = [], {}

        def slow(s, doc, work, batch, *a, **k):
            self.blender(s, doc, work, batch, *a, **k)
            end = time.time() + 10
            while time.time() < end and len(list((S.out_dir(doc) / "new").glob("*/*.jpg"))) < 60:
                time.sleep(.01)
            seen.append(len(list((S.out_dir(doc) / "new").glob("*/*.jpg"))))
            self.assertEqual(old["S4"], self.pics("S4"), "the film shows its drafts until the drawing is over")
        self.make("S4", draft=True)
        old["S4"] = self.pics("S4")
        with mock.patch.object(S, "draw_set", side_effect=slow), mock.patch.object(S, "TAKE_S", .01):
            self.make("S4")
        self.assertEqual([60], seen)
        got = S.index(self.doc())["scenes"]["S4"]["pics"]
        for name, (data, _) in self.pics("S4").items():
            self.assertEqual(got[str(int(name[:4]) + S.index(self.doc())["scenes"]["S4"]["first"])]["sha"], S.hashlib.sha256(data).hexdigest()[:16])

    def test_a_faulty_set_draws_nothing(self):                                    # specs/089 US2
        self.faults = [{"rule": "set_dark", "severity": "block", "ref": "room", "what": "room: too dark", "fix": "add a lamp"}]
        with self.assertRaisesRegex(F.RmError, "nothing drawn"):
            self.make("S4")
        self.assertEqual([], self.drawn)
        self.faults = [{**self.faults[0], "excepted": {"reason": "a cave"}}]
        self.assertTrue(self.make("S4"))
        n = len(self.looked)
        self.make("S4")
        self.assertEqual(n, len(self.looked), "nothing to draw, nothing to look at")

    def full_workflow(self):
        f = self.d / "film.json"
        f.write_text(json.dumps({**json.loads(f.read_text()), "workflow": "full"}))
        e = self.d / "episode" / "episode.json"
        e.write_text(json.dumps({**json.loads(e.read_text()), "board": {"parts": {"P1": "S4-S9a", "P2": "S9b-S32"}}}))

    def test_the_rest_waits_for_the_first_part(self):                             # specs/089 US3
        from filmcheck import partvideo, points
        self.full_workflow()
        with mock.patch.object(S, "PILOT_S", 1):
            with self.assertRaises(F.RmError) as e:
                self.make()
            self.assertIn("remotion stage st S4,S9a", e.exception.message)
            self.assertRegex(e.exception.message, r"(S9b, S32|S32, S9b) wait")
            self.assertEqual([], self.drawn)
            self.assertTrue(self.make(draft=True), "a draft does not wait")
            self.assertEqual({"S4", "S9a"}, {s for s, _ in self.make("S4", "S9a")})
            x = S.left(self.doc())
            self.assertEqual((120, 120), (x["frames"], x["left_frames"]))
            self.assertAlmostEqual(x["seconds"], x["left_s"], delta=1)
            points._save(self.d, lambda rv: rv["approved"].__setitem__("video@P1", {"fingerprint": "x"}))
            with self.assertRaisesRegex(F.RmError, "changed since it was approved"):
                self.make()                                      # approved once, but not the video as it is now
            with mock.patch.object(partvideo, "state", return_value="approved") as st:
                self.assertEqual({"S9b", "S32"}, {s for s, _ in self.make()})
            self.assertEqual("P1", st.call_args[0][1])
            self.assertEqual(0, S.left(self.doc())["left_frames"])

    def test_a_short_film_does_not_wait(self):
        self.full_workflow()
        self.assertEqual(60 * len(KEEP), len(self.make()))

    # ---- one scene
    def test_only_the_edited_scene(self):
        self.make()
        was = {s: self.pics(s) for s in KEEP}
        self.edit("S9a", "gesture(t, 'R', .3, 1.4)", "gesture(t, 'R', .3, 1.2)")
        drawn = self.make()
        self.assertEqual({"S9a"}, {s for s, _ in drawn})
        self.assertLess(len(drawn), 60, "the frames before the change are kept")
        for s in KEEP:
            self.assertEqual(s != "S9a", was[s] == self.pics(s), s)
        top = S.index_path(self.doc()).parent
        self.assertEqual(2, len(list(top.glob("S9a-*"))), "one previous version is kept")
        self.edit("S9a", "gesture(t, 'R', .3, 1.2)", "gesture(t, 'R', .5, 1.4)")
        self.make()
        self.assertEqual(2, len(list(top.glob("S9a-*"))))

    def test_a_comment_draws_nothing(self):
        self.make()
        p, h = self.d / "episode" / "stage" / "S4.tsx", (F.hashes(self.doc()), F.shot_hashes(self.doc()))
        p.write_text(p.read_text() + "\n// a note\n")
        self.assertEqual([], self.make())
        self.assertEqual(h, (F.hashes(self.doc()), F.shot_hashes(self.doc())))
        self.assertIsNone(S.stale(self.doc(), "S4"))

    def test_the_place_and_the_cast(self):
        self.make("S4")
        p = self.d / "blender" / "sets" / "room.py"
        p.write_text(p.read_text() + "\n# a word\n")
        self.assertIn("place room", S.stale(self.doc(), "S4"))
        self.assertEqual(60, len(self.make("S4")))

    # ---- two Blenders
    def test_lanes(self):
        for sizes in ([60], [1, 59, 7], [30, 31], [5] * 13, [200, 1, 1]):
            batch = [(f"S{i}", list(range(n))) for i, n in enumerate(sizes)]
            for n in (1, 2):
                lanes = S._lanes(batch, n)
                self.assertEqual([(r, t) for r, ts in batch for t in ts], [(r, t) for part in lanes for r, ts in part for t in ts], "every frame once, in order")
                ns = [sum(len(ts) for _, ts in part) for part in lanes]
                self.assertEqual(n, len(ns))
                self.assertLessEqual(max(ns) - min(ns), 1)

    def test_one_fails_the_other_stops(self):
        mock.patch.stopall()
        work, killed, row = self.tmp / "w", [], {"shot": "S1", "place": "room", "variant": None, "at": {"script": "", "light": {}}}
        import threading
        dead = threading.Event()

        def launch(s, run, script, jobs, progress, procs):
            procs.append(run.name)
            if run.name == "run1":
                raise F.RmError("check", "Blender stopped")
            self.assertTrue(dead.wait(10), "the other one was left running")
            raise F.RmError("check", "killed")
        with mock.patch.object(views, "launch", side_effect=launch), mock.patch.object(local, "_kill", side_effect=lambda x: (killed.append(x), dead.set())), \
                mock.patch.object(views, "frame_size", return_value=(192, 108)), self.assertRaisesRegex(F.RmError, "Blender stopped"):
            os.environ["STUDIO_FF_WIN_DIR"] = str(self.tmp / "ff")
            self.addCleanup(os.environ.pop, "STUDIO_FF_WIN_DIR", None)
            S.draw_set({}, {"dir": self.d}, work, [(row, list(range(S.TWO_FROM)))], "full", _quiet)
        self.assertIn("run0", killed)

    def test_one_that_starts_after_the_stop(self):
        mock.patch.stopall()
        with mock.patch.object(local, "_kill") as kill:
            run = S._Running()
            run.append("early")
            run.stop()
            run.append("late")
        self.assertEqual(["early", "late"], [c.args[0] for c in kill.call_args_list])

    # ---- memory, and a Blender that dies on its own (Windows out of memory, 2026-12-28)
    def _set(self, launch, gb):
        mock.patch.stopall()
        row, said = {"shot": "S1", "place": "room", "variant": None, "at": {"script": "", "light": {}}}, []
        with mock.patch.object(views, "launch", side_effect=launch), mock.patch.object(views, "frame_size", return_value=(192, 108)), \
                mock.patch.object(views, "free_gb", return_value=gb), mock.patch.object(views, "_give_back", return_value=False), mock.patch.object(local, "_kill"), \
                mock.patch.dict(os.environ, {"STUDIO_FF_WIN_DIR": str(self.tmp / "ff")}):
            S.draw_set({}, {"dir": self.d}, self.tmp / "w", [(row, list(range(S.TWO_FROM)))], "full", said.append)
        return " ".join(said)

    def test_memory_decides_how_many(self):
        for gb, n in ((None, 2), (20, 2), (11, 2), (10, 1), (7, 1)):
            runs = []
            said = self._set(lambda s, run, *a, **k: runs.append(run.name), gb)
            self.assertEqual(n, len(runs), gb)
            self.assertEqual(n == 1, "one Blender instead of two" in said)
        runs = []
        with self.assertRaisesRegex(config.BlenderError, "6.0 GB of memory left") as e:
            self._set(lambda *a, **k: runs.append(1), 6)
        self.assertEqual(("memory", []), (e.exception.code, runs))

    def test_memory_linux_only_keeps_is_given_back(self):
        """2026-12-28: WSL kept 12 GB of files it had read, and Windows had no room for one Blender."""
        said = []
        for left, n in (([5, 6, 9], 1), ([5, 8, 12], 2), ([5, 5, 5, 5], None)):
            with mock.patch.object(views, "free_gb", side_effect=[*left, *[left[-1]] * 99]), mock.patch.object(views, "_give_back", return_value=True), \
                    mock.patch.object(views, "BACK_S", .1):
                if n:
                    self.assertEqual(n, views.room({}, 2, said.append))
                else:
                    self.assertRaises(config.BlenderError, views.room, {}, 2, said.append)
        self.assertIn("giving back", said[0])

    def test_a_crash_goes_on_once(self):
        runs = []

        def launch(s, run, script, jobs, progress, procs, crashed=True):
            runs.append(sum(j["frames"] for j in jobs))
            out = self.tmp / "w" / "out" / "S1"
            out.mkdir(parents=True, exist_ok=True)
            if run.name == "run0" and sum(j["frames"] for j in jobs) == 30:
                for t in range(10):
                    (out / f"{t:04d}.png").touch()
            if len(runs) <= dies:
                e = config.BlenderError("stopped", "Blender stopped (exit 9) before the run finished")
                e.crashed = crashed
                raise e
        dies = 2                                                   # both of the first turn
        self.assertIn("going on once", self._set(launch, None))
        self.assertEqual([30, 30, 50], runs, "what is missing, by one Blender")
        runs, dies = [], 9
        shutil.rmtree(self.tmp / "w")
        with self.assertRaisesRegex(config.BlenderError, "exit 9"):
            self._set(launch, None)
        self.assertEqual(3, len(runs))
        runs = []
        with self.assertRaises(config.BlenderError):               # a fault of the script comes back the same: not tried again
            self._set(lambda *a, **k: launch(*a, **k, crashed=False), None)
        self.assertLessEqual(len(runs), 2)

    # ---- the cards beside Blender (specs/089)
    def _beside(self, launch, draw, gb=None, n=6, frames=20, then=None):
        mock.patch.stopall()
        row = lambda i: {"shot": f"S{i}", "place": "room", "variant": None, "at": {"script": "", "light": {}}}  # noqa: E731
        work, times = self.tmp / "w", {}
        for i in range(1, n + 1):
            (work / "scenes" / f"S{i}").mkdir(parents=True, exist_ok=True)
        with mock.patch.object(views, "launch", side_effect=launch), mock.patch.object(S, "draw_cards", side_effect=draw), \
                mock.patch.object(views, "free_gb", return_value=gb), mock.patch.object(views, "_give_back", return_value=False), \
                mock.patch.object(local, "_kill"), mock.patch.dict(os.environ, {"STUDIO_FF_WIN_DIR": str(self.tmp / "ff")}):
            S.draw_set({}, {"dir": self.d}, work, [(row(i), list(range(frames))) for i in range(1, n + 1)], "full", _quiet, [192, 108],
                       fine=16, cards={f"S{i}": {"id": f"S{i}"} for i in range(1, n + 1)}, times=times, then=then)
        return times

    def _launch(self, seen, wait=True):
        def launch(s, run, script, jobs, progress, procs):
            q = json.loads((run / "request.json").read_text())
            seen.append((script, q["samples"], [j["id"] for j in jobs]))
            for j in jobs:
                end = time.time() + 10
                while not (self.tmp / "w" / "scenes" / j["id"] / "READY").is_file():
                    self.assertTrue(wait and time.time() < end, f"{j['id']} has no cards")
                    time.sleep(.01)
            (run / "log.txt").write_text("START\nset room 40 objects 12.5 s\nwaited S1 1.5 s\nDONE\n")
        return launch

    def test_cards_and_blender_side_by_side(self):
        seen, drew = [], []
        times = self._beside(self._launch(seen), lambda work, got, *a: drew.append([x["id"] for x in got]))
        self.assertEqual([["S1", "S4"], ["S2", "S5", "S3", "S6"]], drew, "first what each Blender starts with")
        self.assertEqual([("lane.py", 16)] * 2, [x[:2] for x in seen])
        self.assertEqual((12.5, 1.5), (times["load_s"], times["wait_s"]), "they work side by side: not twice")
        self.assertTrue((self.tmp / "w" / "run0" / "sets" / "lane.py").is_file())

    def test_the_next_batch_finds_its_cards(self):
        for fault in (False, True):
            drew, asked = [], []
            shutil.rmtree(self.tmp / "w", ignore_errors=True)
            for x in ("S7", "S8", "S9"):
                (self.tmp / "w" / "scenes" / x).mkdir(parents=True)
            ok = self._launch([])

            def then():
                asked.append(1)
                if fault:
                    raise F.RmError("check", "told when its turn comes")
                return [{"id": x} for x in ("S7", "S8", "S9")]

            def launch(s, run, *a, **k):
                ok(s, run, *a, **k)
                end = time.time() + 5
                while time.time() < end and not (asked if fault else (self.tmp / "w" / "scenes" / "S9" / "READY").is_file()):
                    time.sleep(.01)
            self._beside(launch, lambda work, got, *a: drew.append([x["id"] for x in got]), then=then)
            self.assertEqual([["S1", "S4"], ["S2", "S5", "S3", "S6"]] + ([] if fault else [["S7", "S8"], ["S9"]]), drew)

    def test_batches_are_prepared_ahead_once(self):
        solved, real = [], S.solve

        def ahead(s, doc, work, batch, *a, then=None, **k):
            if then:
                got = [x["id"] for x in then()]
                self.assertEqual(got, [x["id"] for x in then()])
                self.assertTrue(all((work / "scenes" / x / "scene.json").is_file() for x in got))
            self.blender(s, doc, work, batch, *a, **k)
        with mock.patch.object(S, "BATCH", 1), mock.patch.object(S, "draw_set", side_effect=ahead), \
                mock.patch.object(S, "solve", side_effect=lambda doc, rs, to, *a: solved.append((to.name, len(rs))) or real(doc, rs, to, *a)):
            self.assertEqual(60 * len(KEEP), len(self.make()))
        self.assertEqual(len(KEEP), sum(n for name, n in solved if name == "scenes"), "each scene once")

    def test_little_memory_one_after_the_other(self):
        seen, drew = [], []
        self._beside(self._launch(seen, wait=False), lambda work, got, *a: drew.append(len(got)), gb=10)
        self.assertEqual(([6], ["stage.py"]), (drew, [x[0] for x in seen]))

    def test_cards_fail_and_blender_stops(self):
        def launch(s, run, script, jobs, progress, procs):
            procs.append(run.name)
            end = time.time() + 10
            while not procs.stopped and time.time() < end:
                time.sleep(.01)
            e = config.BlenderError("stopped", "Blender stopped (exit 9)")
            e.crashed = True
            raise e

        def draw(*a):
            raise F.RmError("software", "no GPU for the figures")
        with self.assertRaisesRegex(F.RmError, "no GPU for the figures"):
            self._beside(launch, draw)

    def test_blender_dies_the_cards_go_on_once(self):
        seen, drew = [], []
        good = self._launch(seen, wait=False)

        def launch(s, run, script, *a, **k):
            if script == "lane.py":
                e = config.BlenderError("stopped", "Blender stopped (exit 9) before the run finished")
                e.crashed = True
                raise e
            good(s, run, script, *a, **k)

        def draw(work, got, *a):
            time.sleep(.05)
            drew.extend(x["id"] for x in got)
        self._beside(launch, draw)
        self.assertEqual(["stage.py"], [x[0] for x in seen])
        self.assertEqual(sorted(f"S{i}" for i in range(1, 7)), sorted(drew), "the cards already drawn are kept")

    def test_a_card_scene_waits_in_blender(self):
        """sets/lane.py without Blender: it waits for the mark, says so, and gives up."""
        import importlib.util
        import sys
        import types
        def fail(code, msg):
            raise RuntimeError(msg)
        said = []
        fake = {"entry": types.SimpleNamespace(log=said.append, fail=fail), "stage": types.SimpleNamespace()}
        with mock.patch.dict(sys.modules, fake):
            spec = importlib.util.spec_from_file_location("lane_test", views.KIT / "lane.py")
            lane = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(lane)
        p = self.tmp / "scenes" / "S7" / "scene.json"
        p.parent.mkdir(parents=True)
        p.write_text("{}")
        n = [0]

        def sleep(_):
            n[0] += 1
            time.sleep(.1)
            if n[0] == 3:
                (p.parent / "READY").touch()
        lane.EVERY_S = 0
        lane.ready(str(p), sleep)
        self.assertEqual("wait S7", said[0])
        self.assertRegex(said[-1], r"^waited S7 0\.\d s$")
        (p.parent / "READY").unlink()
        lane.GIVE_UP_S = -1
        self.assertRaisesRegex(RuntimeError, "did not come", lane.ready, str(p), sleep)

    def test_how_finely(self):
        """A film of before keeps 32 and its pictures; "samples": 16 draws them again and says what it took."""
        row, light = {"set": "a", "variant": None}, {}
        self.assertEqual(S.look_key(row, "5", [1, 1], light), S.look_key(row, "5", [1, 1], light, 32))
        self.assertNotEqual(S.look_key(row, "5", [1, 1], light), S.look_key(row, "5", [1, 1], light, 16))
        self.assertEqual(60, len(self.make("S4")))
        self.assertEqual(32, self.fine)
        p = self.d / "film.json"
        f = json.loads(p.read_text())
        p.write_text(json.dumps({**f, "samples": 16}))
        self.assertIsNone(S.stale(self.doc(), "S4"), "nothing approved is asked for again")
        self.assertEqual(60, len(self.make("S4")))
        self.assertEqual(16, self.fine)
        r = S.timings(self.doc())
        self.assertEqual([(32, 60, ["S4"]), (16, 60, ["S4"])], [(x["samples"], x["frames"], x["scenes"]) for x in r])
        self.assertEqual((1, 2), (r[-1]["cards_s"], r[-1]["blender_s"]))
        p.write_text(json.dumps({**f, "samples": 20}))
        self.assertRaisesRegex(F.RmError, "16 or 32", self.make, "S4")

    # ---- a stop
    def test_goes_on_where_it_stopped(self):
        self.stop = 25
        with self.assertRaises(F.RmError):
            self.make("S4")
        self.assertNotIn("S4", S.index(self.doc())["scenes"])
        self.stop = None
        self.assertEqual(35, len(self.make("S4")))
        self.assertEqual(60, len(self.pics("S4")))
        self.assertFalse(list((self.tmp / "work").rglob("*.png")), "nothing is left in the work folder")

    def test_refusals(self):
        with mock.patch.dict(os.environ, {"STUDIO_JOB": "1"}):
            with self.assertRaises(S.BlenderError) as e:          # specs/087: the app draws; here is no line to it
                self.make()
            self.assertEqual("not_here", e.exception.code)
            S.status(self.doc(), say=_quiet)
        with mock.patch.object(S.shutil, "disk_usage", return_value=mock.Mock(free=1e6)):
            with self.assertRaises(F.RmError) as e:
                self.make("S4")
            self.assertIn("GB free", e.exception.message)
        w = self.tmp / "work" / "st" / "stage"
        w.mkdir(parents=True, exist_ok=True)
        (w / "lock").write_text("1")
        with mock.patch.object(views, "_alive", return_value=True), self.assertRaises(F.RmError) as e:
            self.make("S4")
        self.assertIn("another remotion stage", e.exception.message)
        self.assertEqual([], self.drawn)

    def test_a_fault_draws_nothing(self):
        self.edit("S4", "carry('crate', 'hold')", "{}")
        with self.assertRaises(F.RmError) as e:
            self.make("S4")
        self.assertIn("nothing drawn", e.exception.message)
        self.assertEqual([], self.drawn)

    # ---- the film stops until it is drawn again
    def test_the_film_waits(self):
        job = [{"kind": "video", "from": 0, "to": 59}]
        with self.assertRaises(F.RmError) as e:
            plates.check(self.doc(), job)
        self.assertIn("remotion stage st", e.exception.message)
        self.make(draft=True)
        still = [{"kind": "still", "from": 40, "to": 40, "frame": 40}]
        plates.check(self.doc(), still)
        with self.assertRaises(F.RmError) as e:
            plates.check(self.doc(), job)
        self.assertIn("not drawn in full", e.exception.message)
        self.make()
        plates.check(self.doc(), job)
        self.edit("S4", "nod(t, .5)", "nod(t, .9)")
        for j in (job, still):
            with self.assertRaises(F.RmError) as e:
                plates.check(self.doc(), j)
            self.assertIn("S4", e.exception.message)
        plates.check(self.doc(), [{"kind": "video", "from": 60, "to": 119}])

    def test_what_is_heard(self):
        import soundsuggest as SS
        S.check(self.doc(), say=_quiet)
        got = SS.stage(self.d, self.tmp / "nosfx")
        steps = [e for e in got if e["kind"] == "footstep"]
        self.assertGreaterEqual(len(steps), 2)
        self.assertEqual({"S32"}, {e["shot"] for e in steps}, "only the one who walks")
        self.assertTrue(all(6.0 <= e["t"] < 8.0 for e in steps), "on the film's clock")
        self.assertTrue(SS.table({"stage": got}))

    # ---- metres, cards and pixels (T012)
    def test_projection_within_two_pixels(self):
        self.make(draft=True)
        decl, worst, n = plates.read(self.doc()), 0, 0
        for s in KEEP:
            sc = S.scene(S.out_dir(self.doc()), s)
            for row in sc["rows"][::7]:
                v, cam = stagecheck.view(row), decl[f"stage_{s}"]["cams"][row["i"]]
                for name, f in row["figs"].items():
                    fig = stagecheck.Fig(name, f, row["cam"]["pos"], [])
                    for j, w in f["world"].items():
                        self.assertLess(math.dist(fig.at(f["joints"][j]), w), 1e-3)
                        p, q = v.project(w), [w[i] - cam["loc"][i] for i in range(3)]
                        if not p or not stagecheck.inside(p):
                            continue
                        x, y, z = (sum(cam["R"][k][i] * q[i] for i in range(3)) for k in range(3))
                        worst, n = max(worst, math.dist(p, (960 - cam["F"] * x / z, 540 + cam["F"] * y / z))), n + 1
        self.assertGreater(n, 100)
        self.assertLessEqual(worst, 2.0)


if __name__ == "__main__":
    unittest.main()
