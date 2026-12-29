"""specs/087 T013, T016: a job of the app gets its Blender pictures: the request goes through the real proxy, the worker's
Drawer starts the real child, Blender and studio-ff are fakes, Node solves the scenes for real."""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import httpx

from helpers import REPO, Studio, film_job

sys.path[:0] = [str(REPO / "tools" / "remotion"), str(REPO / "tools" / "fframes"), str(REPO / "tools")]
sys.path.append(str(REPO / "tests" / "remotion"))

NODE = bool(shutil.which("node")) and (REPO / "tools" / "remotion" / "node_modules").exists()
STAGE = {"kind": "stage", "film": "st", "size": [320, 180], "quality": "full",
         "items": [{"id": "S4", "place": "room", "variant": None, "key": "ab" * 8, "frames": [0, 1]}]}


class Api(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        self.addCleanup(self.s.close)
        import proxy
        from blender import draws
        from studio import db
        self.draws, self.data = draws, Path(db.data_dir())
        self.box = Path(tempfile.mkdtemp(prefix="draw-"))
        self.addCleanup(shutil.rmtree, self.box, True)
        env = {k: v for k, v in os.environ.items() if k not in ("STUDIO_JOB", "STUDIO_FF_HOLDER", "FAKE_BLENDER_MODE", "FAKE_BLENDER_STOP")}
        env.update(STUDIO_BLENDER_FAKE="1", STUDIO_BLENDER_WORK=str(self.box / "work"), STUDIO_BLENDER_CONFIG=str(self.box / "b.json"),
                   STUDIO_FF_WIN_DIR=str(self.box / "ff"), STUDIO_FF_FAKE=str(REPO / "tests" / "remotion" / "fffake.py"),
                   STUDIO_FF_CONFIG=str(self.box / "ff.json"))
        p = mock.patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)
        draws._READY.update(value=None)
        self.c = self.s.signup_verified("draw@example.com")
        self.jid = film_job(self.c).json()["id"]
        self.token = proxy.issue(self.jid)
        self.film = self.data / "jobs" / self.jid / "films" / "st"
        self.film.mkdir(parents=True)
        self.running, self.drawer, self.end = {self.jid}, None, threading.Event()

    def worker(self):
        self.drawer = self.draws.Drawer(lambda j: j in self.running)

        def loop():
            while not self.end.wait(.1):
                self.drawer.tick()
            self.drawer.close()
        t = threading.Thread(target=loop, daemon=True)
        t.start()
        self.addCleanup(lambda: (self.end.set(), t.join(15)))

    def call(self, method, path, body=None, token=None):
        r = httpx.request(method, self.s.proxy.url + path, headers={"authorization": f"Bearer {token or self.token}"}, json=body, timeout=30)
        return r.status_code, r.json()

    def ask(self, body=None):
        code, r = self.call("POST", "/internal/draw", body or STAGE)
        self.assertEqual(201, code, r)
        return r["id"]

    def until(self, rid, states=("done", "failed", "stopped"), s=30):
        end = time.time() + s
        while True:
            r = self.call("GET", f"/internal/draw/{rid}")[1]
            if r["state"] in states:
                return r
            self.assertLess(time.time(), end, r)
            time.sleep(.1)

    # ---- who may ask, and for what
    def test_only_with_a_token_and_only_its_own(self):
        import proxy
        self.assertEqual(401, self.call("GET", "/internal/draw/status", token="nope")[0])
        rid = self.ask()
        other = film_job(self.s.signup_verified("else@example.com")).json()["id"]
        t = proxy.issue(other)
        for m in ("GET", "DELETE"):
            self.assertEqual(404, self.call(m, f"/internal/draw/{rid}", token=t)[0])
        self.assertEqual(404, self.call("GET", "/internal/draw/draw-20261228-000000-ffffffffffffffff")[0])
        self.assertEqual(404, self.call("GET", "/internal/draw/..%2f..%2fx")[0])
        self.assertEqual("queued", self.call("GET", f"/internal/draw/{rid}")[1]["state"])

    def test_nothing_but_names(self):                                              # FR-017
        it = STAGE["items"][0]
        for change in ({"film": "../st"}, {"film": "other-film"}, {"kind": "render"}, {"size": [320, "180"]}, {"items": []}, {"of": [1]},
                       {"quality": "x"}, *({"items": [{**it, **x}]} for x in (
                           {"id": "S4/../.."}, {"id": "../S4"}, {"place": "../room"}, {"place": "/etc/x"}, {"variant": "a b"}, {"key": "zz"},
                           {"frames": []}, {"frames": [-1]}, {"frames": ["1"]}, {"frames": [True]}, {"frames": 3})), {"items": [it, it]}):
            with self.subTest(change):
                self.assertIn(self.call("POST", "/internal/draw", {**STAGE, **change})[0], (404, 422))
        plate = {"id": "street/wide", "place": "street", "key": "ab" * 8, "frames": 1,
                 "data": {"loc": [0, -4, 1.5], "look": [0, 0, 1], "lens": 35, "samples": 64, "over": 1.1, "shots": [], "alpha": False}}
        self.call("DELETE", "/internal/draw/" + self.ask({**STAGE, "kind": "plates", "items": [plate]}))
        for change in (*({"data": {**plate["data"], **x}} for x in ({"over": 50}, {"samples": 10 ** 6}, {"lens": 0}, {"loc": [0, 1]}, {"look": "x"}, {"exe": "x"})),
                       {"id": "../x"}, {"data": {"a": "x" * 200}}, {"data": {"a": float("1e9")}}, {"frames": 0}):
            with self.subTest(change):
                self.assertEqual(422, self.call("POST", "/internal/draw", {**STAGE, "kind": "plates", "items": [{**plate, **change}]})[0])
        rid = self.ask({**STAGE, "items": [{**it, "script": "import os", "path": "/x"}]})
        self.assertEqual({"id", "place", "variant", "key", "frames"}, set(self.draws.get(rid)["items"][0]), "unknown fields are dropped")

    def test_scene_json_is_written_again(self):
        """Only the fields Blender reads, only the frames asked for."""
        from blender import drawrun
        raw = {"id": "S4", "U": 1, "sheet": [1920, 1080], "evil": "/x", "sheets": [[{"file": "pics/a.png", "x": 0, "y": 0, "w": 9, "h": 9, "path": "/x"}]],
               "rows": [{"i": i, "t": 0, "more": "/x", "cam": {"pos": [0, 0, 0], "look": [0, 1, 0], "lens": 35, "focus": 2, "fstop": 2, "R": 1},
                         "props": {"cup": {"at": [0, 0, 0], "tip": 0, "turn": 0, "file": "/x"}},
                         "cards": [{"name": "a", "pos": [0, 0, 0], "push": 0, "feet": [{"at": [0, 0, 0], "sc": 1}], "file": "/x",
                                    "pic": {"file": "pics/a.png", "region": [0, 0, 1, 1], "path": "/x"}}]} for i in range(3)]}
        got = drawrun._scene(json.dumps(raw).encode(), {"id": "S4", "frames": [0, 2]})
        self.assertEqual([0, 2], [r["i"] for r in got["rows"]])
        self.assertNotIn("/x", json.dumps(got))

    def test_not_too_much_at_once(self):
        for n in ("aa", "bb"):
            (self.film.parent / n).mkdir()
        self.ask()
        rid = self.ask({**STAGE, "film": "aa"})
        self.assertEqual(409, self.call("POST", "/internal/draw", {**STAGE, "film": "bb"})[0])
        many = [{**STAGE["items"][0], "id": f"S{i}", "frames": list(range(3600))} for i in range(1, 11)]
        self.assertEqual(422, self.call("POST", "/internal/draw", {**STAGE, "film": "bb", "items": many})[0])
        self.assertEqual(413, self.call("POST", "/internal/draw", {**STAGE, "x": "y" * 4_100_000})[0])
        self.assertEqual(422, self.call("POST", "/internal/draw", [1])[0])
        with mock.patch.object(self.draws, "KEEP_JOB", 1):
            for _ in range(4):
                self.draws.fail(rid, "stopped", "x")
                rid = self.ask({**STAGE, "film": "aa"})
        self.assertLessEqual(len(self.draws.every()), 4)
        self.assertEqual({"id", "key"}, set(next(r for r in self.draws.every() if r["state"] == "stopped")["items"][0]))

    def test_no_folder_of_the_owner_in_an_answer(self):
        bad = {"ready": False, "code": "bad_work", "message": "/mnt/e/private is gone", "fix": "f", "version": None, "gpu": None}
        with mock.patch.object(self.draws, "ready", return_value=bad):
            for r in (self.call("GET", "/internal/draw/status"), self.call("POST", "/internal/draw", STAGE)):
                self.assertNotIn("private", json.dumps(r[1]))

    def test_a_film_that_is_a_link(self):
        (self.film.parent / "ln").symlink_to(self.data)
        self.assertEqual(404, self.call("POST", "/internal/draw", {**STAGE, "film": "ln"})[0])

    def test_one_at_a_time_per_film(self):
        self.ask()
        self.assertEqual(409, self.call("POST", "/internal/draw", STAGE)[0])

    def test_a_team_server_does_not_draw(self):
        with mock.patch.dict(os.environ, {"RUNNER": "docker"}):
            self.draws._READY.update(value=None)
            st = self.call("GET", "/internal/draw/status")[1]
            self.assertEqual((False, "not_here"), (st["ready"], st["code"]))
            self.assertEqual(409, self.call("POST", "/internal/draw", STAGE)[0])

    # ---- faults are said with what to do
    def test_what_the_job_wrote_is_checked(self):
        self.worker()
        sets = self.film / "blender" / "sets"
        sets.mkdir(parents=True)
        for text, code, word in (("import os\n", "unsafe_set", "line 1: import"), ("def build(k, variant):\n    pass\n", "script", "scene.json")):
            (sets / "room.py").write_text(text)
            r = self.until(self.ask())
            self.assertEqual(("failed", code), (r["state"], r["error"]["code"]))
            self.assertIn(word, r["error"]["message"])
            self.assertTrue(r["error"]["fix"])
        here = self.film / "out" / ".draw" / "scenes" / "S4"
        here.mkdir(parents=True)

        def row(i, card=None, **k):
            return {"i": i, "t": 0, "cam": {"pos": [0, -4, 1], "look": [0, 0, 1], "lens": 35, "focus": None, "fstop": 2}, "props": {},
                    "cards": [{"name": "a", "pos": [0, 0, 0], "push": 0, "feet": [], **(card or {})}], **k}
        good = {"id": "S4", "U": 1, "sheet": [1920, 1080], "rows": [row(0), row(1)], "sheets": [[{"file": "pics/a.png", "x": 0, "y": 0, "w": 9, "h": 9}]]}
        for bad in ({"sheets": [[{"file": "../../../x.png", "x": 0, "y": 0, "w": 9, "h": 9}]]}, {"sheets": [[{"file": "/tmp/x.png", "x": 0, "y": 0, "w": 9, "h": 9}]]},
                    {"id": "S5"}, {"rows": []}, {"sheet": [1, 1]}, *({"rows": [row(0), row(1, **x)]} for x in (
                        {"card": {"pic": {"file": "/home/x/secret.png", "region": [0, 0, 1, 1]}}}, {"card": {"shade": {"file": "\\\\host\\a.png", "region": [0, 0, 1, 1]}}},
                        {"card": {"pic": {"file": "pics/other.png", "region": [0, 0, 1, 1]}}}, {"card": {"pos": [0, 0, float("nan")]}},
                        {"cam": {"pos": [0, 0, "1"], "look": [0, 0, 1], "lens": 35, "focus": None, "fstop": 2}}))):
            (here / "scene.json").write_text(json.dumps({**good, **bad}))
            r = self.until(self.ask())
            self.assertEqual(("failed", "script", "S4"), (r["state"], r["error"]["code"], r["error"]["item"]), bad)
        (here / "scene.json").unlink()
        secret = self.box / "secret.json"
        secret.write_text(json.dumps(good))
        (here / "scene.json").symlink_to(secret)
        r = self.until(self.ask())
        self.assertIn("not a plain file", r["error"]["message"])
        self.assertFalse(list(self.box.rglob("*.png")))

    def test_the_job_went_away(self):
        with mock.patch.object(self.draws, "SILENT_S", 1):
            rid = self.ask()
            time.sleep(1.2)
            self.worker()
            end = time.time() + 10
            while self.draws.get(rid)["state"] != "stopped":
                self.assertLess(time.time(), end)
                time.sleep(.1)
        self.assertIn("silent", self.draws.get(rid)["error"]["message"])

    def test_a_restart_ends_what_was_left(self):
        rid = self.ask()
        self.draws.update(rid, state="drawing")
        with mock.patch.object(self.draws, "sweep") as sweep:
            self.draws.Drawer(lambda j: True).recover()
        sweep.assert_called_once_with([self.jid])
        self.assertEqual("stopped", self.draws.get(rid)["state"])


