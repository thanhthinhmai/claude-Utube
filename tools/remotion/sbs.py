"""specs/067 US2 (T015): a side-by-side video of a film and the reference it follows (research R5): per shot, the
reference shot (left, held on its last frame or cut to the film shot's length) beside the film shot (right), a label
bar on top with the set, the reference shot id and the film shot id (and the measured camera of both when
out/compare.json exists). Encodes only (ffmpeg, CPU); draws nothing in a browser. Own shots show black on the left."""
import json
import subprocess
import tempfile
from pathlib import Path

import film as F
import follow as FW
import refdata
from strip import ref_video

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(path: str, size: int):
    from PIL import ImageFont
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _desc(m: dict) -> str:
    if not m:
        return ""
    dx, dy = m.get("drift_px") or [0, 0]
    e = m.get("ease")
    return (f"{m.get('move')} {abs(float(m.get('zoom_pct') or 0)):.1f}% · ease {('%.2f' % e[1]) if e else '-'} · "
            f"drift {dx:+.0f},{dy:+.0f}px")


def label(path: Path, left: str, left2: str, right: str, right2: str) -> None:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1920, 140), (20, 20, 24))
    d = ImageDraw.Draw(img)
    f1, f2 = _font(FONT_B, 30), _font(FONT, 26)
    d.text((24, 14), left, font=f1, fill=(255, 210, 90))
    d.text((24, 70), left2, font=f2, fill=(235, 235, 235))
    d.text((984, 14), right, font=f1, fill=(120, 210, 255))
    d.text((984, 70), right2, font=f2, fill=(235, 235, 235))
    d.line([(960, 0), (960, 140)], fill=(80, 80, 90), width=3)
    img.save(path)


def sbs(doc: dict, out: Path = None, video: Path = None, shots=None) -> Path:
    """shots: only these film shots, in film order (specs/072 acting review); default all."""
    d = Path(doc["dir"])
    fol = FW.block(d)
    video = Path(video) if video else (F.final(doc) if F.final(doc).is_file() else F.raw(doc))
    if not video.is_file():
        raise FW.FollowError(f"no rendered video ({video.name}): render the film first, or give --video", 3)
    out = Path(out) if out else F.out_dir(doc) / f"{doc['slug']}-sbs.mp4"
    tl = doc["timeline"]
    fps = tl.get("fps") or 30
    cmp_ = {}
    try:
        cmp_ = {r["id"]: r for r in json.loads((F.out_dir(doc) / "compare.json").read_text(encoding="utf-8"))["shots"]}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    segs = [g for g in tl["segments"] if not shots or g["shot"] in set(shots)]
    if not segs:
        raise FW.FollowError("no shot of the film in the asked range", 2)
    vids, shots_of = {}, {}
    for seg in segs:
        ent = fol["shots"].get(seg["shot"]) or {}
        if ent.get("ref"):
            v, _ = refdata.parse_ref(ent["ref"])
            if v not in vids:
                vids[v] = ref_video(fol["set"], v)
                shots_of[v] = refdata.shots(fol["set"], v)
    parts = []
    with tempfile.TemporaryDirectory(prefix="sbs-") as td:
        for i, seg in enumerate(segs):
            sid, n = seg["shot"], seg["b"] - seg["a"]
            ent = fol["shots"].get(sid) or {}
            c = cmp_.get(sid) or {}
            lab = Path(td) / f"lab{i:03d}.png"
            if ent.get("ref"):
                v, rs = refdata.parse_ref(ent["ref"])
                rshot = shots_of[v].get(rs)
                if rshot is None:
                    raise FW.FollowError(f"{sid}: reference shot {ent['ref']} is not in shots.json")
                label(lab, f"REFERENCE  {fol['set']}  {ent['ref']}", _desc(c.get("ref_m")),
                      f"FILM  {sid}", _desc(c.get("film_m")))
                left = ["-ss", f"{float(rshot['t0']):.3f}", "-t", f"{float(rshot['t1']) - float(rshot['t0']):.3f}", "-i", str(vids[v])]
            else:
                label(lab, f"OWN SHOT  {sid}", "follows no reference shot", f"FILM  {sid}", "")
                left = ["-f", "lavfi", "-i", "color=c=black:s=960x540:r=30"]
            p = Path(td) / f"p{i:03d}.mp4"
            fc = (f"[0:v]scale=960:540,fps={fps},tpad=stop_mode=clone:stop={n},trim=end_frame={n},setpts=PTS-STARTPTS[l];"
                  f"[1:v]scale=960:540,fps={fps},trim=end_frame={n},setpts=PTS-STARTPTS[r];"
                  f"[l][r]hstack[v];[2:v]scale=1920:140[b];[b][v]vstack[o]")
            subprocess.run(["ffmpeg", "-y", "-v", "error", *left, "-ss", f"{seg['a'] / fps:.4f}", "-t", f"{(n + 1) / fps:.4f}", "-i", str(video), "-loop", "1", "-i", str(lab),
                            "-filter_complex", fc, "-map", "[o]", "-frames:v", str(n), "-r", str(fps), "-c:v", "libx264",
                            "-preset", "fast", "-crf", "24", "-pix_fmt", "yuv420p", str(p)], check=True)
            parts.append(p)
        lst = Path(td) / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)],
                       check=True)
    return out
