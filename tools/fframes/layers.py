"""Transparent pictures by fframes (specs/086): the drawing program writes no alpha, so every sheet is drawn on black and
on white; where the two differ the sheet is see-through. Nothing of src/main.rs changes."""
import gzip
import os
import shutil
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import ff


def _ends(job: Path, sheets: list, size, workers: int) -> None:
    """sheets: [Path of the svg body]; writes the black and the white frame of each."""
    def one(a):
        i, src = a
        body = src.read_text(encoding="utf-8")
        for q, bg in enumerate(("#000000", "#ffffff")):
            with gzip.open(job / "svg" / f"f{2 * i + q:06}.svg.gz", "wt", compresslevel=1, encoding="utf-8") as h:
                h.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]}" height="{size[1]}" viewBox="0 0 {size[0]} {size[1]}">'
                        f'<rect width="{size[0]}" height="{size[1]}" fill="{bg}"/>{body}</svg>')
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, enumerate(sheets)))


def split(black, white):
    """(colour, alpha) of one pair, as BGRA uint8: straight colours, for a card that is lit by itself."""
    import numpy as np
    b, w = black.astype(np.float32), white.astype(np.float32)
    al = np.clip(255 - (w - b).mean(2), 0, 255)
    c = np.where(al[..., None] > 0, b * 255 / np.maximum(al, 1)[..., None], 0)
    return np.dstack([np.clip(c, 0, 255), al]).round().astype(np.uint8)


def draw(sheets: list, size, workers: int = 6, on_done=None) -> int:
    """sheets: [(svg body file, [(png to write, x, y, w, h)])], each of `size` (a size built into studio-ff: 1920x1080 or
    1080x1920). Draws them all in one run of the GPU; the number of pictures."""
    if not sheets:
        return 0
    import cv2
    import numpy as np
    ff.probe()                                             # FFError("software") when there is no GPU
    job = ff.win_dir() / "jobs" / f"layers-{uuid.uuid4().hex[:8]}"
    (job / "svg").mkdir(parents=True)
    try:
        _ends(job, [s for s, _ in sheets], size, workers)
        n, out = 2 * len(sheets), job / "o.mov"
        ff.run_job({"width": size[0], "height": size[1], "fps": 30, "frames": ff.to_win(job / "svg"), "fonts": ff.to_win(ff.fonts_dir()),
                    "encoder": "png", "cq": 17, "total": n, "clips": [{"name": "o", "from": 0, "to": n - 1, "out": ff.to_win(out)}]},
                   job / "job.json")
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(out), "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
        n_bytes, made = size[0] * size[1] * 3, 0

        def save(b, w, parts):
            b, w = (np.frombuffer(v, np.uint8).reshape(size[1], size[0], 3) for v in (b, w))
            for to, x, y, cw, ch in parts:
                Path(to).parent.mkdir(parents=True, exist_ok=True)
                tmp = f"{to}.part.png"
                if not cv2.imwrite(tmp, split(b[y:y + ch, x:x + cw], w[y:y + ch, x:x + cw]), [cv2.IMWRITE_PNG_COMPRESSION, 1]):
                    raise ff.FFError("check", f"cannot write {to}")
                os.replace(tmp, to)
            return len(parts)
        with ThreadPoolExecutor(workers) as ex:
            todo = []
            for _, parts in sheets:
                b, w = p.stdout.read(n_bytes), p.stdout.read(n_bytes)
                if len(b) < n_bytes or len(w) < n_bytes:
                    raise ff.FFError("check", "studio-ff wrote fewer sheets than asked")
                todo.append(ex.submit(save, b, w, parts))
                if len(todo) > 2 * workers:
                    made += todo.pop(0).result()
                    if on_done:
                        on_done(made)
            made += sum(t.result() for t in todo)
        p.stdout.close()
        p.wait()
        return made
    finally:
        shutil.rmtree(job, ignore_errors=True)
