"""The stage scenes of a Remotion film (specs/086, contracts/stage.md): episode/stage/S12.tsx (flat figures, camera, what is
held) + blender/sets/<place>.py → one picture per tick in public/plates/stage/ and the view `stage_S12` of episode/plates.ts.

Three steps, only for what changed: Node solves every frame (svg/stage.ts → scene.json) and the checks read it; fframes draws
the figures' cards; Blender (EEVEE, GPU) stands them in the set. (tools/remotion/stage.py is another thing: the .rm folder.)

public/plates/stage/index.json  {"scenes": {"S12": {"own", "set", "kit", "key", "look", "first", "pics": {tick: {"h", "q", "sha"}}}}, "prev": []}
  own, set, kit   what the scene is made of (cheap: read without Node); own or set changed → the film's pictures are old
  key             what its pictures show, a hash of every frame's data; it names the folder, so a draft and the full pictures
                  of the same scene read the same in plates.ts and an approval holds
  h, look         one frame's data, and what all frames share: a frame whose h and look are unchanged is kept"""
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "fframes"))

import film as F  # noqa: E402
import plates  # noqa: E402
import stage as rmstage  # noqa: E402
from blender import config, drawclient, local, safeset, views  # noqa: E402
from blender.config import BlenderError  # noqa: E402

SVG = HERE / "svg"
KIT = F.KIT / "stage"
BLENDER_KIT = ("stage.py", "entry.py", "diorama.py")
LITERALS = {"PROPS": {}, "SURFACES": {}, "SPOTS": {}, "LIGHT": {}}
TWO_FROM = 60                                                 # frames of one place from which a second Blender pays its start
QUALITY = {"draft": {"percent": 50, "samples": 8}, "full": {"percent": 100, "samples": 32}}
SAMPLES = (16, 32)                                            # of a full picture: film.json "samples"; a film without it keeps 32
PILOT_S = 90                                                   # specs/089: a longer film shows its first part before the rest is drawn
RUNS_KEPT = 50                                                # of out/stage/timing.json
WORKERS = 6
TAKE_S = 2                                                     # between two looks for scenes that are drawn
BATCH = 700                                                    # specs/089: places are drawn together up to about so many frames
_FROM = re.compile(r"""from\s+['"]\./(S[0-9]{1,3}[a-z]?)['"]""")
_KEYWORD = {"place": re.compile(r"""\bplace:\s*['"]([^'"]+)['"]"""), "variant": re.compile(r"""\bvariant:\s*['"]([^'"]+)['"]""")}


def folder(doc: dict) -> Path:
    return doc["dir"] / "episode" / "stage"


def files(doc: dict) -> dict:
    """{shot: its scene file}."""
    d = folder(doc)
    return {p.stem: p for p in sorted(d.glob("S*.ts*")) if re.fullmatch(r"S[0-9]{1,3}[a-z]?", p.stem) and p.suffix in (".ts", ".tsx")} if d.is_dir() else {}


def uses(doc: dict) -> bool:
    return bool(files(doc))


def vid(shot: str) -> str:
    return f"stage/{shot}"


def shot_of(view: dict):
    """The shot a view of plates.ts is the stage scene of; None for a background of specs/085."""
    return view["id"][6:] if view["id"].startswith("stage/") else None


def samples(doc: dict) -> int:
    """How finely a full picture is drawn (specs/089): 16 for new films, 32 for those made before."""
    try:
        n = json.loads((doc["dir"] / "film.json").read_text(encoding="utf-8")).get("samples", 32)
    except (OSError, ValueError, AttributeError):
        return 32
    if type(n) is not int or n not in SAMPLES:
        raise views.bad(f"film.json: samples is 16 or 32, not {n!r}")
    return n


def command(doc: dict, shots=()) -> str:
    return f"sh bin/studio remotion stage {doc['dir'].name}" + (f" {','.join(shots)}" if shots else "")


def _sha(*parts) -> str:
    h = hashlib.sha256()
    for p in parts:
        h.update((p if isinstance(p, bytes) else str(p).encode()) + b"\0")
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- the place, read without Blender
def is_stage_set(src: str) -> bool:
    """A set script without views() that says at least one of PROPS, SURFACES, SPOTS, LIGHT: only stage scenes use it."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    names = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    return bool(names & set(LITERALS)) and not any(isinstance(n, ast.FunctionDef) and n.name == "views" for n in tree.body)


def place(doc: dict, name: str, variant=None) -> dict:
    """What a set script declares: {"id", "props", "surfaces", "spots", "light", "script"}."""
    p = views.sets_dir(doc["dir"]) / f"{name}.py"
    if not p.is_file():
        there = sorted(x.stem for x in views.sets_dir(doc["dir"]).glob("*.py"))
        raise views.bad(f"no place {name!r}: write blender/sets/{name}.py with build(k, variant) (there: {', '.join(there) or 'none'})")
    src, out = p.read_text(encoding="utf-8"), {k: dict(v) for k, v in LITERALS.items()}
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        raise F.RmError("check", f"blender/sets/{p.name} line {e.lineno}: {e.msg}") from None
    if any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in ast.walk(tree)):
        raise views.bad(f"blender/sets/{p.name}: no import in a set script; use k.math and k.rng(seed)")
    if not any(isinstance(n, ast.FunctionDef) and n.name == "build" for n in tree.body):
        raise views.bad(f"blender/sets/{p.name} has no build(k, variant)")
    for n in tree.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in out:
            try:
                out[n.targets[0].id] = ast.literal_eval(n.value)
            except ValueError:
                raise views.bad(f"blender/sets/{p.name}: {n.targets[0].id} must be plain numbers and names (it is read without Blender)") from None
    light = out["LIGHT"]
    if variant and isinstance(light.get(variant), dict):
        light = light[variant]
    elif light and all(isinstance(v, dict) for v in light.values()):
        light = next(iter(light.values()))
    for s, v in out["SURFACES"].items():
        if not isinstance(v, dict) or not {"z", "x", "y"} <= set(v):
            raise views.bad(f"blender/sets/{p.name}: SURFACES[{s!r}] needs z, x (from, to) and y (from, to)")
    return {"id": name, "props": out["PROPS"], "surfaces": out["SURFACES"], "spots": out["SPOTS"], "light": light, "script": src}


# ---------------------------------------------------------------- the scene's clock and words
def words(doc: dict, shot: str) -> list:
    """The words spoken in a shot on its scene's clock: [{"w", "a", "b"}] in seconds."""
    p = doc["dir"] / "episode" / "words.json"
    try:
        rows = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    fps, out = doc["fps"], []
    for s in doc["timeline"]["segments"]:
        n = s["b"] - s["a"]
        if s["shot"] != shot or s["t1"] - s["t0"] != n:            # a clock that stands or runs back speaks no words
            continue
        for x in rows if isinstance(rows, list) else []:
            w, a = x.get("w", x.get("word")), x.get("s", x.get("start"))
            if w is None or a is None or not s["a"] <= float(a) * fps < s["b"]:
                continue
            b = float(x.get("e", x.get("end", float(a) + .3)))
            t = lambda sec: round((sec * fps - s["a"] + s["t0"]) / fps, 4)  # noqa: E731, B023
            out.append({"w": str(w).strip(), "a": t(float(a)), "b": t(min(b, s["b"] / fps)), **({"who": x["who"]} if x.get("who") else {})})
    return sorted(out, key=lambda x: x["a"])


