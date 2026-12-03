"""specs/045 US4 (T027): the four motion numbers of every reference video, measured exactly like the motion gate
(tools/filmcheck/motionmeter.py) on the video's shot list, so a style can be compared with the user's rule.
The style's numbers never change the thresholds: the rule (> 4 · ≤ 2 % · ≥ 3 · ≤ 5 %, −14 ± 1 LUFS, ≤ −1 dBTP) is the user's."""
import datetime
import statistics
import sys
from pathlib import Path

from sl import refset, shots

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from filmcheck import motionmeter as mm  # noqa: E402

KEEP = ("mean", "still_pct", "shot_median", "weak", "weak_pct", "mean_nocut", "pass", "failed")


def set_file(name: str) -> Path:
    return refset.set_dir(name) / "profile" / "motion.json"


def motion_set(name: str, videos=None, log=print) -> dict:
    data = refset.load(name)
    rows = {}
    for v in data["videos"]:
        vid = v["id"]
        if videos and vid not in videos:
            continue
        sf = shots.shots_file(name, vid)
        if not sf.exists():
            log(f"· {vid}: no shot list (run: learn shots {name})")
            continue
        path = refset.video_path(name, v)
        if not path.exists():
            raise refset.StepError(f"{vid}: the video is gone; run: learn refetch {name}")
        sl = [{"id": r["id"], "t0": float(r["t0"]), "t1": float(r["t1"])} for r in refset.read_json(sf)["shots"]]
        r = mm.numbers(mm.frame_deltas(path), sl)
        rows[vid] = {k: r[k] for k in KEEP} | {"shots": len(sl)}
        log(f"{vid}: " + mm.line(r))
    if not rows:
        raise refset.StepError("no video with a shot list to measure")
    med = lambda k: round(statistics.median(x[k] for x in rows.values() if x[k] is not None), 4)  # noqa: E731
    doc = {"version": 1, "measured_at": datetime.date.today().isoformat(), "thresholds": mm.THRESHOLDS,
           "videos": rows, "summary": {k: med(k) for k in ("mean", "still_pct", "shot_median", "weak_pct")},
           "note": "for comparison only: the motion gate uses the user's thresholds, not these numbers"}
    refset.write_json(set_file(name), doc)
    return doc


def write_style(name: str, dest: Path) -> Path:
    doc = refset.read_json(set_file(name))
    out = {"version": 1, "from_set": name, "measured_at": doc["measured_at"], "summary": doc["summary"],
           "videos": len(doc["videos"]), "note": doc["note"]}
    p = dest / "motion.json"
    refset.write_json(p, out)
    return p
