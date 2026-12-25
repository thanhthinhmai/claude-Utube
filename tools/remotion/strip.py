"""specs/067 US2 (T015): stills of a film shot beside its reference shot (research R5). The film's frames are drawn on
the CPU (engine stills, software GL: never disturbs a running GPU render), or by fframes for a film drawn by it; the reference's frames are cut from the
reference video at the same share of the shot. One image per shot, out/strips/S#.jpg: film on top, reference below."""
import subprocess
import tempfile
from pathlib import Path

import engine
import film as F
import follow as FW
import refdata

W, H = 480, 270
CPU = {"browser": "", "gl": "swangle", "renderer": "software"}


def ref_video(name: str, video: str) -> Path:
    f = refdata.video_file(name, video)
    if f is None:
        raise FW.FollowError(f"the reference video references/{name}/videos/{video}.mp4 is missing: "
                             f"sh bin/studio learn refetch {name}", 3)
    return f


def frames_at(n: int, length: int) -> list:
    """n frames spread over a shot of length frames, first and last included."""
    n = max(2, int(n))
    return [min(length - 1, round(i * (length - 1) / (n - 1))) for i in range(n)]


def strip(doc: dict, shots=None, n: int = 5, run=None) -> list:
    """Write out/strips/<shot>.jpg for the followed shots (or the named ones). run(doc, jobs, br) draws the stills."""
    d = Path(doc["dir"])
    fol = FW.block(d)
    rows = F.ranges(doc, shots or [s for s in F.shots(doc) if (fol["shots"].get(s) or {}).get("ref")])
    out_dir = F.out_dir(doc) / "strips"
    out_dir.mkdir(parents=True, exist_ok=True)
    run = run or engine.run
    made = []
    with tempfile.TemporaryDirectory(prefix="strip-") as td:
        jobs, plan = [], []
        for sid, a0, b0 in rows:
            ent = fol["shots"].get(sid) or {}
            if not ent.get("ref"):
                continue
            v, rs = refdata.parse_ref(ent["ref"])
            rshot = refdata.shots(fol["set"], v).get(rs)
            if rshot is None:
                raise FW.FollowError(f"{sid}: reference shot {ent['ref']} is not in shots.json")
            fr = frames_at(n, b0 - a0)
            for i, f in enumerate(fr):
                jobs.append({"kind": "still", "frame": a0 + f, "out": f"{td}/{sid}-o{i}.png", "scale": W / 1920})
            plan.append((sid, v, rshot, fr, b0 - a0))
        if not plan:
            raise FW.FollowError("no followed shot to draw")
        src = {v: ref_video(fol["set"], v) for _, v, _, _, _ in plan}
        run(doc, jobs, engine.browser(doc) if F.renderer(doc) == "fframes" else CPU)
        for sid, v, rshot, fr, length in plan:
            t0, t1 = float(rshot["t0"]), float(rshot["t1"])
            t1 = max(t0, t1 - 0.1)      # a detected cut can land a few frames late: never sample the next shot
            for i, f in enumerate(fr):
                t = t0 + (t1 - t0) * f / max(1, length)          # same share of the shot
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(src[v]), "-frames:v", "1",
                                "-vf", f"scale={W}:{H}", f"{td}/{sid}-r{i}.png"], check=True)
            k = len(fr)
            ins = sum([["-i", f"{td}/{sid}-o{i}.png"] for i in range(k)] + [["-i", f"{td}/{sid}-r{i}.png"] for i in range(k)], [])
            fc = "".join(f"[{j}:v]scale={W}:{H}[s{j}];" for j in range(2 * k)) + "".join(f"[s{j}]" for j in range(2 * k)) + \
                f"xstack=inputs={2 * k}:layout=" + "|".join(f"{(j % k) * W}_{(j // k) * H}" for j in range(2 * k))
            out = out_dir / f"{sid}.jpg"
            subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-frames:v", "1", "-q:v", "3", str(out)],
                           check=True)
            made.append((sid, out, fr, length))
    return made