def rows(doc: dict, wanted=()) -> list:
    """[{"shot", "file", "first", "last", "words", "place", "variant", "own", "set"}] of the film's scenes, without Node."""
    have, d = files(doc), folder(doc)
    want = [s for w in wanted for s in w.split(",") if s]
    miss = [s for s in want if s not in have]
    if miss:
        raise views.bad(f"no scene {', '.join(miss)} (there: {', '.join(have) or 'none; write episode/stage/S1.tsx'})")
    if have and not (d / "cast.ts").is_file():
        raise views.bad("no episode/stage/cast.ts: it exports CAST, the people of the film")
    shared = [p for p in sorted(d.iterdir()) if p.is_file() and p.suffix in (".ts", ".tsx") and p.stem not in have]
    common = _sha(*(x for p in shared for x in (p.name, p.read_bytes())))
    size, out = views.frame_size(doc), []
    for shot, p in have.items():
        if want and shot not in want:
            continue
        first, last = views.clock(doc, shot)
        if first < 0:
            raise views.bad(f"{shot}: the clock of a stage scene starts at 0 or later (it is {first} in timeline.json)")
        if last - first > 60 * doc["fps"]:
            raise views.bad(f"{shot}: a stage scene has at most 60 seconds")
        src, seen, todo = "", set(), [shot]
        while todo:                                                # a scene may take a part of another one
            s = todo.pop()
            if s in have and s not in seen:
                seen.add(s)
                text = have[s].read_text(encoding="utf-8")
                src += f"== {s}\n{text}"
                todo += _FROM.findall(text)
        code = F._COMMENTS.sub("", p.read_text(encoding="utf-8"))
        got = {k: (r.search(code) or [None, None])[1] for k, r in _KEYWORD.items()}
        if not got["place"]:
            raise views.bad(f"{shot}: say the place in words, place: 'kitchen' (blender/sets/kitchen.py)")
        ws = words(doc, shot)
        sp = views.sets_dir(doc["dir"]) / f"{got['place']}.py"
        out.append({"shot": shot, "file": p, "first": first, "last": last, "words": ws, **got,
                    "own": _sha(src, common, first, last, json.dumps(ws, ensure_ascii=False), size, doc["fps"]),
                    "set": _sha(sp.read_bytes()) if sp.is_file() else ""})
    return out


def kit_key(doc: dict = None) -> str:
    """The studio's part of a scene: a new kit solves the scenes again (often to the same frames)."""
    fs = sorted(p for p in KIT.iterdir() if p.suffix in (".ts", ".tsx"))
    if doc is not None and F.uses_stage2(doc):
        fs += sorted(p for p in F.STAGE2_KIT.iterdir() if p.suffix in (".ts", ".tsx"))
    return _sha(*(p.read_bytes() for p in (*fs, SVG / "stage.ts", SVG / "stagebuild.mjs")))


def look_key(row: dict, version: str, size: list, light: dict, fine: int = 32) -> str:
    """What every picture of a scene shares: the set, the kit in Blender, Blender itself, the size, how finely it is drawn (32
    is left out: the pictures made before specs/089 stay good)."""
    return _sha(row["set"], row["variant"], json.dumps(light, sort_keys=True), size, version, *((views.KIT / n).read_bytes() for n in BLENDER_KIT),
                *([] if fine == 32 else [f"samples {fine}"]))


# ---------------------------------------------------------------- the record of what is drawn
def index_path(doc: dict) -> Path:
    return doc["dir"] / "public" / "plates" / "stage" / "index.json"


def index(doc: dict) -> dict:
    try:
        x = json.loads(index_path(doc).read_text(encoding="utf-8"))
        return x if isinstance(x.get("scenes"), dict) else {"scenes": {}, "prev": []}
    except (OSError, ValueError, AttributeError):
        return {"scenes": {}, "prev": []}


def pics_dir(doc: dict, shot: str, key: str) -> Path:
    return index_path(doc).parent / f"{shot}-{key[:8]}"


def picture(first: int, tick: int) -> str:
    return f"{tick - first:04d}.jpg"


def stale(doc: dict, shot: str, row: dict = None):
    """Why the pictures of a scene no longer show its code, None when they do. Reads files only: neither Node nor Blender."""
    was = index(doc)["scenes"].get(shot)
    if not was:
        return "it was never drawn"
    row = row or rows(doc, [shot])[0]
    if was["own"] != row["own"]:
        return "its scene, its words or its length changed"
    if row["set"] and was["set"] != row["set"]:                    # a film opened where its sets are not: the pictures count
        return f"its place {row['place']} changed"
    return None


