"""specs/087 T004: the GPU lock (tools/fframes/ff.py) shared by fframes and Blender: turns in order of arrival, a dead holder
is passed over, one that beats is not, a long run gives way."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "remotion"), str(ROOT / "tools" / "fframes")]

import ff  # noqa: E402
from blender import views  # noqa: E402

CHILD = """import sys, time; sys.path.insert(0, sys.argv[1]); import ff
p = ff.lock(sys.argv[2], wait=30); open(sys.argv[3], "a").write(sys.argv[2] + "\\n"); time.sleep(float(sys.argv[4])); ff.unlock(p)"""


class GpuLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.win, self.out = Path(self.tmp.name) / "ff", Path(self.tmp.name) / "order"
        env = {k: v for k, v in os.environ.items() if k not in ("STUDIO_JOB", "STUDIO_GPU_WHO", ff.HOLDER)}
        p = mock.patch.dict(os.environ, {**env, "STUDIO_FF_WIN_DIR": str(self.win)}, clear=True)
        p.start()
        self.addCleanup(p.stop)

    def child(self, name, hold=0.1):
        env = {k: v for k, v in os.environ.items() if k != ff.HOLDER}
        p = subprocess.Popen([sys.executable, "-c", CHILD, str(ROOT / "tools" / "fframes"), name, str(self.out), str(hold)], env=env)
        self.addCleanup(lambda: (p.kill(), p.wait()))
        return p

    def until(self, what, s=10):
        end = time.time() + s
        while not what():
            self.assertLess(time.time(), end, "waited too long")
            time.sleep(.02)

    def test_who_came_first_goes_first(self):
        mine = ff.lock("mine")
        kids = []
        for i, n in enumerate("abc"):
            kids.append(self.child(n))
            self.until(lambda i=i: len(ff.waiting()) == i + 1)
        self.assertEqual(["a", "b", "c"], [x["film"] for x in ff.waiting()])
        ff.unlock(mine)
        for k in kids:
            self.assertEqual(0, k.wait(20))
        self.assertEqual("a\nb\nc\n", self.out.read_text())
        self.assertFalse((self.win / "lock").exists())
        self.assertFalse(list((self.win / "queue").iterdir()))

    def test_a_dead_holder_and_a_dead_waiter(self):
        a = self.child("a", 60)
        self.until(self.out.exists)
        b = self.child("b", 60)
        self.until(lambda: len(ff.waiting()) == 1)
        for p in (b, a):
            p.kill()
            p.wait()
        t = time.time()
        ff.unlock(ff.lock("mine", wait=10))
        self.assertLess(time.time() - t, 3, "nobody waits for the dead")

    def test_another_linux_counts_by_its_beat(self):
        """The desktop app's Linux and this one share the lock: a pid of the other says nothing, a fresh file does."""
        self.win.mkdir()
        p = self.win / "lock"
        p.write_text(json.dumps({"film": "app film", "who": "app", "token": "t1", "pid": 999999999, "space": "another"}))
        with self.assertRaisesRegex(ff.FFError, "app film"):
            ff.lock("mine")
        os.utime(p, (time.time() - ff.DEAD_S - 1,) * 2)
        with mock.patch.object(ff, "BEAT_S", .1):
            ff.unlock(ff.lock("mine"))

    def test_asleep_is_not_dead(self):
        """After the computer slept every beat looks old. A holder we can see is asked by its process; another Linux gets one more beat."""
        p = ff.lock("mine")
        os.utime(p, (1, 1))
        self.assertTrue(ff._live(p))
        cur = json.loads(p.read_text())
        p.write_text(json.dumps({**cur, "born": "1"}))
        self.assertFalse(ff._live(p), "the pid was given to another program")
        p.write_text(json.dumps({**cur, "space": "another"}))
        os.utime(p, (1, 1))
        threading.Timer(.2, os.utime, (p,)).start()
        with mock.patch.object(ff, "BEAT_S", .1):
            ff._sweep(p)
        self.assertTrue(p.exists(), "it beat again")
        p.write_text(json.dumps(cur))
        ff.unlock(p)

    def test_the_holder_beats(self):
        with mock.patch.object(ff, "BEAT_S", .05):
            p = ff.lock("mine")
            os.utime(p, (1, 1))
            self.until(lambda: p.stat().st_mtime > 1)
            ff.unlock(p)

    def test_waits_as_long_as_it_takes_only_for_the_app(self):
        self.assertEqual(ff.LOCK_WAIT, ff.wait_s())
        for k, v in (("STUDIO_JOB", "j-1"), ("STUDIO_GPU_WHO", "app")):
            with mock.patch.dict(os.environ, {k: v}):
                self.assertEqual(float("inf"), ff.wait_s())

    def test_a_long_run_gives_way_and_goes_on(self):
        seen, kid = [], []

        def work(tick):
            seen.append("turn")
            if len(seen) > 1:
                return "end"
            kid.append(self.child("short"))
            self.until(ff.waiting)
            for _ in range(200):
                time.sleep(.05)
                tick()
            self.fail("it never gave way")
        with mock.patch.object(ff, "YIELD_S", 0):
            self.assertEqual("end", views.turns("long", work, lambda *_: seen.append(self.out.exists())))
        self.assertEqual("short\n", self.out.read_text())
        self.assertEqual(2, seen.count("turn"))

    def test_nobody_waits_nobody_stops(self):
        with mock.patch.object(ff, "YIELD_S", -10):
            self.assertEqual(1, views.turns("long", lambda tick: (time.sleep(2.1), tick(), 1)[2]))

    def test_a_step_of_the_holder_does_not_wait(self):
        p = ff.lock("mine")
        self.assertEqual(3, views.turns("mine", lambda tick: 3))
        self.assertTrue(p.exists(), "the lock of the outer step stays")
        ff.unlock(p)

    def test_six_at_once_one_at_a_time(self):
        code = CHILD.replace("time.sleep(float(sys.argv[4]))",
                             "g = sys.argv[3] + '.in'; import os; os.mkdir(g); time.sleep(.05); os.rmdir(g)")       # mkdir fails when another is inside
        env = {k: v for k, v in os.environ.items() if k != ff.HOLDER}
        kids = [subprocess.Popen([sys.executable, "-c", code, str(ROOT / "tools" / "fframes"), f"k{i}", str(self.out), "0"], env=env) for i in range(6)]
        self.assertEqual([0] * 6, [k.wait(40) for k in kids])
        self.assertEqual({f"k{i}" for i in range(6)}, set(self.out.read_text().split()))

    def test_a_dead_lock_is_taken_by_one(self):
        """The hole of 2026-12-28: a lock not written yet looked dead, and two that found a dead lock removed each other's."""
        self.win.mkdir(parents=True)
        for n in range(40):
            if n % 2:
                (self.win / "lock").write_text(json.dumps({"film": "gone", "token": "x", "pid": 999999999, "space": ff._space()}))
            gate, got = threading.Barrier(8), []

            def go(i):
                gate.wait()
                if ff._take(self.win / "lock", "f", f"t{i}"):
                    got.append(i)
            ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
            [t.start() for t in ts], [t.join() for t in ts]
            self.assertLessEqual(len(got), 1)
            if not got:
                self.assertTrue(ff._take(self.win / "lock", "f", "t"))
            (self.win / "lock").unlink()
        self.assertEqual([], [x.name for x in self.win.glob("lock*")])


if __name__ == "__main__":
    unittest.main()
