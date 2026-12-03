"""The motion gate (specs/045 US4, FR-018–FR-021): four numbers measured the user's way.

Grey picture 320×180 at 30 frames a second; for each pair of neighbouring frames the mean |Δ brightness| of all pixels
(0–255). The last frame repeats the one before so there is one number per frame.
- mean: the mean over every frame of the film                         → must be > 4
- still_pct: the share of frames under 0.3                            → ≤ 2 %
- shot_median: the median over shots of each shot's mean, the shot's frames taken as d[a+1 : b-1] (the cut frames left
  out)                                                                 → ≥ 3
- weak_pct: the share of shots whose mean is under 1.5                → ≤ 5 % (draw-real v2's 2/44 passes)
- loudness (the master only, not the Animatic draft): integrated −14 ± 1 LUFS and true peak ≤ −1 dBTP
A shot shorter than 0.5 s counts in the film's numbers but is never a weak shot (`short: true`). `mean_nocut` (the
mean without the frames at a cut) is for reference only.

The thresholds are the user's rule of 2026-12-01; they override the style's reference numbers (bright-suburb's own
videos are near 2.05). The numpy part runs with the learning venv (tools/.venv) like motioncheck.py: this file run as
a script prints the per-frame numbers; everything else is plain Python. A missing venv is an error (exit 3), never a
silent pass."""
import hashlib
import json
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VENV_PY = ROOT / "tools" / ".venv" / "bin" / "python"
W, H, FPS = 320, 180, 30
THRESHOLDS = {"mean_gt": 4.0, "still_max": 0.02, "shot_median_min": 3.0, "weak_max": 0.05, "still_px": 0.3,
              "weak_px": 1.5, "short_s": 0.5, "lufs": [-15.0, -13.0], "peak_max": -1.0,
              "source": "user rule 2026-12-01: about the numbers of snowed-in v3 (4.35 · 0 % · 3.37 · 1/48) and "
                        "draw-real v2 (4.41 · 2 % · 3.17 · 2/44 · −14.4 LUFS · −1.39 dBTP)"}
RULE = "motion"


class MeterError(Exception):
    """The measure cannot run (exit 3) or the input is wrong (exit 2)."""

    def __init__(self, message: str, code: int = 3):
        super().__init__(message)
        self.message, self.code = message, code


# ---------- the per-frame numbers (numpy, learning venv) ----------
def frame_deltas(mp4: Path, fps: int = FPS) -> list:
    """One number per frame of the video: mean |Δ brightness| from the frame before (the last frame repeats)."""
    if not VENV_PY.exists():
        raise MeterError("the motion gate needs the learning tools: sh bin/studio deps learn")
    if not Path(mp4).is_file():
        raise MeterError(f"no video at {mp4}", 2)
    p = subprocess.run([str(VENV_PY), "-I", str(Path(__file__).resolve()), str(mp4), str(fps)],
                       capture_output=True, text=True, timeout=3600)
    if p.returncode != 0:
        raise MeterError(f"the motion measure failed: {(p.stderr or p.stdout).strip()[-300:]}")
    return json.loads(p.stdout)


def _main(mp4: str, fps: str) -> None:                       # runs inside tools/.venv
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"scale={W}:{H},format=gray", "-r", fps,
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.int16)
    if len(fr) < 2:
        print(json.dumps([0.0] * len(fr)))
        return
    d = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    d = np.append(d, d[-1])
    print(json.dumps([round(float(x), 4) for x in d]))


