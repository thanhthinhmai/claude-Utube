"""specs/042 US6: a second cut detector (TransNetV2, MIT, CPU) beside the ffmpeg scene score, and a review of the cuts
only one of them finds.

Rule by default: a cut both find is kept; a cut only TransNetV2 finds is kept (dissolves and soft cuts, which the
scene score misses); a cut only the scene score finds is dropped (text cards, graphics popping on a still shot,
flashes). Every one-sided cut is listed in profile/<v>/cut-review.json with frames before and after it on
profile/<v>/cut-review/cuts-NN.jpg; the owner's decision (`learn cuts <set> --decide vNN:<t>=keep|drop`) wins and is
kept for the next `learn shots`. Without the model (sh bin/studio deps learn --shots2) shots use the scene score alone.
STUDIO_CUTS2_FAKE = a JSON file {video file name: [cut seconds]} stands in for the model in tests."""
import json
import os
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

AGREE_S = 0.3           # two cuts this close are the same cut
THRESHOLD = 0.5
TW, TH = 48, 27         # TransNetV2 input
_model = None


def available() -> bool:
    if os.environ.get("STUDIO_CUTS2_FAKE"):
        return True
    if os.environ.get("STUDIO_CUTS2") == "0":
        return False
    try:
        import torch  # noqa: F401
        import transnetv2_pytorch  # noqa: F401
    except ImportError:
        return False
    return True


def _frames(path: Path, a: float, b: float):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(path), "-vf",
                        f"scale={TW}:{TH}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-an", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.uint8).reshape(-1, TH, TW, 3)


def model_cuts(path: Path, segs: list, fps: float) -> list:
    """[(t, prob)] cut times found by TransNetV2 inside the segments."""
    fake = os.environ.get("STUDIO_CUTS2_FAKE")
    if fake:
        got = json.loads(Path(fake).read_text()).get(Path(path).name, [])
        return [(float(t), 0.9) for t in got if any(a < t < b for a, b in segs)]
    global _model
    import torch
    from transnetv2_pytorch import TransNetV2
    if _model is None:
        from .device import torch_device
        _model = TransNetV2(device=torch_device()).eval()  # specs/066
    out = []
    for a, b in segs:
        fr = _frames(path, a, b)
        if len(fr) < 2:
            continue
        with torch.no_grad():
            # specs/070: the frames go where the model is (066 left them on the CPU: conv3d failed on CUDA)
            dev = next(_model.parameters()).device
            single, _ = _model.predict_frames(torch.from_numpy(fr.copy()).to(dev), quiet=True)
        pr = single.float().cpu().numpy().reshape(-1)
        scenes = TransNetV2.predictions_to_scenes(pr, THRESHOLD)
        for (s0, e0), (s1, _) in zip(scenes, scenes[1:]):
            k = int(np.argmax(pr[e0:s1 + 1])) + e0 if s1 >= e0 else s1
            out.append((round(a + (e0 + 1 + (s1 - e0 - 1) / 2) / fps, 3), round(float(pr[k]), 3)))
    return out


def merge(scene: list, model: list, decided: dict = None) -> tuple:
    """scene: [t] from the scene score; model: [(t, prob)]. Returns (cuts kept, review rows)."""
    decided = decided or {}
    rows, keep = [], []
    used = set()
    for t in scene:
        j = next((k for k, (m, _) in enumerate(model) if k not in used and abs(m - t) <= AGREE_S), None)
        if j is not None:
            used.add(j)
            keep.append(t)
        else:
            rows.append({"t": round(t, 3), "by": "scene", "default": "drop"})
    for k, (m, pr) in enumerate(model):
        if k not in used:
            rows.append({"t": round(m, 3), "by": "model", "prob": pr, "default": "keep"})
    for r in rows:
        d = next((v for t, v in decided.items() if abs(float(t) - r["t"]) <= AGREE_S), None)
        r["decision"] = d or r["default"]
        r["source"] = "owner" if d else "default"
        if r["decision"] == "keep":
            keep.append(r["t"])
    rows.sort(key=lambda r: r["t"])
    return sorted(keep), rows


def review_sheet(path: Path, rows: list, out_dir: Path, per: int = 8) -> list:
    """Frames 0.2 s before and after each one-sided cut, 4 pairs a row. Returns the sheet paths."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("cuts-*.jpg"):
        old.unlink()
    w, h, cap = 240, 135, 18
    sheets = []
    for n in range(0, len(rows), per):
        part = rows[n:n + per]
        sh = Image.new("RGB", (2 * (2 * w + 8) + 8, ((len(part) + 1) // 2) * (h + cap + 8) + 8), (255, 255, 255))
        dr = ImageDraw.Draw(sh)
        for k, r in enumerate(part):
            x, y = 8 + (k % 2) * (2 * w + 8), 8 + (k // 2) * (h + cap + 8)
            dr.text((x, y + 2), f"{r['t']:.2f}s  {r['by']} only  → {r['decision']}", fill=(0, 0, 0))
            for j, dt in enumerate((-0.2, 0.2)):
                p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, r['t'] + dt):.3f}", "-i", str(path),
                                    "-frames:v", "1", "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                    "-"], capture_output=True)
                if len(p.stdout) == w * h * 3:
                    sh.paste(Image.fromarray(np.frombuffer(p.stdout, np.uint8).reshape(h, w, 3)), (x + j * w, y + cap))
        f = out_dir / f"cuts-{n // per + 1:02d}.jpg"
        sh.save(f, quality=85)
        sheets.append(f)
    return sheets
