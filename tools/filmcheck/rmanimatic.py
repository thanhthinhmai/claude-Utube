"""specs/076 wave 2, R9 (FR-013–015): the Animatic of a Remotion film on the workflow v2.

One video of the whole film: every shot's key frame held for exactly the shot's frames (timeline.json), with the
approved voice (public/voice.wav) and the temp music the film already has (public/music.wav, never made anew) under it.
It is cheap (one picture per shot), so pacing and length are fixed before any motion is made. Key frames are drawn on
the GPU through `remotion frames` and kept per shot while the shot's code is the same.

Files: animatic/stills/S#.jpg, animatic/animatic.mp4, animatic/rm.json (sigs of the stills, fingerprint of the pacing, build key of the video),
animatic/rmnotes.json (notes at a second, each mapped to the shot playing then)."""
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from filmcheck import pins, shotnotes

ROOT = Path(__file__).resolve().parents[2]
DIR = "animatic"
VIDEO = f"{DIR}/animatic.mp4"
WIDTH = 960
MUSIC_DB = -16.0            # the temp bed under the voice
NOTES = pins.Book(f"{DIR}/rmnotes.json", "shots")


class AnimaticError(Exception):
    def __init__(self, message: str, code: str = "bad", exit_code: int = 1):
        super().__init__(message)
        self.message, self.code, self._exit = message, code, exit_code

    def exit_code(self) -> int:
        return self._exit


def applies(d: Path) -> bool:
    from filmcheck import workflow
    d = Path(d)
    return workflow.is_workflow(d) and workflow.version(d) >= 2


def _meta(d: Path) -> dict:
    p = Path(d) / DIR / "rm.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_meta(d: Path, m: dict) -> None:
    p = Path(d) / DIR / "rm.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    shotnotes.write_atomic(p, (json.dumps(m, indent=1) + "\n").encode())


def timeline(d: Path) -> dict:
    """{fps, total, shots: [{id, a, b, key}]} in film order."""
    from filmcheck import board
    tl = board.film(Path(d))["rm"]["timeline"]
    fps = int(tl.get("fps") or 30)
    meta = {s.get("id"): s for s in tl.get("shots") or [] if isinstance(s, dict)}
    shots = []
    for g in tl.get("segments") or []:
        a, b = int(g["a"]), int(g["b"])
        key = (meta.get(g["shot"]) or {}).get("key")
        key = int(key) if isinstance(key, (int, float)) and 0 <= key < b - a else (b - a) // 2
        shots.append({"id": g["shot"], "a": a, "b": b, "key": key})
    return {"fps": fps, "total": int(tl.get("total") or (shots[-1]["b"] if shots else 0)), "shots": shots}


def _sigs(d: Path) -> dict:
    from filmcheck import board
    return board.rm_sigs(board.film(Path(d)))


def _audio_files(d: Path, music: bool = True) -> list:
    pub = Path(d) / "public"
    return [p for p in (pub / "voice.wav", *([pub / "music.wav"] if music else [])) if p.is_file()]


def _pace(d: Path, sigs=None, music: bool = True) -> str:
    tl = timeline(d)
    h = hashlib.sha256(json.dumps({"tl": tl, **({"sigs": sigs} if sigs is not None else {})}, sort_keys=True).encode())
    for f in _audio_files(d, music):
        st = f.stat()
        h.update(f"{f.name}:{st.st_size}:{st.st_mtime_ns}".encode())
    return h.hexdigest()[:16]


def fingerprint(d: Path) -> str:
    """What the owner approves on the Animatic: the pacing (every shot's place and length, and the voice). A shot's
    drawing changing later (Camera, Actions, Board) does not ask for the pacing again, nor does the Sound step writing
    the film's real music over the temp bed (specs/081: public/music.wav made anew made the Animatic stale)."""
    return _pace(Path(d), music=False)


def build_key(d: Path) -> str:
    """What the video shows: the pacing and every shot's code (a changed shot redraws its key frame)."""
    return _pace(Path(d), _sigs(Path(d)))


def _draw(d: Path, rows: list, out: Path) -> None:
    """rows [(key, t seconds)] → out/<key>.jpg through `remotion frames` on the GPU (exit 3 = software)."""
    job = {"out": str(out), "w": WIDTH, "frames": [{"key": k, "t": t} for k, t in rows]}
    jp = out / "job.json"
    jp.write_text(json.dumps(job), encoding="utf-8")
    p = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "frames", str(Path(d).resolve()), str(jp)],
                       capture_output=True, text=True)
    if p.returncode:
        raise AnimaticError(f"remotion frames failed: {(p.stderr or p.stdout).strip()[-300:]}", "render",
                            3 if p.returncode == 3 else 1)
    line = [x for x in p.stdout.splitlines() if x.startswith("{")]
    r = json.loads(line[-1]) if line else {}
    if r.get("mode") == "software":
        raise AnimaticError("the key frames were drawn in software, not on the GPU: stop and ask the owner", "render", 3)


