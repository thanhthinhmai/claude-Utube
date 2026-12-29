"""Draws one request of a job (specs/087), started by blender/draws.py outside the sandbox: python drawrun.py <id> <worker pid>.

It takes from the job's film only data: scene.json and the SVG of the cards (stage), numbers (plates), and the set scripts,
which must pass safeset.py. The kit it runs is the studio's own, never the copy a job can write to."""
import ctypes
import json
import os
import re
import shutil
import signal
import stat
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in ("studio", "remotion", "fframes", ""):
    sys.path.insert(0, str(HERE.parent / p))
from blender import config, draws, safeset, views  # noqa: E402
from blender.config import BlenderError  # noqa: E402

import film as F  # noqa: E402

MAX_FILE = 64 * 1024 * 1024
CARD = re.compile(r"pics/[A-Za-z0-9_-]{1,60}\.png")
NAME = re.compile(r"[\w.~ -]{1,80}")
MAX_SHEETS, MAX_CARDS = 20000, 6 * 1024 ** 3                     # of one scene; bytes of card drawings of one request
BUILD_S, PICTURE_S = 600, 900                                   # a job's set gets this long to its first picture, then for each


def _stopped(*_):
    raise SystemExit(143)


def _read(base: Path, rel: str) -> bytes:
    """A plain file below `base`: no link on the way, not huge."""
    p = base
    for part in Path(rel).parts:
        p = p / part
        if part == ".." or p.is_symlink():
            raise BlenderError("script", f"{rel} is not a plain file of this film")
    try:
        fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise BlenderError("script", f"{rel} is missing") from None
    with os.fdopen(fd, "rb") as f:
        st = os.fstat(fd)
        if os.path.realpath(f"/proc/self/fd/{fd}") != os.path.join(os.path.realpath(base), rel):      # a folder swapped for a link meanwhile
            raise BlenderError("script", f"{rel} is not a plain file of this film")
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_FILE:
            raise BlenderError("script", f"{rel} is not a plain file of this film")
        return f.read(MAX_FILE)


class Progress:
    """How far the request is within the job's whole run, written at most once a second."""
    def __init__(self, r: dict):
        self.rid, (self.items0, self.items, self.base, self.total) = r["id"], r["of"]
        self.t, self.lock, self.start = 0.0, threading.Lock(), None
        self.names = lambda f: f if f == r["film"] else "another film"      # whose it is stays with its owner

    def on(self, item: str, frame: int, done: int) -> None:
        """frame pictures and done items of this request are there."""
        with self.lock:
            now, frame = time.time(), self.base + frame
            if self.start is None:
                self.start = (now, frame)
            if now - self.t < 1:
                return
            self.t = now
            n = frame - self.start[1]
            left = round((now - self.start[0]) / n * max(0, self.total - frame)) if n >= 10 else None
            draws.update(self.rid, state="drawing", waiting=None, progress={
                "item": item, "frame": frame, "frames": self.total, "done": self.items0 + (done() if callable(done) else done), "total": self.items, "left_s": left})

    def wait(self, w: dict) -> None:
        with self.lock:
            self.start = None                               # the estimate starts again after a wait
            if time.time() - self.t >= 1:
                self.t = time.time()
                draws.update(self.rid, waiting={**w, "film": self.names(w.get("film"))})


def scripts(film: Path, items: list, run: Path) -> Path:
    """A folder named like the film with only the sets asked for, each checked before any program opens. What is drawn is
    this copy: the job cannot change it under us."""
    own = run / "src" / film.name
    shutil.rmtree(run / "src", ignore_errors=True)
    (own / "blender" / "sets").mkdir(parents=True)
    for name in sorted({x["place"] for x in items}):
        src = _read(film, f"blender/sets/{name}.py").decode("utf-8", "replace")
        safeset.check(src, name)
        (own / "blender" / "sets" / f"{name}.py").write_text(src, encoding="utf-8")
    return own


def _n(v) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not abs(v) < 1e6:       # NaN and infinity too
        raise ValueError("not a number")
    return v


def _ns(v, n: int = 3) -> list:
    if not isinstance(v, list) or len(v) != n:
        raise ValueError(f"not {n} numbers")
    return [_n(q) for q in v]


