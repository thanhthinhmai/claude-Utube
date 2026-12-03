"""Step 6: the motion check. Pulls frame grids from a render, one sheet per shot (or per frame range), each frame
labelled, so a walk, a fall, a catch or a reversal can be read at a glance without scrubbing.

python <skill>/scripts/motiongrid.py <slug> [S3 S5 ...] [--video out/<slug>/<slug>-raw.mp4] [--step 2]
python <skill>/scripts/motiongrid.py <slug> --range 120:180
Writes out/<slug>/motion/<shot>.jpg (every segment of that shot, in order) or out/<slug>/motion/range-<a>-<b>.jpg

specs/050 US3: the video is decoded once per run (one ffmpeg, frames picked by number), not once per frame.
"""
import json
import os
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageDraw, ImageFont

W, H, COLS = 480, 270, 6


def spans(frames: list) -> list:
    """[(a, b, step)] runs of evenly spaced frames, so the ffmpeg pick expression stays short (one term per run)."""
    out = []
    for f in sorted(set(frames)):
        if out:
            a, b, st = out[-1]
            if a == b and f > a:
                out[-1] = (a, f, f - a)
                continue
            if f - b == st:
                out[-1] = (a, f, st)
                continue
        out.append((f, f, 1))
    return out


def stream(video: str, frames: list, w: int = W, h: int = H):
    """Yields (frame number, RGB image) for the wanted frames in order, from one decode of the video; one frame in
    memory at a time (a whole film is thousands of frames)."""
    want = sorted(set(frames))
    if not want:
        return
    terms = "+".join(f"eq(n\\,{a})" if a == b else f"between(n\\,{a}\\,{b})*not(mod(n-{a}\\,{st}))"
                     for a, b, st in spans(want))
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as fh:
        fh.write(f"select='{terms}',scale={w}:{h}")
        script = fh.name
    size = w * h * 3
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", video, "-/filter:v", script, "-fps_mode", "passthrough",
                          "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    got = 0
    try:
        for f in want:
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            got += 1
            yield f, Image.frombytes("RGB", (w, h), buf)
    finally:
        p.stdout.close()
        err = p.stderr.read().decode(errors="replace")
        p.stderr.close()
        p.wait()
        os.unlink(script)
    if got != len(want):
        raise RuntimeError(f"motiongrid: asked for {len(want)} frames, ffmpeg gave {got} {err.strip()[-200:]}")


def grab(video: str, frames: list, w: int = W, h: int = H) -> dict:
    """{frame number: RGB image} (for a few frames; a whole film goes through stream())."""
    return dict(stream(video, frames, w, h))


def font():
    try:
        return ImageFont.truetype('arial.ttf', 22)
    except OSError:
        return ImageFont.load_default(22)


def sheet(frames: list, images: dict, fnt) -> Image.Image:
    rows = (len(frames) + COLS - 1) // COLS
    out = Image.new('RGB', (COLS * W, rows * H))
    for i, f in enumerate(frames):
        out.paste(label(images[f], f, fnt), ((i % COLS) * W, (i // COLS) * H))
    return out


def label(im: Image.Image, f: int, fnt) -> Image.Image:
    im = im.copy()
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, 0, 64, 28], fill=(0, 0, 0))
    dr.text((5, 2), str(f), fill=(255, 255, 0), font=fnt)
    return im


def jobs_of(tl: dict, want: list, step: int, rng=None) -> list:
    if rng:
        a, b = rng
        return [(f'range-{a}-{b}', list(range(a, b + 1, step)))]
    jobs = []
    for s in tl['shots']:
        if want and s['id'] not in want:
            continue
        frames = []
        for g in tl['segments']:
            if g['shot'] == s['id']:
                frames += list(range(g['a'], g['b'], step))
        jobs.append((s['id'], frames))
    return jobs


def main(argv: list) -> int:
    from wi import ep_dir, out_dir
    slug, args = argv[0], argv[1:]

    def opt(name, default=None):
        return args[args.index(name) + 1] if name in args else default

    t0 = time.time()
    video = opt('--video', str(out_dir(slug) / f'{slug}-raw.mp4'))
    step = int(opt('--step', 2))
    tl = json.loads((ep_dir(slug) / 'timeline.json').read_text(encoding='utf-8'))
    out = out_dir(slug) / 'motion'
    out.mkdir(exist_ok=True)
    skip = {opt('--video'), opt('--step'), opt('--range')}
    want = [a for a in args if not a.startswith('--') and a not in skip]
    rng = tuple(map(int, opt('--range').split(':'))) if opt('--range') else None
    jobs = jobs_of(tl, want, step, rng)
    fnt = font()
    where, left, sheets = {}, [], {}
    for j, (name, frames) in enumerate(jobs):
        left.append(len(frames))
        for i, f in enumerate(frames):
            where.setdefault(f, []).append((j, i))
    n = 0
    for f, im in stream(video, list(where)):
        n += 1
        for j, i in where[f]:
            if j not in sheets:
                rows = (len(jobs[j][1]) + COLS - 1) // COLS
                sheets[j] = Image.new('RGB', (COLS * W, rows * H))
            sheets[j].paste(label(im, f, fnt), ((i % COLS) * W, (i // COLS) * H))
            left[j] -= 1
            if left[j] == 0:
                p = out / f'{jobs[j][0]}.jpg'
                sheets.pop(j).save(p, quality=85)
                print(p)
    print(f"motiongrid: {n} frames, {len(jobs)} sheets, {time.time() - t0:.0f} s")
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