def _encode(d: Path, tl: dict, out: Path) -> None:
    """The slideshow: each still held for its shot's frames, voice + temp music, at the film's fps."""
    d = Path(d)
    fps = tl["fps"]
    st = d / DIR / "stills"
    with tempfile.TemporaryDirectory() as tmp:
        lst = Path(tmp) / "list.txt"
        rows = []
        for s in tl["shots"]:
            rows.append(f"file '{(st / (s['id'] + '.jpg')).resolve()}'\nduration {(s['b'] - s['a']) / fps:.6f}")
        rows.append(f"file '{(st / (tl['shots'][-1]['id'] + '.jpg')).resolve()}'")   # concat needs the last file twice
        lst.write_text("\n".join(rows) + "\n", encoding="utf-8")
        total = tl["total"] / fps
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
        auds = _audio_files(d)
        for a in auds:
            cmd += ["-i", str(a)]
        vf = f"fps={fps},scale={WIDTH}:-2,format=yuv420p"
        if len(auds) == 2:
            cmd += ["-filter_complex", f"[0:v]{vf}[v];[2:a]volume={MUSIC_DB}dB[m];[1:a][m]amix=inputs=2:duration=first:"
                                       f"normalize=0[a]", "-map", "[v]", "-map", "[a]"]
        elif len(auds) == 1:
            cmd += ["-vf", vf, "-map", "0:v", "-map", "1:a"]
        else:
            cmd += ["-vf", vf]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-c:a", "aac", "-b:a", "128k", "-t", f"{total:.3f}",
                str(out)]
        p = subprocess.run(cmd, capture_output=True, text=True)
        if p.returncode:
            raise AnimaticError(f"ffmpeg failed: {p.stderr.strip()[-300:]}")


def build(d: Path, draw=None, encode=None, say=print) -> dict:
    """Draw the key frames that changed, then the whole-film video. Returns {video, shots, drawn, seconds}."""
    d = Path(d)
    tl = timeline(d)
    if not tl["shots"]:
        raise AnimaticError("no shots in timeline.json yet (remotion wi plan)", "bad", 2)
    sigs = _sigs(d)
    meta = _meta(d)
    have = meta.get("stills") or {}
    st = d / DIR / "stills"
    st.mkdir(parents=True, exist_ok=True)
    want = [s for s in tl["shots"] if have.get(s["id"]) != sigs.get(s["id"]) or not (st / f"{s['id']}.jpg").is_file()]
    if want:
        say(f"key frames: {len(want)} of {len(tl['shots'])} shots")
        with tempfile.TemporaryDirectory() as tmp:
            (draw or _draw)(d, [(s["id"], (s["a"] + s["key"]) / tl["fps"]) for s in want], Path(tmp))
            for s in want:
                f = Path(tmp) / f"{s['id']}.jpg"
                if not f.is_file():
                    raise AnimaticError(f"{s['id']}: key frame not drawn", "render")
                shutil.copyfile(f, st / f"{s['id']}.jpg")
                have[s["id"]] = sigs.get(s["id"])
    out = d / VIDEO
    tmp_out = out.with_suffix(".tmp.mp4")
    (encode or _encode)(d, tl, tmp_out)
    tmp_out.replace(out)
    meta.update(stills={s["id"]: have.get(s["id"]) for s in tl["shots"]}, fingerprint=fingerprint(d), build_key=build_key(d),
                built_at=_now(), seconds=round(tl["total"] / tl["fps"], 2))
    _write_meta(d, meta)
    say(f"✓ {VIDEO} ({len(tl['shots'])} shots, {meta['seconds']} s, {len(want)} key frames drawn)")
    return {"video": VIDEO, "shots": len(tl["shots"]), "drawn": len(want), "seconds": meta["seconds"]}


def _now() -> str:
    from filmcheck import points
    return points.now()


def fresh(d: Path) -> bool:
    d = Path(d)
    return (d / VIDEO).is_file() and _meta(d).get("build_key") == build_key(d)


def _last_word(d: Path):
    """The end of the last spoken word in seconds, None when there are no word times."""
    try:
        return max(float(w["e"]) for w in json.loads((Path(d) / "episode" / "words.json").read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError):
        return None


def voice_seconds(d: Path):
    p = Path(d) / "public" / "voice.wav"
    if not p.is_file():
        return None
    try:
        import soundfile as sf
        i = sf.info(str(p))
        return i.frames / i.samplerate
    except Exception:          # noqa: BLE001 - no soundfile: ffprobe
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                           capture_output=True, text=True)
        try:
            return float(r.stdout.strip())
        except ValueError:
            return None


