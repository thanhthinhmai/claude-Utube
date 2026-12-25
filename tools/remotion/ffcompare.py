"""remotion ffcompare (specs/082 US3): the same frames drawn by Remotion (Chrome on the GPU) and by the fast path,
from the current code, compared by SSIM (SC-003: every frame ≥ 0.97, median ≥ 0.98), with a side-by-side sheet.
--bench A:B renders the frames A..B as video both ways and prints both times (SC-001). Nothing of the film's renders
is touched: everything goes to out/ffcompare/."""
import json
import re
import shutil
import statistics
import subprocess
import time
from pathlib import Path

import engine
import ffpath
import film as F
import plates

MIN, MEDIAN = 0.97, 0.98
REMOTION = None                      # tests: a browser answer; None = engine.browser() without the film (Chrome)


def passes(vals: list) -> bool:
    """SC-003: every frame ≥ 0.97 and the median ≥ 0.98."""
    return bool(vals) and min(vals) >= MIN and statistics.median(vals) >= MEDIAN


def out_dir(doc: dict) -> Path:
    return F.out_dir(doc) / "ffcompare"


def pick(doc: dict, n: int) -> list:
    """[(shot, frame)]: n shots spread over the film, each at its key frame (the shot's main pose)."""
    segs = doc["timeline"]["segments"]
    info = {s["id"]: s for s in doc["timeline"].get("shots") or []}
    n = max(1, min(n, len(segs)))
    idx = sorted({round(i * (len(segs) - 1) / max(1, n - 1)) for i in range(n)}) if n > 1 else [len(segs) // 2]
    out = []
    for i in idx:
        s = segs[i]
        k = (info.get(s["shot"]) or {}).get("key")
        f = s["a"] + (k if isinstance(k, int) and 0 <= k < s["b"] - s["a"] else (s["b"] - s["a"]) // 2)
        out.append((s["shot"], f))
    return out


def ssim(a: Path, b: Path, blur: bool = False) -> float:
    flt = "[0]scale=960:540{0}[a];[1]scale=960:540{0}[b];[a][b]ssim".format(",gblur=2" if blur else "")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(a), "-i", str(b), "-lavfi", flt, "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.search(r"All:([0-9.]+)", r.stderr)
    if not m:
        raise F.RmError("check", f"ssim failed: {r.stderr.strip()[-300:]}")
    return float(m.group(1))


def _first_frame(video: Path, png: Path) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-frames:v", "1", str(png)], check=True)


def sheet(rows: list, d: Path, out: Path) -> None:
    """Remotion left, fast path right, one pair per cell (480 px each), two pairs a row, in the order of report.json
    (this machine's ffmpeg has no drawtext, so the labels are in the report)."""
    pairs = []
    for i, r in enumerate(rows):
        p = d / f"pair{i:03d}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(d / r["remotion"]), "-i", str(d / r["fframes"]),
                        "-filter_complex", "[0]scale=480:270[a];[1]scale=480:270[b];[a][b]hstack,pad=964:274:2:2:black",
                        str(p)], check=True)
        pairs.append(p)
    cols = 2 if len(pairs) > 1 else 1
    while len(pairs) % cols:
        pairs.append(pairs[-1])
    ins = sum((["-i", str(p)] for p in pairs), [])
    lay = "|".join(f"{(i % cols) * 964}_{(i // cols) * 274}" for i in range(len(pairs)))
    flt = f"xstack=inputs={len(pairs)}:layout={lay}" if len(pairs) > 1 else "null"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", flt, "-q:v", "3", str(out)], check=True)
    for p in d.glob("pair*.png"):
        p.unlink()


def compare(doc: dict, n: int = 30, at: list = None, log=print) -> dict:
    d = out_dir(doc)
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    picks = [(ffpath.shot_at(doc, f), f) for f in at] if at else pick(doc, n)
    t0 = time.time()
    engine.run(doc, [{"kind": "still", "frame": f, "out": str(d / f"rm-{f:06d}.png"), "scale": 1} for _, f in picks],
               REMOTION or engine.browser())
    t1 = time.time()
    br = ffpath.browser(doc)
    try:
        key = engine.bundle_key(doc, F.hashes(doc))
        plates.check(doc, [{"kind": "still", "frame": f} for _, f in picks])
        ffpath.videos(doc, [{"kind": "video", "from": f, "to": f, "out": str(d / f"ff-{f:06d}.mp4")} for _, f in picks], key)
    finally:
        ffpath.release()
    t2 = time.time()
    rows = []
    for s, f in picks:
        _first_frame(d / f"ff-{f:06d}.mp4", d / f"ff-{f:06d}.png")
        (d / f"ff-{f:06d}.mp4").unlink()
        r = {"shot": s, "frame": f, "remotion": f"rm-{f:06d}.png", "fframes": f"ff-{f:06d}.png",
             "ssim": round(ssim(d / f"rm-{f:06d}.png", d / f"ff-{f:06d}.png"), 4),
             "ssim_blur2": round(ssim(d / f"rm-{f:06d}.png", d / f"ff-{f:06d}.png", blur=True), 4)}
        rows.append(r)
        log(f"  {s:<6} f{f:<6} SSIM {r['ssim']:.4f} (blur 2 px {r['ssim_blur2']:.4f})"
            + ("  ✗ below 0.97" if r["ssim"] < MIN else ""))
    vals = [r["ssim"] for r in rows]
    rep = {"film": doc["dir"].name, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), "gpu": br.get("renderer"),
           "frames": rows, "min": min(vals), "median": round(statistics.median(vals), 4),
           "bar": {"min": MIN, "median": MEDIAN}, "remotion_s": round(t1 - t0, 1), "fframes_s": round(t2 - t1, 1)}
    rep["pass"] = passes(vals)
    blur = [r["ssim_blur2"] for r in rows]
    rep["blur2"] = {"min": min(blur), "median": round(statistics.median(blur), 4)}
    sheet(rows, d, d / "sheet.jpg")
    (d / "report.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    log(("✓" if rep["pass"] else "✗") + f" {len(rows)} frames: min {rep['min']:.4f}, median {rep['median']:.4f} "
        f"(bar: min {MIN}, median {MEDIAN}); blurred 2 px: min {rep['blur2']['min']:.4f}, median {rep['blur2']['median']:.4f} → {d / 'sheet.jpg'}")
    return rep


def bench(doc: dict, a: int, b: int, log=print) -> dict:
    """Frames a..b (inclusive) as video both ways (SC-001)."""
    d = out_dir(doc)
    d.mkdir(parents=True, exist_ok=True)
    job = lambda name: {"kind": "video", "from": a, "to": b, "out": str(d / f"bench-{name}.mp4"), "muted": True}  # noqa: E731
    t0 = time.time()
    engine.run(doc, [job("remotion")], REMOTION or engine.browser())
    t1 = time.time()
    br = ffpath.browser(doc)
    try:
        ffpath.videos(doc, [job("fframes")], engine.bundle_key(doc, F.hashes(doc)))
    finally:
        ffpath.release()
    t2 = time.time()
    rep = {"frames": b - a + 1, "remotion_s": round(t1 - t0, 1), "fframes_s": round(t2 - t1, 1), "gpu": br.get("renderer")}
    rep["ratio"] = round(rep["remotion_s"] / max(rep["fframes_s"], 0.01), 2)
    (d / "bench.json").write_text(json.dumps(rep, indent=1), encoding="utf-8")
    log(f"bench {a}–{b} ({rep['frames']} frames): Remotion {rep['remotion_s']} s · fframes {rep['fframes_s']} s · "
        f"{rep['ratio']}× faster")
    return rep