# ---------- the four numbers (plain Python) ----------
def numbers(d: list, shots: list, fps: int = FPS, th: dict = None) -> dict:
    """MotionResult (data-model) from per-frame numbers and shots [{id, t0, t1}] in seconds."""
    th = th or THRESHOLDS
    n = len(d)
    if not n:
        raise MeterError("the video has no frames", 2)
    mean = sum(d) / n
    still = sum(1 for x in d if x < th["still_px"]) / n
    rows, cut = {}, set()
    for s in shots:
        a, b = max(0, int(round(s["t0"] * fps))), min(n, int(round(s["t1"] * fps)))
        if b <= a:
            continue
        cut.update({a, b - 1})
        inner = d[a + 1:b - 1] or d[a:b]
        m = sum(inner) / len(inner)
        short = (b - a) / fps < th["short_s"]
        rows[s["id"]] = {"mean": round(m, 3), "still_pct": round(sum(1 for x in d[a:b] if x < th["still_px"]) / (b - a), 4),
                         "weak": (not short) and m < th["weak_px"], "short": short, "frames": [a, b], "hint": None}
    means = [r["mean"] for r in rows.values()]
    weak = sum(1 for r in rows.values() if r["weak"])
    nocut = [x for i, x in enumerate(d) if i not in cut]
    out = {"mean": round(mean, 3), "still_pct": round(still, 4),
           "shot_median": round(statistics.median(means), 3) if means else None,
           "weak": weak, "weak_pct": round(weak / len(rows), 4) if rows else 0.0, "shots": rows,
           "mean_nocut": round(sum(nocut) / len(nocut), 3) if nocut else None,
           "thresholds": {k: v for k, v in th.items()}, "fps": fps, "size": [W, H], "frames": n}
    failed = []
    if not mean > th["mean_gt"]:
        failed.append("mean")
    if still > th["still_max"]:
        failed.append("still")
    if out["shot_median"] is not None and out["shot_median"] < th["shot_median_min"]:
        failed.append("shot_median")
    if out["weak_pct"] > th["weak_max"]:
        failed.append("weak")
    out["failed"], out["pass"] = failed, not failed
    return out


def line(r: dict) -> str:
    """motion  mean 4.41 (>4 ✓)  still 1.9% (≤2% ✓)  shot median 3.17 (≥3 ✓)  weak 2/44 = 4.5% (≤4% ✗)"""
    th, f = r["thresholds"], set(r["failed"])
    ok = lambda k: "✗" if k in f else "✓"   # noqa: E731
    return (f"motion  mean {r['mean']:.2f} (>{th['mean_gt']:g} {ok('mean')})  still {r['still_pct'] * 100:.1f}% "
            f"(≤{th['still_max'] * 100:g}% {ok('still')})  shot median {r['shot_median'] if r['shot_median'] is not None else '-'} "
            f"(≥{th['shot_median_min']:g} {ok('shot_median')})  weak {r['weak']}/{len(r['shots'])} = {r['weak_pct'] * 100:.1f}% "
            f"(≤{th['weak_max'] * 100:g}% {ok('weak')})"
            + (f"  loudness {r['loudness']['lufs']:.1f} LUFS · {r['loudness']['peak'] if r['loudness']['peak'] is not None else '-'} dBTP "
               f"({th['lufs'][0]:g}…{th['lufs'][1]:g}, ≤{th['peak_max']:g} {ok('loudness')})" if r.get("loudness")
               else "  loudness: no sound ✗" if "loudness" in f else ""))


# ---------- why a shot is weak ----------
def diagnose(d: list, r: dict, plan: dict = None, fps: int = FPS) -> dict:
    """Sets `hint` on each weak or slow shot from its camera block and its own frames; returns r."""
    th = r["thresholds"]
    for sid, s in r["shots"].items():
        if not s["weak"] and s["mean"] >= th["shot_median_min"]:
            continue
        a, b = s["frames"]
        cam = ((plan or {}).get(sid) or {}).get("camera")
        why = []
        move, rate = (cam or {}).get("move"), (cam or {}).get("rate_pct_s")
        if cam is None:
            pass                                  # no camera block (page or Remotion film): only the frames speak
        elif move in (None, "static"):
            why.append("the camera stands still: give it a push or a pull with run-in (camera suggest)")
        elif rate is not None and float(rate) < 2:
            why.append(f"the camera moves slowly ({rate} %/s): raise the rate or add the hand-held float")
        run, best = 0, 0
        for x in d[a:b]:
            run = run + 1 if x < th["still_px"] else 0
            best = max(best, run)
        if best:
            why.append(f"nothing moves for {best} frames ({best / fps:.1f} s)")
        if best / fps > 0.3:
            why.append("a hold longer than 0.3 s: one strong action plus small life (breath, blink, glance)")
        if (b - a) / fps > 6 and s["mean"] < th["weak_px"]:
            why.append(f"a long shot ({(b - a) / fps:.1f} s): cut it or move inside the frame")
        s["hint"] = "; ".join(why) or "little moves inside the frame: add an action or a camera move"
    return r


