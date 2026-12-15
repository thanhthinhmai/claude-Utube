"""specs/070: the per-frame numbers of `learn measure` for a batch of frames at once, on the GPU.

Same numbers as the CPU path (color.frame_stats, motion.hist/thumb/spectrum/shift) within rounding: everything is
computed in float64 except the luma/saturation stats, which follow the CPU code's float32. Used only when
sl/device.py picks cuda; the CPU path stays the reference.
"""
import numpy as np

from . import motion

BATCH = 128
_W709 = (0.2126, 0.7152, 0.0722)


class Batcher:
    """Feed frames one at a time; get back one dict per frame (in order) as batches complete."""

    def __init__(self, h: int, w: int, dev: str = "cuda", batch: int = BATCH):
        import torch
        self.torch, self.dev, self.n = torch, dev, batch
        self.h, self.w = h, w
        self.win32 = torch.from_numpy(motion.window((h, w))).to(dev)
        self.w709 = torch.tensor(_W709, dtype=torch.float32, device=dev)
        self.frames, self.firsts = [], []
        self.prev_F = None                  # spectrum of the last frame of the previous batch

    def add(self, frame: np.ndarray, first: bool) -> list:
        """first: this frame starts a segment (no motion against the previous frame)."""
        self.frames.append(frame)
        self.firsts.append(first)
        return self.flush() if len(self.frames) >= self.n else []

    def flush(self) -> list:
        if not self.frames:
            return []
        t = self.torch
        x = t.from_numpy(np.stack(self.frames)).to(self.dev)              # B×H×W×3 uint8
        firsts = self.firsts
        self.frames, self.firsts = [], []
        B, H, W = x.shape[0], self.h, self.w

        # colour stats, as color.frame_stats (float32)
        f = x.to(t.float32) / 255.0
        luma = f @ self.w709
        mx, mn = f.amax(3), f.amin(3)
        sat = t.where(mx > 1e-6, (mx - mn) / t.clamp(mx, min=1e-6), t.zeros_like(mx))
        lum_m = luma.mean((1, 2), dtype=t.float64)
        lum_s = luma.to(t.float64).std((1, 2), unbiased=False)
        sat_md = _median(t, sat.reshape(B, -1))
        dark = (luma < 0.06).to(t.float64).mean((1, 2))
        bright = (luma > 0.94).to(t.float64).mean((1, 2))

        # 3×16-bin histogram, as motion.hist
        q = (x >> 4).to(t.int64).reshape(B, -1, 3)
        off = (t.arange(3, device=self.dev) * 16).view(1, 1, 3) + (t.arange(B, device=self.dev) * 48).view(B, 1, 1)
        hists = t.bincount((q + off).reshape(-1), minlength=B * 48).reshape(B, 48).to(t.float32) / (H * W)

        # 12×20 block thumbnail, as motion.thumb
        bh, bw = H // 12, W // 20
        thumbs = x[:, :bh * 12, :bw * 20].to(t.float32).reshape(B, 12, bh, 20, bw, 3).mean((2, 4))

        # phase correlation, as motion.spectrum + motion.shift (float64)
        g = x.to(t.float32) @ self.w709                                   # motion.gray (float32)
        g = ((g - g.mean((1, 2), keepdim=True)) * self.win32).to(t.float64)
        Fs = t.fft.rfft2(g)
        prev = t.cat([self.prev_F[None] if self.prev_F is not None else Fs[:1], Fs[:-1]])
        self.prev_F = Fs[-1]
        R = Fs * prev.conj()
        R = R / (R.abs() + 1e-12)
        r = t.fft.irfft2(R, s=(H, W))
        flat = r.reshape(B, -1).argmax(1)
        y, xx = flat // W, flat % W
        bi = t.arange(B, device=self.dev)
        c = r[bi, y, xx]
        lx, hx = r[bi, y, (xx - 1) % W], r[bi, y, (xx + 1) % W]
        ly, hy = r[bi, (y - 1) % H, xx], r[bi, (y + 1) % H, xx]

        cols = [v.cpu().numpy() for v in (lum_m, lum_s, sat_md, dark, bright, c, lx, hx, ly, hy)]
        y, xx = y.cpu().numpy(), xx.cpu().numpy()
        hists, thumbs = hists.cpu().numpy(), thumbs.to(t.float32).cpu().numpy()
        out = []
        for k in range(B):
            lm, ls, sm, dk, br, ck, lxk, hxk, lyk, hyk = (float(a[k]) for a in cols)
            if firsts[k]:
                dx = dy = 0.0
                peak = None
            else:
                ox, oy = motion._sub(lxk, ck, hxk), motion._sub(lyk, ck, hyk)
                X, Y = int(xx[k]), int(y[k])
                dx = X + ox if X <= W / 2 else X + ox - W
                dy = Y + oy if Y <= H / 2 else Y + oy - H
                peak = ck
            out.append({"stats": (lm, ls, sm, dk, br), "hist": hists[k], "thumb": thumbs[k],
                        "shift": (float(dx), float(dy), peak)})
        return out


def _median(t, v):
    """np.median: the mean of the two middle values for an even count."""
    n = v.shape[1]
    s = v.sort(1).values
    if n % 2:
        return s[:, n // 2].to(t.float64)
    return (s[:, n // 2 - 1].to(t.float64) + s[:, n // 2].to(t.float64)) / 2
