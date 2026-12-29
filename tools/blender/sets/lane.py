"""stage.py while the figures' cards are still being drawn beside it (specs/089): each scene waits for its READY mark.

stage.py itself stays as it is, to the byte: every picture of every film remembers what it was drawn with, and that file is
part of it (stageshots.look_key)."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import entry  # noqa: E402
import stage  # noqa: E402

EVERY_S, GIVE_UP_S = 10, 1800


def ready(path, sleep=time.sleep):
    """Wait until the cards of the scene of this scene.json are there; a line now and then says that we are alive."""
    mark, name = os.path.join(os.path.dirname(path), "READY"), os.path.basename(os.path.dirname(path))
    t0 = told = time.time()
    while not os.path.isfile(mark):
        now = time.time()
        if now - t0 > GIVE_UP_S:
            entry.fail("timeout", f"{name}: the cards of its figures did not come in {GIVE_UP_S // 60} minutes")
        if now - told >= EVERY_S:
            told = now
            entry.log(f"wait {name}")
        sleep(.2)
    if time.time() - t0 >= .2:
        entry.log(f"waited {name} {time.time() - t0:.1f} s")


def _open(path, *a, **k):
    if os.path.basename(str(path)) == "scene.json":
        ready(str(path))
    return open(path, *a, **k)


if __name__ == "__main__":
    stage.open = _open
    stage.main()