def _word(v) -> str:
    if not isinstance(v, str) or not NAME.fullmatch(v):
        raise ValueError("not a name")
    return v


def _scene(raw: bytes, x: dict) -> dict:
    """scene.json of a job, written again from the fields Blender reads, for the frames asked for; BlenderError unless it is
    what `remotion stage` writes. A picture is one of the scene's own cards: Blender opens no other file (specs/087)."""
    try:
        sc = json.loads(raw)
        if sc["id"] != x["id"] or sc["sheet"] not in ([1920, 1080], [1080, 1920]) or len(sc["sheets"]) > MAX_SHEETS:
            raise ValueError("id or sheets")
        sheets = [[{"file": c["file"], **{k: c[k] for k in "xywh"}} for c in sh] for sh in sc["sheets"]]
        own = {c["file"] for sh in sheets for c in sh}
        if not all(isinstance(f, str) and CARD.fullmatch(f) for f in own) \
                or not all(type(c[k]) is int and 0 <= c[k] <= 4096 for sh in sheets for c in sh for k in "xywh"):
            raise ValueError("cards")

        def pic(p):
            if p["file"] not in own:
                raise ValueError("a picture that is no card of this scene")
            return {"file": p["file"], "region": _ns(p["region"], 4)}

        def card(c):
            if len(c["feet"]) > 40:
                raise ValueError("feet")
            return {"name": _word(c["name"]), "pos": _ns(c["pos"]), "push": _n(c["push"]),
                    "feet": [{"at": _ns(f["at"]), "sc": _n(f["sc"])} for f in c["feet"]],
                    **{k: pic(c[k]) for k in ("pic", "shade") if c.get(k)}}

        def one(r):
            c = r["cam"]
            if len(r["cards"]) > 400:
                raise ValueError("cards")
            return {"i": r["i"], "t": _n(r["t"]),
                    "cam": {"pos": _ns(c["pos"]), "look": _ns(c["look"]), "lens": _n(c["lens"]), "fstop": _n(c["fstop"]),
                            "focus": None if c["focus"] is None else _n(c["focus"])},
                    "props": {_word(k): {"at": _ns(p["at"]), "tip": _n(p["tip"]), "turn": _n(p["turn"])} for k, p in r["props"].items() if p},
                    "cards": [card(c) for c in r["cards"]]}
        want = set(x["frames"])
        rows = [one(r) for r in sc["rows"] if r["i"] in want]
        if len(rows) != len(want):
            raise ValueError("frames")
        return {"id": sc["id"], "U": _n(sc["U"]), "sheet": sc["sheet"], "sheets": sheets, "rows": rows}
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError) as e:
        raise BlenderError("script", f"{x['id']}: its scene.json is not what `remotion stage` writes ({type(e).__name__}: {str(e)[:80]})") from None


def stage(s: dict, r: dict, film: Path, run: Path) -> None:
    import stageshots as S
    own, batch = scripts(film, r["items"], run), []
    doc = {"dir": own}
    left_of = {}
    for x in r["items"]:
        out, mark = run / "out" / x["id"], f"{x['key']} {r['quality']}"
        if not (out / "key.txt").is_file() or (out / "key.txt").read_text() != mark:      # other inputs: nothing to go on from
            shutil.rmtree(out, ignore_errors=True)
            out.mkdir(parents=True)
            (out / "key.txt").write_text(mark)
        left_of[x["id"]] = [t for t in x["frames"] if not (out / f"{t:04d}.png").is_file()]
    S._space(run, None, sum(map(len, left_of.values())), r["quality"])
    room = MAX_CARDS
    for x in r["items"]:
        base = f"out/.draw/scenes/{x['id']}"
        sc = _scene(_read(film, f"{base}/scene.json"), x)
        here = run / "scenes" / x["id"]
        shutil.rmtree(here, ignore_errors=True)
        (here / "sheets").mkdir(parents=True)
        (here / "scene.json").write_text(json.dumps(sc), encoding="utf-8")
        for i in range(len(sc["sheets"])):
            svg = _read(film, f"{base}/sheets/{i}.svg")
            room -= len(svg)
            if room < 0:
                raise BlenderError("no_space", f"{x['id']}: the card drawings of this request are larger than {MAX_CARDS >> 30} GB")
            (here / "sheets" / f"{i}.svg").write_bytes(svg)
        batch.append(({"shot": x["id"], "place": x["place"], "variant": x["variant"], "at": S.place(doc, x["place"], x["variant"])}, sc, left_of[x["id"]]))
    pr, total = Progress(r), sum(len(x["frames"]) for x in r["items"])
    todo = sum(len(left) for _, _, left in batch)
    batch = [x for x in batch if x[2]]
    drawn, times = total - todo, {}

    def whole():                                            # two Blenders draw parts of the same scenes: the files tell what is done
        return sum(len(list((run / "out" / x["id"]).glob("[0-9][0-9][0-9][0-9].png"))) >= len(x["frames"]) for x in r["items"])
    if batch:
        pr.on(batch[0][0]["shot"], drawn, whole)
        S.draw_set(s, doc, run, [(row, left) for row, _, left in batch], r["quality"], _say, r["size"],
                   lambda p: pr.on(p["shot"], drawn + p["frame"], whole), pr.wait, r.get("samples") or 32,
                   {row["shot"]: sc for row, sc, _ in batch}, times)
    (run / "times.json").write_text(json.dumps(times), encoding="utf-8")
    for x in r["items"]:
        if any(not (run / "out" / x["id"] / f"{t:04d}.png").is_file() for t in x["frames"]):
            raise BlenderError("script", f"{x['id']}: Blender did not write all its pictures")


