"""specs/053: a qc frame the browser handed back blank (background, grain, vignette only) or black is drawn again in a
new browser before qc measures it. A frame whose drawings come back alike is the shot's real picture."""
import re
import shutil
import subprocess
from pathlib import Path

RANGE_MIN = 80      # brightest − darkest luma (of 255): good frames of thousand-days ≥ 120, dark titles ~238
MEAN_MIN = 3        # mean luma: a black drawing
ALIKE = 2           # two drawings within this range of each other are the same picture


def luma(path) -> tuple:
    """(YMAX − YMIN, YAVG) of an image, by ffmpeg signalstats."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "signalstats,metadata=print:file=-",
                        "-f", "null", "-"], capture_output=True, text=True)
    v = dict(re.findall(r"signalstats\.(Y(?:MAX|MIN|AVG))=([\d.]+)", r.stdout))
    if not v:
        return 0.0, 0.0
    return float(v["YMAX"]) - float(v["YMIN"]), float(v["YAVG"])


def suspect(path) -> bool:
    rng, mean = luma(path)
    return rng < RANGE_MIN or mean < MEAN_MIN


def _try_path(out: str, k: int) -> str:
    p = Path(out)
    return str(p.with_name(f"{p.stem}.try{k}{p.suffix}"))


def redraw(rows: list, draw, tries: int = 2) -> dict:
    """rows [(frame, out)] already drawn once. draw([(frame, out), …]) draws again (a new browser each call).
    {"redrawn": [outs drawn again], "still_blank": [outs still blank after the last draw]}."""
    best = {}
    for frame, out in rows:
        rng, mean = luma(out)
        if rng < RANGE_MIN or mean < MEAN_MIN:
            best[out] = (frame, rng, mean)
    redrawn, open_ = list(best), dict(best)
    for k in range(1, tries + 1):
        if not open_:
            break
        sub = [(frame, _try_path(out, k)) for out, (frame, _, _) in open_.items()]
        draw(sub)
        nxt = {}
        for (frame, tp), (out, (_, rng0, mean0)) in zip(sub, list(open_.items())):
            if not Path(tp).is_file():
                nxt[out] = (frame, rng0, mean0)
                continue
            rng, mean = luma(tp)
            if rng > rng0 or (rng == rng0 and mean > mean0):
                shutil.move(tp, out)
            else:
                Path(tp).unlink()
            alike = abs(rng - rng0) <= ALIKE and abs(mean - mean0) <= ALIKE
            r, m = max(rng, rng0), (mean if rng > rng0 else mean0)
            if not alike and (r < RANGE_MIN or m < MEAN_MIN):
                nxt[out] = (frame, r, m)
        open_ = nxt
    return {"redrawn": redrawn, "still_blank": list(open_)}