def lacks(doc: dict, shot: str, ticks, quality: str = "draft") -> list:
    """The ticks of a scene that have no picture (at least of this quality)."""
    was = index(doc)["scenes"].get(shot)
    if not was:
        return sorted(ticks)
    d = pics_dir(doc, shot, was["key"])
    ok = lambda t: (p := was["pics"].get(str(t))) and (quality == "draft" or p["q"] == "full") and (d / picture(was["first"], t)).is_file()  # noqa: E731
    return [t for t in sorted(ticks) if not ok(t)]


# ---------------------------------------------------------------- step 1: Node
def solve(doc: dict, todo: list, out: Path, draw: dict = None, say=print) -> dict:
    """Run the scenes in Node; {shot: its line}. draw: {shot: [tick]} also writes the SVG of those frames' cards."""
    rm = rmstage.build(doc["dir"], doc["slug"])
    prog = rm / ".stage" / "stage.cjs"
    prog.parent.mkdir(exist_ok=True)
    r = subprocess.run(["node", str(SVG / "stagebuild.mjs"), str(rm), str(prog), doc["slug"]], capture_output=True, text=True)
    got = _json_lines(r.stdout)
    if r.returncode or not prog.is_file():
        raise F.RmError("check", "the stage scenes do not compile: " + (got[-1].get("error") if got else r.stderr.strip()[-600:]))
    req = {"size": views.frame_size(doc), "workers": min(WORKERS, os.cpu_count() or 2), "scenes": [
        {"id": x["shot"], "frames": x["last"] + 1, "fps": doc["fps"], "words": x["words"], "out": str(out / x["shot"]),
         "place": {k: v for k, v in x["at"].items() if k != "script"}, "draw": None if draw is None else draw.get(x["shot"], [])} for x in todo]}
    out.mkdir(parents=True, exist_ok=True)
    rq = out / "request.json"
    rq.write_text(json.dumps(req, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["node", str(prog), str(rq)], capture_output=True, text=True)
    got = {x.get("id"): x for x in _json_lines(r.stdout)}
    bad = [x for x in got.values() if x.get("error")]
    if bad or r.returncode or any(x["shot"] not in got for x in todo):
        raise F.RmError("check", "\n  ".join(["a scene cannot be solved:"] + [
            f"{x.get('id')}" + (f" at {x['frame'] / doc['fps']:.2f} s (frame {x['frame']})" if x.get("frame") is not None else "") + f": {x['error']}"
            for x in bad] or ["Node stopped: " + r.stderr.strip()[-600:]]))
    return got


def _json_lines(text: str) -> list:
    return [json.loads(x) for x in text.splitlines() if x.startswith("{")]


def scene(out: Path, shot: str) -> dict:
    return json.loads((out / shot / "scene.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- step 2 and 3: the cards, the set
def draw_cards(work: Path, got: list, say=print, film: str = "stage", on_wait=None) -> int:
    """got: [scene.json]; the card pictures of these scenes into <work>/scenes/<shot>/pics/, one run of fframes."""
    import ff
    import layers
    sheets = [(work / "scenes" / s["id"] / "sheets" / f"{i}.svg",
               [(work / "scenes" / s["id"] / c["file"], c["x"], c["y"], c["w"], c["h"]) for c in sh]) for s in got for i, sh in enumerate(s["sheets"])]
    try:
        lock = ff.lock(film, wait=ff.wait_s(), say=say, on_wait=on_wait)
        try:
            return layers.draw(sheets, got[0]["sheet"] if got else [1920, 1080], WORKERS)
        finally:
            if lock:
                ff.unlock(lock)
    except ff.FFError as e:
        raise F.RmError("software" if e.code == "software" else "deps" if e.code in ("deps", "missing") else "check", e.message) from None


def _lanes(batch: list, n: int) -> list:
    """The frames of a batch in n runs of about the same length, in order; a scene may go on in the next run."""
    total, out, k = sum(len(t) for _, t in batch), [[] for _ in range(n)], 0
    for r, ticks in batch:
        while ticks:
            lane = k * n // total
            take = min(len(ticks), -(-(lane + 1) * total // n) - k)
            out[lane].append((r, ticks[:take]))
            ticks, k = ticks[take:], k + take
    return out


def _order(lanes: list) -> list:
    """S1 S4 S2 S5 S3: the scenes in the order the Blenders need them."""
    turn = [[r["shot"] for r, _ in part] for part in lanes]
    return list(dict.fromkeys(x[i] for i in range(max(map(len, turn))) for x in turn if i < len(x)))


class _Running(list):
    """The Blenders of one batch. stop() ends them all, and one that starts later (its lane was still copying files) at once."""
    def __init__(self):
        super().__init__()
        self.stopped, self.lock = False, threading.Lock()

    def append(self, x):
        with self.lock:
            super().append(x)
            late = self.stopped
        if late:
            views.local._kill(x)

    def stop(self):
        with self.lock:
            self.stopped, now = True, list(self)
        for x in now:
            views.local._kill(x)


def _mark(work: Path, shot: str) -> Path:
    """There when all cards of a scene are drawn: sets/lane.py waits for it."""
    return work / "scenes" / shot / "READY"


class _Cards:
    """The cards of the scenes that still lack them, drawn a few scenes at a time in the order the Blenders come to them. Beside
    the Blenders in a thread of its own (start … join), or all before them (run). One failure ends both sides; the first is told."""
    def __init__(self, work, order, cards, say, film, times, then=None):
        self.then = then                                           # → the scene.jsons of the next batch, drawn when these are done and Blender is not
        self.work, self.say, self.film, self.times = work, say, film, times
        self.left = [cards[x] for x in order if not _mark(work, x).is_file()]
        self.stop, self.error, self.on_error, self.t = threading.Event(), None, None, None

    def run(self, first: int = 0) -> None:
        """first: so many scenes in the first run of fframes, then twice as many in each (0: all at once)."""
        n = first or len(self.left)
        while self.left and not self.stop.is_set():
            now, t0 = self.left[:n], time.time()
            draw_cards(self.work, now, self.say, self.film)
            self.times["cards_s"] = self.times.get("cards_s", 0) + time.time() - t0
            for sc in now:
                _mark(self.work, sc["id"]).touch()
            self.left, n = self.left[n:], 2 * first or n

    def _ahead(self, first: int) -> None:
        """The next batch starts with cards at hand. Whatever fails here is done again, and told, when its turn comes."""
        try:
            left = [sc for sc in self.then() if not _mark(self.work, sc["id"]).is_file()]
            while left and not self.stop.is_set():
                self.left, left = left[:first], left[first:]
                self.run()
        except Exception:  # noqa: BLE001
            pass

    def start(self, first: int, on_error) -> None:
        def go():
            try:
                self.run(first)
                if self.then and not self.stop.is_set():
                    self._ahead(first)
            except BaseException as e:  # noqa: BLE001 — told by the thread that waits
                if not self.stop.is_set():
                    self.error = e
                    on_error()
        self.t = threading.Thread(target=go, daemon=True)
        self.t.start()

    def join(self) -> None:
        """After the Blenders: the run of fframes that is on is let finish, no other one starts."""
        self.stop.set()
        if self.t:
            self.t.join()


def draw_set(s: dict, doc: dict, work: Path, batch: list, quality: str, say=print, size: list = None, on=None, on_wait=None,
             fine: int = 32, cards: dict = None, times: dict = None, then=None) -> None:
    """batch: [(row, [tick])], the scenes of a place side by side → <work>/out/<shot>/NNNN.png. A long one is drawn by two Blenders at once: one
    alone leaves the GPU waiting most of the time (specs/086 research R10). on({"shot", "frame", "frames"}) after each picture.
    cards: {shot: scene.json}, the figures' cards are drawn here too, beside Blender when memory allows (specs/089).
    then() → the scene.jsons of the batch after this one, for its cards when there is time left.
    times: "cards_s", "blender_s", "load_s", "wait_s" are added to it."""
    whole, size, turn_no, times = sum(len(t) for _, t in batch), size or views.frame_size(doc), [0], {} if times is None else times

    def part(tick, alone):
        left = batch
        if turn_no[0]:                                             # after another film had its turn or a crash: what is still missing
            left = [(r, [t for t in ticks if not (work / "out" / r["shot"] / f"{t:04d}.png").is_file()]) for r, ticks in batch]
            left = [x for x in left if x[1]]
        turn_no[0] += 1
        if left:
            _draw_turn(s, work, left, {**QUALITY[quality], **({"samples": fine} if quality == "full" else {})}, say, size, whole, on, tick, alone,
                       doc["dir"].name, cards, times, then)
    views.turns(doc["dir"].name, lambda tick: views.once_more(lambda again: part(tick, again), say), say, on_wait)


def _draw_turn(s, work, batch, q, say, size, whole, tell, tick, alone=False, film="<film>", cards=None, times=None, then=None) -> None:
    n = sum(len(t) for _, t in batch)
    want = 2 if n >= TWO_FROM and not alone else 1
    fit = views.room(s, want)
    if fit < want:
        say("  little memory left in Windows: one Blender instead of two, slower")
    lanes, times = _lanes(batch, fit), {} if times is None else times
    on, procs = _progress(say, "Blender", len(lanes), whole - n, tell), _Running()
    figures = _Cards(work, _order(lanes), cards, say, film, times, then) if cards else None
    beside = bool(figures and figures.left and fit == want and not alone)
    if figures and not beside:                                     # no room for both, or something died: one after the other
        figures.run()

    def lane(i, part):
        run = work / f"run{i}"
        shutil.rmtree(run, ignore_errors=True)
        (run / "sets").mkdir(parents=True)
        (run / "scripts").mkdir()
        for k in (*BLENDER_KIT, "lane.py"):
            shutil.copyfile(views.KIT / k, run / "sets" / k)
        for r, _ in part:
            safeset.guard(r["at"]["script"], r["place"], film)
            (run / "scripts" / f"{r['place']}.py").write_text(r["at"]["script"], encoding="utf-8")
        (run / "request.json").write_text(json.dumps({"root": "..", "size": size, **q, "scenes": [
            {"id": r["shot"], "set": r["place"], "variant": r["variant"], "light": {k: v for k, v in r["at"]["light"].items() if k != "tint"}, "frames": ticks}
            for r, ticks in part]}), encoding="utf-8")

        def step(p):
            on(i, p)
            tick()
        views.launch(s, run, "lane.py" if beside else "stage.py", [{"id": r["shot"], "frames": len(t)} for r, t in part], progress=step, procs=procs)
    t0 = time.time()
    if beside:
        figures.start(len(lanes), procs.stop)
    try:
        with ThreadPoolExecutor(len(lanes)) as ex:
            todo = [ex.submit(lane, i, part) for i, part in enumerate(lanes)]
            try:
                for x in as_completed(todo):
                    x.result()
            except BaseException:                                  # one failed or the run was stopped: the other one stops too
                if beside:
                    figures.stop.set()
                procs.stop()
                raise
    except BaseException:
        if beside:
            figures.join()
            if figures.error:                                      # the Blenders were stopped for it
                raise figures.error from None
        raise
    finally:
        times["blender_s"] = times.get("blender_s", 0) + time.time() - t0
        for k, v in _said(work, len(lanes)).items():
            times[k] = times.get(k, 0) + v
    if beside:
        figures.join()


def _said(work: Path, lanes: int) -> dict:
    """Seconds one Blender spent building sets and waiting for cards, from the logs (of the slower one: they work side by side)."""
    out = {"load_s": 0.0, "wait_s": 0.0}
    for i in range(lanes):
        try:
            text = (work / f"run{i}" / "log.txt").read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for k, r in (("load_s", r"^set .* ([\d.]+) s$"), ("wait_s", r"^waited .* ([\d.]+) s$")):
            out[k] = max(out[k], sum(map(float, re.findall(r, text, re.M))))
    return out


def _progress(say, what, lanes, before=0, tell=None):
    t0, last, got = time.time(), [0], {}

    def on(i, p):
        got[i] = (p["frame"], p["frames"])
        a, n = sum(x for x, _ in got.values()), sum(x for _, x in got.values())
        if tell:
            tell({"shot": p["shot"], "frame": before + a, "frames": before + n})
        if len(got) == lanes and (a - last[0] >= 50 or a == n != last[0]):
            last[0] = a
            dt = time.time() - t0
            say(f"  {what} {p['shot']}: {before + a}/{before + n}, {dt:.0f} s, about {dt / a * (n - a):.0f} s left")
    return on


def _take(doc: dict, work: Path, row: dict, ticks: list, to: Path) -> dict:
    """Blender's PNGs of a scene as JPG of the film's size in `to`; {tick: sha}."""
    import cv2
    w, h = views.frame_size(doc)
    to.mkdir(parents=True, exist_ok=True)

    def one(t):
        im = cv2.imread(str(work / "out" / row["shot"] / f"{t:04d}.png"), cv2.IMREAD_COLOR)
        if im is None:
            raise F.RmError("check", f"{row['shot']}: Blender did not write frame {t}")
        if im.shape[:2] != (h, w):
            im = cv2.resize(im, (w, h), interpolation=cv2.INTER_CUBIC)
        ok, data = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        p = to / picture(row["first"], t)
        tmp = p.with_suffix(".tmp")
        tmp.write_bytes(data.tobytes())
        os.replace(tmp, p)                                         # a kept picture may be a hard link: never written in place
        return t, hashlib.sha256(data.tobytes()).hexdigest()[:16]
    with ThreadPoolExecutor(WORKERS) as ex:
        return dict(ex.map(one, ticks))


class _Taker:
    """_take while the Blenders draw: a scene whose pictures are all there is turned into JPG at once, into a folder beside the film's
    (what the film shows changes only in take(), after the drawing). A scene that failed here is told by take()."""
    def __init__(self, doc: dict, work: Path, g: list):
        self.doc, self.work, self.g, self.to = doc, work, g, out_dir(doc) / "new"
        self.done, self.stop = {}, threading.Event()
        shutil.rmtree(self.to, ignore_errors=True)
        self.t = threading.Thread(target=self._go, daemon=True)
        self.t.start()

    def _one(self, r: dict, need: list) -> None:
        self.done[r["shot"]] = _take(self.doc, self.work, r, need, self.to / r["shot"])

    def _go(self) -> None:
        left = [(r, need) for r, _, need in self.g]
        while left and not self.stop.wait(TAKE_S):
            for x in list(left):
                if self.stop.is_set():
                    return
                try:
                    have = set(os.listdir(self.work / "out" / x[0]["shot"]))
                    if all(f"{t:04d}.png" in have for t in x[1]):
                        left.remove(x)
                        self._one(*x)
                except Exception:  # noqa: BLE001 — take() does it again and tells
                    pass

    def end(self) -> None:
        self.stop.set()
        self.t.join()

    def take(self, r: dict, need: list) -> dict:
        """The scene's pictures into the film; {tick: sha}."""
        if r["shot"] not in self.done:
            self._one(r, need)
        to = pics_dir(self.doc, r["shot"], r["key"])
        to.mkdir(parents=True, exist_ok=True)
        for t in need:
            os.replace(self.to / r["shot"] / picture(r["first"], t), to / picture(r["first"], t))
        shutil.rmtree(self.to / r["shot"], ignore_errors=True)
        return self.done[r["shot"]]


def _batches(groups: list) -> list:
    """Places one after the other until a batch has BATCH frames: each Blender then opens once for several places and loads
    about half of them, and the figures of the next place are drawn while it still works on this one."""
    out, n = [], 0
    for g in groups:
        m = sum(len(need) for _, _, need in g)
        if out and n + m <= BATCH:
            out[-1], n = out[-1] + g, n + m
        else:
            out, n = out + [list(g)], m
    return out


def _names(rows: list) -> str:
    return ", ".join(dict.fromkeys(r["place"] + (f".{r['variant']}" if r["variant"] else "") for r in rows))


def _space(work: Path, doc: dict, frames: int, quality: str) -> None:
    """Both disks, before anything is drawn: the work folder keeps one batch at a time."""
    mb = 1.2 if quality == "draft" else 4
    for p, need in ((work, frames * mb + 600), (doc and doc["dir"], frames * 1.2 + 200)):
        if not p:                                                  # that disk is the other side's (specs/087)
            continue
        free = shutil.disk_usage(p).free / 1e6
        if free < need:
            raise F.RmError("check", f"{p}: {free / 1000:.1f} GB free, about {need / 1000:.1f} GB needed")


def _view(doc: dict, row: dict, sc: dict, key: str) -> dict:
    w, h = views.frame_size(doc)
    d, n = pics_dir(doc, row["shot"], key), row["last"] - row["first"] + 1
    rel = f"{doc['slug']}/{d.relative_to(doc['dir'] / 'public').as_posix()}"
    return {"id": vid(row["shot"]), "src": [f"{rel}/{i:04d}.jpg" for i in range(n)], "w": w, "h": h, "over": 1, "from": row["first"],
            "cams": [{"loc": r["cam"]["pos"], "R": r["cam"]["R"], "F": r["cam"]["lens"] / 36 * max(w, h)} for r in sc["rows"][row["first"]:]], "sha": key}


def draft_ticks(doc: dict, row: dict) -> list:
    """The ticks the Animatic and the Board show: five over the shot (first, quarter, middle, three quarters, last) and its key frame."""
    a, b, out = row["first"], row["last"], set()
    out |= {a + round((b - a) * q / 4) for q in range(5)}
    seg = next((s for s in doc["timeline"]["segments"] if s["shot"] == row["shot"]), None)
    info = next((x for x in doc["timeline"].get("shots") or [] if x.get("id") == row["shot"]), {})
    if seg and isinstance(info.get("key"), (int, float)):
        out.add(min(b, max(a, round(info["key"]))))
    return sorted(out)


# ---------------------------------------------------------------- the command
def _scenes(doc: dict, wanted) -> list:
    if F.uses_cam(doc):
        raise views.bad("this film uses the kit's 3D camera (withCam): stage scenes are not supported with it (specs/086)")
    rs = rows(doc, wanted)
    if not rs:
        raise views.bad(f"no scene yet: write films/{doc['dir'].name}/episode/stage/S1.tsx (contracts/stage.md of specs/086)")
    for r in rs:
        r["at"] = place(doc, r["place"], r["variant"])
    return rs


def out_dir(doc: dict) -> Path:
    return doc["dir"] / "out" / "stage"


def _timed(doc: dict, quality: str, fine: int, frames: int, shots: list, times: dict) -> str:
    """Keep what a run took (out/stage/timing.json) and say it. Cards and Blender work side by side: their sum may pass the total."""
    p, x = out_dir(doc) / "timing.json", {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "quality": quality, "samples": fine if quality == "full" else QUALITY["draft"]["samples"],
                                          "frames": frames, "scenes": shots, **{k: round(times.get(k, 0), 1) for k in ("total_s", "probe_s", "solve_s", "cards_s", "blender_s", "load_s", "wait_s", "take_s")}}
    p.parent.mkdir(parents=True, exist_ok=True)
    views._write_json(p, {"runs": [*timings(doc), x][-RUNS_KEPT:]})
    return (f"{frames} pictures, {x['total_s'] / max(1, frames):.2f} s each · figures {x['cards_s']:.0f} s, Blender {x['blender_s']:.0f} s "
            f"(sets {x['load_s']:.0f} s)")


def timings(doc: dict) -> list:
    try:
        x = json.loads((out_dir(doc) / "timing.json").read_text(encoding="utf-8"))["runs"]
        return x if isinstance(x, list) else []
    except (OSError, ValueError, KeyError, TypeError):
        return []


def check(doc: dict, wanted=(), say=print) -> dict:
    """Solve and check, nothing drawn: {"scenes", "issues"}."""
    import stagecheck
    rs = _scenes(doc, wanted)
    t0 = time.time()
    solve(doc, rs, out_dir(doc), None, say)
    issues = stagecheck.film(doc, rs, out_dir(doc))
    stagecheck.report(issues, say)
    if not wanted:
        _grammar(doc, rs, say)
    say(f"{'✗' if any(i['severity'] == 'block' and not i.get('excepted') for i in issues) else '✓'} {len(rs)} scenes checked in {time.time() - t0:.0f} s")
    return {"scenes": rs, "issues": issues}


def _grammar(doc: dict, rs: list, say) -> None:
    import stagegrammar
    stagegrammar.report(doc, {r["shot"]: scene(out_dir(doc), r["shot"]) for r in rs}, F.ROOT, say)


def status(doc: dict, wanted=(), say=print) -> None:
    idx = index(doc)["scenes"]
    for r in rows(doc, wanted):
        n, was = r["last"] - r["first"] + 1, idx.get(r["shot"])
        why, q = stale(doc, r["shot"], r), [p["q"] for p in (was or {"pics": {}})["pics"].values()]
        say(f"{r['shot']}  {r['place']}{'.' + r['variant'] if r['variant'] else ''}  {n} frames  "
            + (f"old: {why}" if why else f"{q.count('full')} full, {q.count('draft')} draft" + ("" if q.count("full") == n else f"; missing {n - len(q)}")))


def make(doc: dict, wanted=(), draft: bool = False, force: bool = False, say=print) -> list:
    """Draw what changed. Returns the shots drawn."""
    import stagecheck
    rs = _scenes(doc, wanted)
    return _with_blender(doc, lambda s, work, version: _make(doc, rs, wanted, s, work, version, views.frame_size(doc), kit_key(doc),
                                                             "draft" if draft else "full", force, say, stagecheck))


def probe(doc: dict, wanted=(), say=print) -> list:
    """Only look at the sets of these scenes (specs/089), nothing drawn; the faults."""
    import setprobe
    rs = _scenes(doc, wanted)
    solve(doc, rs, out_dir(doc), None, say)
    issues = _with_blender(doc, lambda s, work, version: setprobe.look(doc, rs, s, work, say))
    setprobe.report(issues, say)
    say(f"{'✗' if setprobe.blocking(issues) else '✓'} {len({(r['place'], r['variant']) for r in rs})} sets looked at")
    return issues


def _with_blender(doc: dict, work_on):
    """work_on(settings, work folder, Blender's version), one run of a film at a time; settings None in a job of the app: its core
    draws (specs/087)."""
    if drawclient.active():
        return work_on(None, doc["dir"] / "out" / ".draw", drawclient.version())
    s = config.settings()
    config.check(s)
    version = views.blender_version(s)
    work = local.work_root(s, doc["dir"]) / doc["dir"].name / "stage"
    work.mkdir(parents=True, exist_ok=True)
    lock = work / "lock"
    if lock.is_file() and views._alive(lock.read_text().strip()) and lock.read_text().strip() != str(os.getpid()):
        raise F.RmError("check", f"another remotion stage of this film is running (process {lock.read_text().strip()})")
    lock.write_text(str(os.getpid()))
    try:
        return work_on(s, work, version)
    finally:
        lock.unlink(missing_ok=True)


def _make(doc, rs, wanted, s, work, version, size, kit, quality, force, say, stagecheck) -> list:
    idx, have, fine, times = index(doc), plates.read(doc), samples(doc), {}
    for r in rs:
        r["look"] = look_key(r, version, size, r["at"]["light"], fine)
        r["ticks"] = draft_ticks(doc, r) if quality == "draft" else list(range(r["first"], r["last"] + 1))
        was = idx["scenes"].get(r["shot"])
        r["same"] = bool(was and not force and [was[k] for k in ("own", "set", "kit", "look")] == [r["own"], r["set"], kit, r["look"]]
                         and views.decl(vid(r["shot"])) in have and not lacks(doc, r["shot"], r["ticks"], quality))
    todo, everything = [r for r in rs if not r["same"]], files(doc)
    gone = [] if wanted else [k for k, v in have.items() if shot_of(v) and shot_of(v) not in everything]
    if not todo and not gone:
        say(f"✓ {len(rs)} scenes, nothing changed")
        return []
    t0 = time.time()
    if todo:
        if quality == "full":
            _pilot(doc, [r["shot"] for r in todo])
        solve(doc, rs, out_dir(doc), None, say)                    # all that were asked for: the checks look across the cuts
        issues = stagecheck.film(doc, rs, out_dir(doc))
        stagecheck.report(issues, say)
        block = [i for i in issues if i["severity"] == "block" and not i.get("excepted")]
        if block:
            raise F.RmError("check", f"{len(block)} faults in the scenes, nothing drawn")
        if not wanted:
            _grammar(doc, rs, say)
        times["solve_s"] = time.time() - t0
        say(f"  solved and checked in {time.time() - t0:.0f} s")
    before = _tops(have)
    plan = []
    for r in todo:
        sc = scene(out_dir(doc), r["shot"])
        r["key"], r["hash"] = _sha(sc["key"], r["look"]), sc["hashes"]
        was = idx["scenes"].get(r["shot"]) or {}
        old = pics_dir(doc, r["shot"], was["key"]) if was else None
        keep = {}
        for t in range(r["first"], r["last"] + 1):
            p = (was.get("pics") or {}).get(str(t))
            f = old / picture(was["first"], t) if old else None
            if not force and p and was["look"] == r["look"] and p["h"] == r["hash"][t] and f.is_file():
                keep[t] = (p, f)
        to = pics_dir(doc, r["shot"], r["key"])
        if to != old:
            shutil.rmtree(to, ignore_errors=True)
            to.mkdir(parents=True)
            for t, (_, f) in keep.items():
                _link(f, to / picture(r["first"], t))
        r["pics"] = {str(t): p for t, (p, _) in keep.items()}
        need = [t for t in r["ticks"] if t not in keep or (quality == "full" and keep[t][0]["q"] != "full")]
        plan.append((r, sc, need))
    total = sum(len(n) for _, _, n in plan)
    if todo:
        say(f"Blender {version}, {quality}: {len(todo)} of {len(rs)} scenes, {total} pictures to draw"
            + (f", {sum(len(r['ticks']) for r in todo) - total} kept" if total < sum(len(r["ticks"]) for r in todo) else ""))
    if total:
        import setprobe
        t1, issues = time.time(), setprobe.look(doc, [r for r, _, need in plan if need], s, work, say)
        setprobe.report(issues, say)
        if setprobe.blocking(issues):
            raise F.RmError("check", f"{len(setprobe.blocking(issues))} faults in the sets, nothing drawn")
        times["probe_s"] = time.time() - t1
    new = {k: v for k, v in have.items() if k not in gone}
    made = []
    for r, sc, need in [p for p in plan if not p[2]]:
        _record(doc, idx, new, r, sc, version, kit, before)
        made.append(r["shot"])
    groups = {}
    for p in plan:
        if p[2]:
            groups.setdefault((p[0]["place"], p[0]["variant"]), []).append(p)
    batches = _batches(list(groups.values()))
    if batches:
        _space(None if s is None else work, doc, max(sum(len(n) for _, _, n in g) for g in batches), quality)
    drawn = [sum(not p[2] for p in plan), 0]
    ready = {}

    def prepare(n: int) -> list:
        """[(row, ticks still to draw)] of a batch, its scenes solved in the work folder. Once, maybe ahead of its turn."""
        if n not in ready:
            batch, t = [], time.time()
            for r, _, need in batches[n]:                          # go on where a stopped run left: only with the same inputs
                mark, out = f"{r['key']} {quality}", work / "out" / r["shot"]
                if not (out / "key.txt").is_file() or (out / "key.txt").read_text() != mark:
                    shutil.rmtree(out, ignore_errors=True)
                    out.mkdir(parents=True)
                    (out / "key.txt").write_text(mark)
                shutil.rmtree(work / "scenes" / r["shot"], ignore_errors=True)
                batch.append((r, [t for t in need if not (out / f"{t:04d}.png").is_file()]))
            batch = [x for x in batch if x[1]]
            if batch:
                solve(doc, [r for r, _ in batch], work / "scenes", {r["shot"]: left for r, left in batch}, say)
            times["solve_s"] = times.get("solve_s", 0) + time.time() - t
            ready[n] = batch
        return ready[n]

    def ahead(n: int):
        def then():
            batch = prepare(n)
            return [scene(work / "scenes", x) for x in _order(_lanes(batch, 2))] if batch else []
        return then if n < len(batches) else None
    for n, g in enumerate(batches):
        if s is None:
            _far(doc, work, g, quality, fine, times, size, [drawn[0], len(plan), drawn[1], total], say, lambda r, sc: _record(doc, idx, new, r, sc, version, kit, before))
            made += [r["shot"] for r, _, _ in g]
            drawn = [drawn[0] + len(g), drawn[1] + sum(len(n) for _, _, n in g)]
            continue
        t1, batch = time.time(), prepare(n)
        run, taker = batch, _Taker(doc, work, g)
        try:
            if run:
                draw_set(s, doc, work, run, quality, say, fine=fine, cards={r["shot"]: scene(work / "scenes", r["shot"]) for r, _ in run}, times=times,
                         then=ahead(n + 1))
        finally:
            taker.end()
        t2 = time.time()
        for r, sc, need in g:
            shas = taker.take(r, need)
            r["pics"].update({str(t): {"h": r["hash"][t], "q": quality, "sha": x} for t, x in shas.items()})
            _record(doc, idx, new, r, sc, version, kit, before)
            made.append(r["shot"])
            for sub in ("out", "scenes"):
                shutil.rmtree(work / sub / r["shot"], ignore_errors=True)
        times["take_s"] = times.get("take_s", 0) + time.time() - t2
        if run:
            m = sum(len(x) for _, x in run)
            say(f"  {_names([r for r, _ in run])}: {m} pictures in {time.time() - t1:.0f} s ({(time.time() - t1) / m:.2f} s each)")
    if gone:
        for k in gone:
            idx["scenes"].pop(shot_of(have[k]), None)
        say(f"  removed: {', '.join(shot_of(have[k]) for k in gone)} (no scene file any more)")
        _write(doc, idx, new, before)
    _clean(doc, idx)
    times["total_s"] = time.time() - t0
    say(f"✓ {len(made)} scenes: {', '.join(made)} in {time.time() - t0:.0f} s" + (" · " + _timed(doc, quality, fine, total, made, times) if total else ""))
    return made


def _pilot(doc: dict, shots: list) -> None:
    """specs/089 US3: hours of drawing wait until the owner has approved the video of the first part. Drafts do not wait, nor do
    films out of the full workflow, of one part, or of 90 seconds at most. A first part edited after its approval is approved again first."""
    from filmcheck import board, boardparts, partvideo, workflow
    d = doc["dir"]
    if not workflow.is_workflow(d) or doc["timeline"]["total"] / doc["fps"] <= PILOT_S:
        return
    try:
        pp = boardparts.parts(d)
    except board.BoardError as e:
        raise F.RmError("check", e.message) from None
    if len(pp) < 2:
        return
    first, p = next(iter(pp.items()))
    later = [s for s in shots if s not in p["shots"]]
    if not later:
        return
    st = partvideo.state(d, first)
    if st == "approved":
        return
    mine = [s for s in p["shots"] if s in files(doc)]
    raise F.RmError("check", f"{', '.join(later[:8])}{' …' if len(later) > 8 else ''} wait: the owner approves the video of the first part "
                             f"({first}){', which changed since it was approved,' if st == 'stale' else ''} before the rest is drawn in full. Draw that part: {command(doc, mine) + ', then ' if mine else ''}"
                             f"sh bin/studio remotion part {d.name} {first}. Drafts of any scene do not wait: add --draft")


def left(doc: dict) -> dict:
    """What drawing in full really took so far and what is left: {"frames", "seconds", "per_frame", "left_frames", "left_s"}; None before
    any full run (specs/089 FR-011)."""
    runs = [x for x in timings(doc) if x.get("quality") == "full" and x.get("frames")]
    if not runs:
        return None
    n, sec, rest = sum(x["frames"] for x in runs), sum(x["total_s"] for x in runs), 0
    for r in rows(doc):
        ticks = range(r["first"], r["last"] + 1)
        rest += len(ticks) if stale(doc, r["shot"], r) else len(lacks(doc, r["shot"], ticks, "full"))
    return {"frames": n, "seconds": round(sec), "per_frame": round(sec / n, 3), "left_frames": rest, "left_s": round(rest * sec / n)}


def _far(doc, work, g, quality, fine, times, size, of, say, record) -> None:
    """The scenes of a batch in a job of the app: solved here, drawn by the app's core (specs/087), taken over here."""
    for r, _, _ in g:
        shutil.rmtree(work / "scenes" / r["shot"], ignore_errors=True)
    t0 = time.time()
    solve(doc, [r for r, _, _ in g], work / "scenes", {r["shot"]: need for r, _, need in g}, say)
    times["solve_s"] = times.get("solve_s", 0) + time.time() - t0
    t0, n = time.time(), sum(len(need) for _, _, need in g)
    rid, run = drawclient.draw(doc, "stage", [{"id": r["shot"], "place": r["place"], "variant": r["variant"], "key": r["key"], "frames": need}
                                              for r, _, need in g], size, quality, say, of, fine)
    say(f"  {_names([r for r, _, _ in g])}: {n} pictures in {time.time() - t0:.0f} s ({(time.time() - t0) / n:.2f} s each)")
    for k, v in drawclient.times(run).items():
        times[k] = times.get(k, 0) + v
    for r, sc, need in g:
        shas = _take(doc, run, r, need, pics_dir(doc, r["shot"], r["key"]))
        r["pics"].update({str(t): {"h": r["hash"][t], "q": quality, "sha": x} for t, x in shas.items()})
        record(r, sc)
        shutil.rmtree(work / "scenes" / r["shot"], ignore_errors=True)
    drawclient.taken(rid)


def _record(doc, idx, new, r, sc, version, kit, before) -> None:
    """One scene done: written at once, so a stopped run keeps it."""
    idx["scenes"][r["shot"]] = {"own": r["own"], "set": r["set"], "kit": kit, "look": r["look"], "key": r["key"], "first": r["first"], "last": r["last"],
                                "place": r["place"], "variant": r["variant"], "blender": version, "pics": r["pics"], "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    new[views.decl(vid(r["shot"]))] = _view(doc, r, sc, r["key"])
    _write(doc, idx, new, before)


def _write(doc, idx, new, before) -> None:
    if plates.write(doc, new):
        idx["prev"] = sorted(before)
    views._write_json(index_path(doc), idx)


def _tops(have: dict) -> set:
    return {v["src"][0].split("/")[-2] for v in have.values() if shot_of(v)}


def _link(a: Path, b: Path) -> None:
    try:
        os.link(a, b)
    except OSError:
        shutil.copyfile(a, b)


def _clean(doc: dict, idx: dict) -> None:
    """Remove the picture folders neither the record nor its previous version names."""
    keep = {pics_dir(doc, k, v["key"]).name for k, v in idx["scenes"].items()} | set(idx["prev"])
    for p in index_path(doc).parent.iterdir():
        if p.is_dir() and not p.is_symlink() and re.fullmatch(r"S[0-9]{1,3}[a-z]?-[0-9a-f]{8}", p.name) and p.name not in keep:
            shutil.rmtree(p)