def plates(s: dict, r: dict, film: Path, run: Path) -> None:
    own, pr = scripts(film, r["items"], run), Progress(r)
    order = [x["id"] for x in r["items"]]
    views._blender(s, {"dir": own}, [{**x, "set": x["place"]} for x in r["items"]],
                   lambda p: pr.on(p["shot"], p["frame"], order.index(p["shot"])), run=run, size=r["size"], say=_say, on_wait=pr.wait)


def probe(s: dict, r: dict, film: Path, run: Path) -> None:
    """A look at sets before their scenes (specs/089): small pictures and rays, read by the job (remotion/setprobe.py)."""
    import setprobe
    import stageshots as S
    own, pr = scripts(film, r["items"], run), Progress(r)
    order, items = [x["id"] for x in r["items"]], []
    for x in r["items"]:
        at = S.place({"dir": own}, x["place"], x["variant"])
        items.append({**x, "light": at["light"], "script": at["script"], "cams": x["data"]["cams"]})
    setprobe.draw(s, film.name, run, items, r["size"], _say, lambda p: pr.on(p["shot"], p["frame"], order.index(p["shot"])), pr.wait)


def _say(m) -> None:
    print(m, flush=True)


def main(rid: str, parent: int) -> int:
    signal.signal(signal.SIGTERM, _stopped)
    ctypes.CDLL(None).prctl(1, signal.SIGTERM)              # the worker is gone: so are we
    if os.getppid() != parent:
        return 1
    r = draws.get(rid)
    try:
        s = config.settings()
        config.check(s)
        s.update(buildTimeoutSec=BUILD_S, shotTimeoutSec=min(s["shotTimeoutSec"], PICTURE_S))
        film = draws.film_dir(r["job"], r["film"])
        run = draws.run_dir(s, r)
        run.mkdir(parents=True, exist_ok=True)
        draws.mark(s, r)
        {"stage": stage, "plates": plates, "probe": probe}[r["kind"]](s, r, film, run)
        draws.update(rid, state="done", waiting=None, run=str(run))
        return 0
    except BlenderError as e:
        item = next((x["id"] for x in r["items"] if e.message.startswith(x["id"] + ":")), None)
        said = draws.SAY.get(e.code, e.message)             # those name the owner's folders
        draws.fail(rid, e.code, said[len(item) + 2:] if item and said is e.message else said, item)
    except F.RmError as e:
        code = "no_space" if " GB free" in e.message else "no_gpu" if e.code == "software" else "check"
        draws.fail(rid, code, e.message)
    except Exception as e:                                  # noqa: BLE001 — said on the job's page, the trace in the log
        import traceback
        traceback.print_exc()
        draws.fail(rid, "check", f"the drawing failed ({type(e).__name__}); the studio's log has the rest")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], int(sys.argv[2])))
