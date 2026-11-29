"""Measured depth and staging of a shot (specs/042 US3, research R3): Depth Anything V2 Small (Apache-2.0) in ONNX on
the CPU, the same measure for reference videos (`learn depth`) and films (`qc depth`).

Per frame, from the model's relative inverse depth D (bigger = nearer), read on D normalised to its own p1–p99:
  layers    peaks of the smoothed histogram of D (separate planes: foreground, subject, room, far)
  spread    interquartile range of D (0 = one distance; a figure on a backdrop stays low)
  flat      share of the frame on the far plane (±0.06): a flat backdrop fills it, a room going away does not
  ramp      share of pixels on smooth depth slopes (floors, walls, rows of seats going away)
  fg        share of the frame in the nearest layer when there are ≥ 2 layers (seat backs, desk edge, shoulder)
  thirds    distance of the near layer's centre (x) to the nearest thirds line, in frame widths (0 = on a line)
  headroom  top of the near layer, in frame heights
A shot's measure is the median over its frames (3: start, middle, end). STUDIO_DEPTH_FAKE=1 uses the frame's
brightness as D (tests). The model lives in ~/.cache/claude-utube/models/ (sh bin/studio deps learn --depth)."""
import os
from pathlib import Path

import numpy as np
from PIL import Image

MODEL = Path(os.environ.get("STUDIO_DEPTH_MODEL")
             or Path.home() / ".cache" / "claude-utube" / "models" / "depth-anything-v2-small.onnx")
SIZE = 392                 # frames are 320×180 strips: 392 (28×14) gives the same numbers as 518 at half the time
BINS = 48
MIN_PEAK = 0.04
KEYS = ("layers", "spread", "flat", "ramp", "fg", "thirds", "headroom")          # a layer holds at least 4 % of the frame
_sess = None


class DepthMissing(Exception):
    """The depth model or onnxruntime is not installed (exit code 3)."""


def _fake() -> bool:
    return os.environ.get("STUDIO_DEPTH_FAKE") == "1"


def available() -> bool:
    if _fake():
        return True
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return False
    return MODEL.is_file()


def _session():
    global _sess
    if _sess is None:
        try:
            import onnxruntime as ort
        except ImportError:
            raise DepthMissing("onnxruntime is not installed: sh bin/studio deps learn --depth") from None
        if not MODEL.is_file():
            raise DepthMissing(f"the depth model is missing ({MODEL}): sh bin/studio deps learn --depth")
        so = ort.SessionOptions()
        so.intra_op_num_threads = max(1, (os.cpu_count() or 4) - 2)
        _sess = ort.InferenceSession(str(MODEL), so, providers=["CPUExecutionProvider"])
    return _sess


def depth_map(img: Image.Image) -> np.ndarray:
    """Relative inverse depth (H×W at SIZE scale), bigger = nearer, all > 0."""
    if _fake():
        g = np.asarray(img.convert("L").resize((SIZE * img.width // max(img.height, 1) // 14 * 14, SIZE)), np.float32)
        return g / 255.0 + 0.02
    s = _session()
    w = int(round(SIZE * img.width / img.height / 14)) * 14
    x = np.asarray(img.convert("RGB").resize((w, SIZE), Image.BICUBIC), np.float32) / 255.0
    x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    x = x.transpose(2, 0, 1)[None].astype(np.float32)
    out = s.run(None, {s.get_inputs()[0].name: x})[0]
    d = np.asarray(out).reshape(out.shape[-2], out.shape[-1]).astype(np.float32)
    d = d - d.min()
    return d + max(1e-3, 0.01 * float(d.max()))


def _peaks(h: np.ndarray) -> list:
    """Indices of histogram peaks holding ≥ MIN_PEAK of the mass, split at valleys under half the smaller peak."""
    k = np.array([1, 2, 3, 2, 1], np.float32)
    s = np.convolve(h, k / k.sum(), mode="same")
    cand = [i for i in range(len(s)) if s[i] > 0 and s[i] >= s[max(0, i - 1)] and s[i] >= s[min(len(s) - 1, i + 1)]]
    peaks = []
    for i in cand:
        if peaks and min(s[peaks[-1]:i + 1]) > 0.5 * min(s[peaks[-1]], s[i]):
            if s[i] > s[peaks[-1]]:
                peaks[-1] = i                    # same layer: keep the higher top
            continue
        peaks.append(i)
    # mass of each layer between valleys
    out = []
    edges = [0] + [p + int(np.argmin(s[p:q + 1])) for p, q in zip(peaks, peaks[1:])] + [len(s)]
    for p, a, b in zip(peaks, edges, edges[1:]):
        if h[a:b].sum() >= MIN_PEAK:
            out.append((p, a, b))
    return out


def measure_map(d: np.ndarray) -> dict:
    """Numbers from one relative inverse depth map. The model's depth has an unknown scale and shift, so every
    number is read on D normalised to its own p1–p99 (0 = farthest, 1 = nearest)."""
    lo, hi = np.percentile(d, 1), np.percentile(d, 99)
    if hi - lo < 1e-6:
        return {"layers": 1, "spread": 0.0, "flat": 1.0, "ramp": 0.0, "fg": 0.0, "thirds": None, "headroom": None}
    n = np.clip((d - lo) / (hi - lo), 0, 1)
    h, edges = np.histogram(n, bins=BINS, range=(0, 1))
    h = h.astype(np.float32) / h.sum()
    lay = _peaks(h)
    far = edges[int(np.argmax(h[:BINS // 2]))] + 0.5 / BINS
    gy = np.abs(np.diff(n, axis=0))
    out = {"layers": max(1, len(lay)),
           "spread": round(float(np.percentile(n, 75) - np.percentile(n, 25)), 3),
           "flat": round(float((np.abs(n - far) < 0.06).mean()), 3),          # one far plane (a backdrop) fills this
           "ramp": round(float(((gy > 0.002) & (gy < 0.05)).mean()), 3),      # floors and walls going away
           "fg": 0.0, "thirds": None, "headroom": None}
    if len(lay) >= 2:
        _, a, _ = lay[-1]
        near = n >= edges[a]
        out["fg"] = round(float(near.mean()), 3)
    else:
        near = n >= 0.8
    ys, xs = np.nonzero(near)
    if len(xs):
        cx = float(xs.mean()) / d.shape[1]
        out["thirds"] = round(min(abs(cx - 1 / 3), abs(cx - 2 / 3)), 3)
        out["headroom"] = round(float(ys.min()) / d.shape[0], 3)
    return out


def measure(frames: list) -> dict:
    """frames: image paths (or PIL images). Median of each number over the frames; {"frames": n}."""
    per = []
    for f in frames:
        img = f if isinstance(f, Image.Image) else Image.open(f)
        per.append(measure_map(depth_map(img)))
    if not per:
        return {}
    out = {"frames": len(per)}
    for k in KEYS:
        v = [p[k] for p in per if p.get(k) is not None]
        out[k] = (int(np.median(v)) if k == "layers" else round(float(np.median(v)), 3)) if v else None
    return out
