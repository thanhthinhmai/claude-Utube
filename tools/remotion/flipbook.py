"""Flipbooks of a Remotion film's shots for the Board (specs/073 US1, research R1).

Each shot gets 4–6 frames spread over it (default 5, `episode.json → board.frames`), drawn as stills on the GPU by
`remotion frames`, tiled left to right in one strip with the frame number under each tile: board/S#.jpg.
`board.frames: 1` is the still mode (model sheets, set sheets): one frame mid-shot at full width (1920 px).
A drawing that falls back to software stops with exit 3 (the owner decides, never a software Board).
"""
import json
import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHARES = {1: (0.5,), 4: (0.1, 0.37, 0.63, 0.9), 5: (0.08, 0.3, 0.5, 0.7, 0.92), 6: (0.06, 0.24, 0.42, 0.6, 0.78, 0.94)}
TILE_W = 480
STILL_W = 1920
LABEL_H = 22


class FlipError(Exception):
    def __init__(self, message: str, exit_code: int = 1):
        super().__init__(message)
        self.message, self._exit = message, exit_code

    def exit_code(self) -> int:
        return self._exit


def count(rm: dict) -> int:
    """Frames per flipbook: episode.json → board.frames (4–6, or 1 for still sheets), default 5."""
    try:
        ep = json.loads((Path(rm["dir"]) / "episode" / "episode.json").read_text(encoding="utf-8"))
        n = int((ep.get("board") or {}).get("frames") or 5)
    except (OSError, ValueError, TypeError, AttributeError):
        n = 5
    return 1 if n == 1 else min(6, max(4, n))


def frames_for(rm: dict, rows: list, n: int = None) -> dict:
    """{shot: [absolute frame numbers]} for rows [(shot, a, b)] (a ≤ f < b): distinct, inside the shot, in order."""
    n = n or count(rm)
    out = {}
    for s, a, b in rows:
        last = max(a, b - 1)
        fs = []
        for u in SHARES[n]:
            f = min(last, max(a, a + int(round(u * (b - a)))))
            if f not in fs:
                fs.append(f)
        out[s] = fs
    return out


def _draw(film: str, job: Path) -> dict:
    """The default drawer: `sh bin/studio remotion frames <film> <job>` (GPU stills, or frames cut from a fresh video)."""
    p = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "frames", film, str(job)],
                       capture_output=True, text=True, env=os.environ)
    if p.returncode:
        raise FlipError(f"remotion frames failed ({p.returncode}): {(p.stderr or p.stdout).strip()[-300:]}",
                        3 if p.returncode == 3 else 1)
    line = [x for x in p.stdout.splitlines() if x.startswith("{")]
    if not line:
        raise FlipError("remotion frames printed no result")
    return json.loads(line[-1])


def tile(files: list, labels: list, out: Path, w: int = TILE_W) -> None:
    from PIL import Image, ImageDraw
    ims = [Image.open(f).convert("RGB") for f in files]
    h = max(1, round(ims[0].height * w / ims[0].width))
    strip = Image.new("RGB", (w * len(ims) + 4 * (len(ims) - 1), h + LABEL_H), (24, 24, 28))
    dr = ImageDraw.Draw(strip)
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x = i * (w + 4)
        strip.paste(im.resize((w, h)), (x, 0))
        dr.text((x + 6, h + 5), lab, fill=(220, 220, 220))
    out.parent.mkdir(parents=True, exist_ok=True)
    strip.save(out, quality=86)


def build(film_dir: Path, rm: dict, rows: list, draw=None, say=print) -> dict:
    """Draw the flipbooks of rows [(shot, a, b)] into board/S#.jpg. Returns {shot: {"still", "frames"}}."""
    d = Path(film_dir)
    fps = rm["timeline"].get("fps") or 30
    n = count(rm)
    want = frames_for(rm, rows, n)
    w = STILL_W if n == 1 else TILE_W
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        job = {"out": str(tmp), "w": w,
               "frames": [{"key": f"{s}_{i}", "t": f / fps} for s, fs in want.items() for i, f in enumerate(fs)]}
        jp = tmp / "job.json"
        jp.write_text(json.dumps(job), encoding="utf-8")
        say(f"… drawing {len(job['frames'])} frame(s) of {len(want)} shot(s)")
        r = (draw or _draw)(d.name, jp)
        if r.get("mode") == "software":
            raise FlipError("the frames were drawn in software, not on the GPU: stop and ask the owner", 3)
        out = {}
        for s, fs in want.items():
            files = [tmp / f"{s}_{i}.jpg" for i in range(len(fs))]
            gone = [str(f.name) for f in files if not f.is_file()]
            if gone:
                raise FlipError(f"{s}: frames not drawn ({', '.join(gone)})")
            a = next(r0[1] for r0 in rows if r0[0] == s)
            tile(files, [f"{s} +{f - a}f  {f / fps:.2f}s" for f in fs], d / "board" / f"{s}.jpg", w)
            out[s] = {"still": f"board/{s}.jpg", "frames": fs}
    return out