# ---------- shots of a film ----------
def film_shots(film: Path) -> list:
    """[{id, t0, t1}] in seconds: timing.json (AE), episode/timeline.json (Remotion), or the qc shot list (page)."""
    film = Path(film)
    doc = {}
    try:
        doc = json.loads((film / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    eng = doc.get("engine", "page")
    if eng == "ae":
        from filmcheck import timing
        try:
            return [{"id": b["id"], "t0": b["t0"], "t1": b["t1"]} for b in timing.bounds(timing.require(film))]
        except Exception as e:                    # noqa: BLE001 — timing.TimingError
            raise MeterError(f"no shot lengths: {getattr(e, 'message', e)}", 2) from None
    tl = film / "episode" / "timeline.json"
    if eng == "remotion" or tl.is_file():
        t = json.loads(tl.read_text(encoding="utf-8"))
        fps = t.get("fps", FPS)
        out = []
        for s in t.get("shots") or []:
            seg = [g for g in t.get("segments") or [] if g.get("shot") == s["id"]]
            if seg:
                out.append({"id": s["id"], "t0": min(g["a"] for g in seg) / fps, "t1": max(g["b"] for g in seg) / fps})
        return out
    from filmcheck import qc
    plan = qc.plan_input(film)
    if plan and plan.get("shots"):
        return [{"id": s["id"], "t0": s["t0"], "t1": s["t1"]} for s in plan["shots"]]
    raise MeterError("no shot list: run sh bin/studio qc plan first, or give --shots", 2)


def shots_file(p: Path) -> list:
    """A shots file: timing.json-like [{id, t0, t1}], or a Remotion timeline.json."""
    t = json.loads(Path(p).read_text(encoding="utf-8"))
    if isinstance(t, list):
        return t
    if "segments" in t:
        fps = t.get("fps", FPS)
        return [{"id": s["id"], "t0": min(g["a"] for g in t["segments"] if g["shot"] == s["id"]) / fps,
                 "t1": max(g["b"] for g in t["segments"] if g["shot"] == s["id"]) / fps} for s in t["shots"]]
    return t.get("shots") or []


def _sha(p: Path) -> str:
    st = Path(p).stat()
    return hashlib.sha256(f"{p.name}:{st.st_size}:{int(st.st_mtime)}".encode()).hexdigest()[:16]


def loudness(mp4: Path):
    """{lufs, peak} of the video's sound (ffmpeg ebur128, true peak), or None when it has no sound."""
    import re
    p = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(mp4), "-map", "0:a:0?", "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True, timeout=1800)
    tail = p.stderr[p.stderr.rfind("Summary:"):] if "Summary:" in p.stderr else ""
    i, pk = re.search(r"I:\s+(-?[\d.]+) LUFS", tail), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", tail)
    if not i:
        return None
    return {"lufs": float(i.group(1)), "peak": float(pk.group(1)) if pk and pk.group(1) != "-inf" else None}


def add_loudness(r: dict, mp4: Path) -> dict:
    """The fifth number: sets r["loudness"] and fails "loudness" outside −14 ± 1 LUFS or above −1 dBTP."""
    th, lo = r["thresholds"], loudness(mp4)
    r["loudness"] = lo
    if lo is None or not (th["lufs"][0] <= lo["lufs"] <= th["lufs"][1]) or (lo["peak"] is not None and lo["peak"] > th["peak_max"]):
        r["failed"].append("loudness")
        r["pass"] = False
    return r


def measure(mp4: Path, shots: list, plan: dict = None, sound: bool = False) -> dict:
    d = frame_deltas(mp4)
    r = diagnose(d, numbers(d, shots), plan)
    if sound:
        add_loudness(r, mp4)
    r["source_sha"], r["measured_at"] = _sha(mp4), time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    return r


# ---------- the film's gate ----------
def engine(film: Path) -> str:
    try:
        return json.loads((Path(film) / "film.json").read_text(encoding="utf-8")).get("engine", "page")
    except (OSError, ValueError):
        return "page"


def blocks(film: Path) -> bool:
    """The gate blocks an AE film whose Board point is on (new What If films, or old ones turned on); otherwise the
    numbers are for reference only (old AE films not turned on, page and Remotion films)."""
    if engine(film) != "ae":
        return False
    from filmcheck import points
    try:
        return "board" in points.load(Path(film))["on"]
    except Exception:                             # noqa: BLE001
        return False


def exempt(film: Path):
    """The user's waiver {shot: "*", rule: "motion", reason, by: "user"} or None."""
    from filmcheck import tiers
    return next((e for e in tiers.load_exceptions(Path(film)) if e.get("rule") == RULE and e.get("shot") == "*"), None)


def master(film: Path) -> Path:
    """The film's master: films/<f>/<f>.mp4 (what tier 4 checks), else out/render.mp4 (AE), else out/*-final.mp4."""
    film = Path(film)
    for p in (film / f"{film.name}.mp4", film / "out" / "render.mp4"):
        if p.is_file():
            return p
    fin = sorted((film / "out").glob("*-final.mp4")) if (film / "out").is_dir() else []
    if fin:
        return fin[0]
    raise MeterError(f"no master video for {film.name}", 2)


def tier4(film: Path, mp4: Path) -> tuple:
    """(measures.motion_gate, problems, warnings) for qc's tier 4: blocks a gated AE film without a waiver."""
    film = Path(film)
    gate, ex = blocks(film), exempt(film)
    try:
        doc = json.loads((film / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {}
    try:
        r = measure(mp4, film_shots(film), doc.get("shot_plan") or {}, sound=True)
    except MeterError as e:
        if not gate and e.code == 2:              # reference only and nothing to measure against: say nothing
            return {"skipped": e.message, "gate": False}, [], []
        msg = f"motion gate not measured: {e.message}"
        return {"error": e.message, "gate": gate}, ([msg] if gate and not ex else []), ([] if gate and not ex else [
            {"rule": "motion_unchecked", "text": msg, "measure": "not measured", "limit": "motionmeter"}])
    r.update(gate=gate, exempt=ex)
    if r["pass"]:
        return r, [], []
    weak = [s for s, x in r["shots"].items() if x["weak"]]
    text = line(r) + (f"; weak shots: {', '.join(weak)}" if weak else "")
    if gate and not ex:
        return r, [text], []
    return r, [], [{"rule": "motion_gate", "text": text + (" (waived by the user)" if ex else " (reference only)"),
                    "measure": r["mean"], "limit": "> 4 · ≤ 2 % · ≥ 3 · ≤ 5 % · −14±1 LUFS ≤ −1 dBTP"}]


def draft_path(film: Path) -> Path:
    return Path(film) / "animatic" / "draft.mp4"


def animatic_measure(film: Path) -> dict:
    """Measures animatic/draft.mp4 against timing.json → animatic/motion.json."""
    film = Path(film)
    mp4 = draft_path(film)
    if not mp4.is_file():
        raise MeterError(f"no Animatic draft (run: sh bin/studio ae draft {film.name})", 2)
    doc = json.loads((film / "film.json").read_text(encoding="utf-8"))
    r = measure(mp4, film_shots(film), doc.get("shot_plan") or {})
    (film / "animatic").mkdir(exist_ok=True)
    (film / "animatic" / "motion.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    return r


def animatic_result(film: Path):
    """animatic/motion.json with `stale` (older than the draft) and `exempt`, or None."""
    film = Path(film)
    try:
        r = json.loads((film / "animatic" / "motion.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    mp4 = draft_path(film)
    r["stale"] = not mp4.is_file() or r.get("source_sha") != _sha(mp4)
    r["exempt"] = exempt(film)
    return r


def animatic_problems(film: Path) -> list:
    """What the motion gate says against sending the Animatic for review: empty when it passes, is waived, or does
    not block this film."""
    film = Path(film)
    if not blocks(film) or exempt(film):
        return []
    r = animatic_result(film)
    if r is None:
        return [f"the motion of the draft is not measured (run: sh bin/studio animatic motion {film.name})"]
    if r["stale"]:
        return [f"the motion was measured on an older draft (run: sh bin/studio animatic motion {film.name})"]
    if not r["pass"]:
        weak = [s for s, x in r["shots"].items() if x["weak"]]
        return [line(r) + (f"; weak shots: {', '.join(weak)}" if weak else "")]
    return []


if __name__ == "__main__":
    _main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else str(FPS))