@unittest.skipUnless(NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class InAJob(Api):
    """`remotion stage` and `remotion plates` as a job runs them."""
    test_only_with_a_token_and_only_its_own = test_nothing_but_names = test_a_film_that_is_a_link = test_one_at_a_time_per_film = None
    test_scene_json_is_written_again = test_not_too_much_at_once = test_no_folder_of_the_owner_in_an_answer = None
    test_a_team_server_does_not_draw = test_what_the_job_wrote_is_checked = test_the_job_went_away = test_a_restart_ends_what_was_left = None

    def setUp(self):
        super().setUp()
        import film
        import stagefaults
        import stageshots
        self.F, self.S = film, stageshots
        shutil.rmtree(self.film)
        stagefaults.film(self.film, "right")
        keep, n = ("S4", "S32"), 12
        ep = self.film / "episode"
        for p in (ep / "stage").glob("S*.tsx"):
            if p.stem not in keep:
                p.unlink()
        tl = json.loads((ep / "timeline.json").read_text())
        tl.update(total=n * len(keep), segments=[{"shot": s, "a": n * i, "b": n * i + n, "t0": 0, "t1": n} for i, s in enumerate(keep)],
                  shots=[{**next(x for x in tl["shots"] if x["id"] == s), "first": n * i} for i, s in enumerate(keep)])
        (ep / "timeline.json").write_text(json.dumps(tl))
        (ep / "stage" / "ledger.json").write_text(json.dumps({"S4>S32": {"time": True, "why": "another case"}}))
        lines = (ep / "shots.tsx").read_text().splitlines(True)
        (ep / "shots.tsx").write_text("".join(x for x in lines if not x.startswith("export") or x.split()[2].rstrip(":") in keep))
        os.environ.update(STUDIO_JOB=self.jid, STUDIO_PROXY=self.s.proxy.url, STUDIO_JOB_TOKEN=self.token)
        self.says = []

    def make(self, *shots, **k):
        self.says.clear()
        return self.S.make(self.F.load(self.film), shots, say=self.says.append, **k)

    def pics(self, shot):
        doc = self.F.load(self.film)
        return {p.name: p.read_bytes() for p in self.S.pics_dir(doc, shot, self.S.index(doc)["scenes"][shot]["key"]).glob("*.jpg")}

    def last(self):
        return max(self.draws.every(), key=lambda r: r["created"])

    def test_scenes(self):
        self.worker()
        self.assertEqual({"S4", "S32"}, set(self.make()))
        a, b = self.pics("S4"), self.pics("S32")
        self.assertEqual((12, 12), (len(a), len(b)))
        self.assertEqual([], self.make())
        self.assertFalse(list((self.box / "work").rglob("*.png")), "the core's copy is gone")
        self.assertEqual(32, self.last()["samples"])
        t = self.S.timings(self.F.load(self.film))[-1]             # specs/089: what it took, also from the app's core
        self.assertEqual(24, t["frames"])
        self.assertGreater(min(t["cards_s"], t["blender_s"]), 0)
        self.assertFalse(list((self.film / "out").rglob("*.svg")))
        n = len(self.draws.every())
        p = self.film / "episode" / "stage" / "S4.tsx"
        p.write_text(p.read_text().replace("cam: (t) => still(", "cam: (t) => still(", 1) + "\n")
        self.assertEqual(["S4"], self.make(), "written down again")
        self.assertEqual(n, len(self.draws.every()), "no picture changed, nothing asked")
        self.assertEqual((a, b), (self.pics("S4"), self.pics("S32")))
        cam = "cam: (t) => still([0, -4, 1.4], [0, 0, 1.2]), "      # a note on S4: its camera (SC-003)
        text = p.read_text()
        i = text.index("cam: (t) =>")
        p.write_text(text[:i] + cam + text[text.index("\n", i) + 1:])
        self.assertEqual(["S4"], self.make())
        self.assertEqual(["S4"], [x["id"] for x in self.last()["items"]], "only that scene is asked for")
        self.assertEqual(b, self.pics("S32"), "the others are the same to the byte")
        self.assertNotEqual(a, self.pics("S4"))

    def test_stopped_goes_on(self):
        """The command dies half way: Blender stops, and the next run draws only the rest."""
        self.worker()
        os.environ["FAKE_BLENDER_MODE"] = "slow"
        real, polls = self.S.drawclient._call, []

        def call(method, path, body=None):
            r = real(method, path, body)
            if method == "GET" and (r.get("progress") or {}).get("frame", 0) >= 3:
                polls.append(r["progress"])
                raise KeyboardInterrupt
            return r
        with mock.patch.object(self.S.drawclient, "_call", call), mock.patch.object(self.S.drawclient, "POLL_S", .1), self.assertRaises(KeyboardInterrupt):
            self.make()
        t = time.time()
        while self.last()["state"] != "stopped":
            self.assertLess(time.time() - t, 10, "SC-005")
            time.sleep(.05)
        self.assertEqual((24, 2), (polls[0]["frames"], polls[0]["total"]))
        have = len([p for p in (self.box / "work").rglob("*.png") if p.parent.parent.name == "out" and ".part" not in p.name])
        self.assertGreaterEqual(have, 3)
        self.assertLess(have, 24)
        del os.environ["FAKE_BLENDER_MODE"]
        self.make()
        self.assertEqual((12, 12), (len(self.pics("S4")), len(self.pics("S32"))))
        log = (self.box / "work" / "app" / self.jid / "st" / "stage" / "run0" / "log.txt").read_text()
        self.assertEqual(24 - have, log.count("frame "))

    def test_each_fault_of_blender(self):
        self.worker()
        for mode, code in (("gpu_software", "gpu_software"), ("err", "script")):
            with mock.patch.dict(os.environ, {"FAKE_BLENDER_MODE": mode}), self.assertRaises((self.S.BlenderError, self.F.RmError)) as e:
                self.make()
            self.assertEqual(code, self.last()["error"]["code"])
            self.assertIn("→", e.exception.message, "it says what to do")

    def test_an_unsafe_set_names_its_line(self):
        self.worker()
        p = self.film / "blender" / "sets" / "room.py"
        p.write_text(p.read_text() + "\nQ = [open]\n")
        with self.assertRaises(self.S.BlenderError) as e:
            self.make()
        self.assertEqual("unsafe_set", e.exception.code)
        self.assertRegex(e.exception.message, r"line \d+: open")

    def test_backgrounds(self):                                                    # US5
        from blender import views
        self.worker()
        (self.film / "blender" / "sets" / "street.py").write_text(
            'def views(v):\n    v.view("wide", loc=(-5, -3, 1.2), look=(2, 1, 1), lens=27)\n    v.view("door", loc=(0, -4, 1.5), look=(0, 2, 1.4), lens=40)\n\n\n'
            'def build(k, variant=None):\n    k.box((0, 0, 0), (1, 1, 1), k.mat("#ff0000"))\n')
        doc = self.F.load(self.film)
        self.assertEqual({"street/wide", "street/door"}, set(views.make(doc, say=self.says.append)))
        self.assertEqual([], views.make(doc, say=self.says.append))
        self.assertFalse(list((self.box / "work").rglob("*.png")))


if __name__ == "__main__":
    unittest.main()