def problems(d: Path) -> list:
    """Why the Animatic cannot be approved now (FR-013, FR-015)."""
    d = Path(d)
    why = []
    if not (d / VIDEO).is_file():
        return [f"no animatic yet (sh bin/studio remotion animatic {d.name})"]
    if not fresh(d):
        why.append(f"the animatic is older than the shots, the timeline or the voice: build it again "
                   f"(sh bin/studio remotion animatic {d.name})")
    tl = timeline(d)
    vs = voice_seconds(d)
    # specs/088: silence after the last word may be cut (qc plan asks for a short tail); a spoken word may not
    if vs is not None and tl["total"] / tl["fps"] + 0.05 < min(vs, _last_word(d) or vs):
        why.append(f"the film ({tl['total'] / tl['fps']:.1f} s) is shorter than the voice ({vs:.1f} s)")
    n = sum(1 for _k, x in NOTES.all_notes(_notes(d)) if not x.get("done"))
    if n:
        why.append(f"{n} open Animatic note(s): send them to Claude first")
    return why


def _notes(d: Path) -> dict:
    try:
        return NOTES.load(Path(d))
    except pins.PinError:
        return NOTES.empty()


def shot_at(d: Path, t: float) -> str:
    """The shot playing at second t of the film (FR-014)."""
    tl = timeline(d)
    f = t * tl["fps"]
    for s in tl["shots"]:
        if s["a"] <= f < s["b"]:
            return s["id"]
    return tl["shots"][-1]["id"] if tl["shots"] else ""


def notes_base(d: Path) -> str:
    return NOTES.base(Path(d))


def note_add(d: Path, t: float, text: str, x=None, y=None, by: str = "owner", b: str = None, images=None) -> dict:
    from filmcheck import design
    d = Path(d)
    try:
        NOTES.check_base(d, b)
        try:
            t = max(0.0, float(t))
        except (TypeError, ValueError):
            raise AnimaticError("t: the second of the film the note is about", "bad", 2) from None
        tl = timeline(d)
        if t > tl["total"] / tl["fps"]:
            raise AnimaticError(f"t {t} is after the end of the film ({tl['total'] / tl['fps']:.1f} s)", "bad", 2)
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        imgs = list(images or [])
        if len(imgs) > shotnotes.MAX_IMAGES:
            raise AnimaticError(f"a note can have up to {shotnotes.MAX_IMAGES} pictures", "bad_image", 2)
        for im in imgs:
            if not design.image_path(d, im).is_file():
                raise AnimaticError(f"no picture {im}", "bad_image", 2)
        if imgs and not (text or "").strip():
            text = "(see the picture)"
        shot = shot_at(d, t)
        book = NOTES.load(d)
        n = NOTES.new(book, shot, by=by, t=round(t, 2), shot=shot, x=x, y=y, text=pins.text(text),
                      **({"images": imgs} if imgs else {}))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise AnimaticError(e.message, e.code, e.exit_code()) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        for key, n in NOTES.all_notes(NOTES.load(Path(d))):
            if n.get("id") == nid:
                NOTES.delete(Path(d), key, nid, b)
                return
    except pins.PinError as e:
        raise AnimaticError(e.message, e.code, e.exit_code()) from None
    raise AnimaticError(f"no note {nid}", "no_note", 2)


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(Path(d), nid, text, done, b)
    except pins.PinError as e:
        raise AnimaticError(e.message, e.code, e.exit_code()) from None


def notes_summary(d: Path) -> str:
    rows = [x for _k, x in NOTES.all_notes(_notes(d)) if not x.get("done")]
    return f"{len(rows)} Animatic note{'' if len(rows) == 1 else 's'} on: {', '.join(sorted({r['shot'] for r in rows}))}" if rows else ""


def summary(d: Path, pending: bool = False) -> dict:
    """The app's Animatic block: the video, the shots on the time line, notes."""
    from filmcheck import points
    d = Path(d)
    tl = timeline(d)
    fps = tl["fps"]
    m = _meta(d)
    st = points.state(d, "animatic", pending)
    return {"video": VIDEO if (d / VIDEO).is_file() else None, "built_at": m.get("built_at"), "fresh": fresh(d),
            "seconds": round(tl["total"] / fps, 2), "voice_seconds": voice_seconds(d),
            "shots": [{"id": s["id"], "t0": round(s["a"] / fps, 3), "t1": round(s["b"] / fps, 3)} for s in tl["shots"]],
            "state": st, "problems": problems(d), "fingerprint": fingerprint(d), "notes": _notes(d),
            "notes_base": notes_base(d), "summary": notes_summary(d)}
