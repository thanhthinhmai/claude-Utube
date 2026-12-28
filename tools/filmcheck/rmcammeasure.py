"""specs/076 wave 2, R10: measure the real camera of each scene and say it in words beside Claude's plan (FR-018b).

3D films (withCam): from the probes of out/camera.json (065): travel in metres, height against the eye line, field of
view, the card nearest the frame centre. 2D films: N small frames per shot drawn on the GPU (or cut from a fresh video)
and tracked with camtrack (zoom %, drift px). The measure is compared with each shot's intent in camera-plan.json:
a mismatch locks the scene's approve until Claude fixes the camera or the words. A shot that shows a stage scene
(specs/086) is read from the scene's own camera."""
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from filmcheck import rmcamplan

ROOT = Path(__file__).resolve().parents[2]
N_FRAMES = 8          # frames per 2D shot (small, 640 px)
W2D = 640
TRAVEL_M = 0.15       # 3D: below this the camera does not travel
FOV_PCT = 8.0         # 3D: a field-of-view change above this is a zoom push/pull
EYE_M, EYE_TOL = 1.5, 0.25
ZOOM_PCT = 2.0        # 2D: camtrack's own still/zoom border
DRIFT_PX = 30.0
DRIFT_MAX = 400.0     # more than this inside one shot is a cut or a transition, not the camera (S11 of coin-flip: 544 px)
ZOOM_MAX = 60.0


class MeasureError(Exception):
    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.message, self.code = message, code


def path(d: Path) -> Path:
    return Path(d) / "camera" / "measure.json"


def load(d: Path) -> dict:
    try:
        return json.loads(path(d).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"scenes": {}}


def _timeline(d: Path) -> dict:
    from filmcheck import board
    t = board.film(Path(d))["rm"]["timeline"]
    segs = {g["shot"]: {"first": int(g["a"]), "len": int(g["b"]) - int(g["a"])} for g in t.get("segments") or []}
    return {"fps": t.get("fps") or 30, "shots": segs or {s["id"]: s for s in t["shots"]}}


# ---------- 3D ----------
def _shot3d(frames: list) -> dict:
    """The camera of one 3D shot from its probe frames [{cam: {pos, yaw, pitch, fov}, cards}]."""
    if len(frames) < 2:
        return {}
    a, b = frames[0]["cam"], frames[-1]["cam"]
    dx, dy, dz = (b["pos"][i] - a["pos"][i] for i in range(3))
    yaw = (b.get("yaw") or 0) - (a.get("yaw") or 0)
    fov = ((a.get("fov") or 1) - (b.get("fov") or 1)) / (a.get("fov") or 1) * 100      # + = narrower = push
    flat = math.hypot(dx, dz)
    ys = [f["cam"]["pos"][1] for f in frames]
    y = sum(ys) / len(ys)
    height = "low" if y < EYE_M - EYE_TOL else "high" if y > EYE_M + EYE_TOL else "eye"
    move, d = "still", ""
    # in the camera's own frame: forward is -z rotated by yaw (065 cam3d: yaw 0 looks down +z)
    th = math.radians(a.get("yaw") or 0)
    fwd = dx * math.sin(th) + dz * math.cos(th)
    side = dx * math.cos(th) - dz * math.sin(th)
    if flat >= TRAVEL_M or abs(dy) >= TRAVEL_M:
        if abs(dy) > max(abs(fwd), abs(side)):
            move, d = "crane", "up" if dy > 0 else "down"
        elif abs(fwd) >= abs(side):
            move, d = ("push", "in") if fwd > 0 else ("pull", "out")
        else:
            move, d = ("orbit" if abs(yaw) > 15 else "rail"), ("right" if side > 0 else "left")
    elif abs(fov) >= FOV_PCT:
        move, d = ("push", "in") if fov > 0 else ("pull", "out")
    elif abs(yaw) > 8:
        move, d = "pan", "right" if yaw > 0 else "left"
    look = _look(frames)
    return {"move": move, "dir": d, "height": height, "look": look, "travel_m": round(flat, 2), "dy_m": round(dy, 2),
            "zoom_pct": round(fov, 1), "y_m": round(y, 2)}


def _look(frames: list):
    """The card nearest the frame centre in most frames (065 probes carry each card's name when it has one)."""
    votes = {}
    for f in frames:
        best = None
        for c in f.get("cards") or []:
            sx = c.get("sx")
            if sx is None:
                continue
            dist = abs(float(sx) - 0.5)
            if best is None or dist < best[0]:
                best = (dist, c.get("name") or f"card {c.get('i')}")
        if best:
            votes[best[1]] = votes.get(best[1], 0) + 1
    return max(votes, key=votes.get) if votes else None


def measure_3d(d: Path, shots: list) -> dict:
    try:
        cj = json.loads((Path(d) / "out" / "camera.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise MeasureError(f"no out/camera.json yet: sh bin/studio remotion camcheck {Path(d).name}", 2) from None
    by = {}
    for f in cj.get("frames") or []:
        by.setdefault(f.get("shot"), []).append(f)
    return {s: _shot3d(by.get(s) or []) for s in shots}


def board_3d(d: Path, k: str, shots: list) -> str:
    """The 4-panel camera board (065 camboard: path from above, 3D layout, film, height timeline) of one scene, half
    size, on the GPU: camera/board/<K>.mp4. Exit 3 of the render = software: stop and ask."""
    segs = {g["shot"]: g for g in board_timeline(d)}
    f0 = min(int(segs[s]["a"]) for s in shots)
    f1 = max(int(segs[s]["b"]) for s in shots) - 1
    rel = f"camera/board/{k}.mp4"
    d = Path(d).resolve()                     # remotion finds a film by name under ./films (a job's own folder)
    p = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "camboard", d.name,
                        "--from", str(f0), "--to", str(f1), "--scale", "0.5", "--out", str(d / rel)],
                       capture_output=True, text=True, cwd=str(d.parent.parent))
    if p.returncode:
        raise MeasureError(f"remotion camboard failed: {(p.stderr or p.stdout).strip()[-300:]}", 3 if p.returncode == 3 else 1)
    return rel


# ---------- stage scenes (specs/086) ----------
def measure_stage(d: Path, shots: list) -> dict:
    """{shot: its camera} of the shots that show a stage scene: the camera itself, read from the solved scene, so
    nothing is tracked. A scene whose pictures no longer show its code stops: the words would be about another film."""
    sys.path.insert(0, str(ROOT / "tools" / "remotion"))
    import film as F
    import stagegrammar
    import stageshots
    doc = F.load(Path(d))
    mine = [s for s in shots if s in stageshots.files(doc)]
    if not mine:
        return {}
    try:
        old = [s for s in mine if stageshots.stale(doc, s)]
        if old:
            raise MeasureError(f"{', '.join(old)}: the pictures are not of the scene as it is now: {stageshots.command(doc, old)} --draft", 2)
        out = stageshots.out_dir(doc)
        stageshots.solve(doc, stageshots._scenes(doc, mine), out, None, lambda *_: None)
    except F.RmError as e:
        raise MeasureError(e.message) from None
    lens = {s["id"]: int(s.get("len") or s.get("frames") or 1) for s in doc["timeline"]["shots"]}
    res = {}
    for s in mine:
        sc = stageshots.scene(out, s)
        rows = sc["rows"][:max(2, lens.get(s, len(sc["rows"])))]
        m = _shot3d([_probe(r) for r in rows])
        if m:
            a = stagegrammar.look(sc, len(rows) // 2)["angle"]
            m["height"] = {"top": "high", "ots": None}.get(a, a)
            m["reliable"] = True
        res[s] = m
    return res


def _probe(row: dict) -> dict:
    """A frame of a stage scene (x right, y away, z up; metres) as a probe of _shot3d (x, up, away)."""
    from filmcheck import blocking as bk
    c = row["cam"]
    p, q = c["pos"], c["look"]
    dx, dy, dz = (q[i] - p[i] for i in range(3))
    v = bk.View("cam", p, q, c["lens"])
    cards = []
    for n, f in row["figs"].items():
        h = v.project(f["world"]["head"])
        if h and 0 <= h[0] <= 1920 and f["view"] != "back":
            cards.append({"name": n, "sx": h[0] / 1920})
    return {"cam": {"pos": [p[0], p[2], p[1]], "yaw": math.degrees(math.atan2(dx, dy)) if math.hypot(dx, dy) > 1e-3 else 0.0,
                    "pitch": math.degrees(math.atan2(dz, math.hypot(dx, dy))), "fov": math.degrees(2 * math.atan(18 / c["lens"]))}, "cards": cards}


def board_timeline(d: Path) -> list:
    from filmcheck import board
    return board.film(Path(d))["rm"]["timeline"].get("segments") or []


# ---------- 2D ----------
def _draw(d: Path, rows: list, out: Path) -> dict:
    """rows [(key, t)] → files out/<key>.jpg through `remotion frames` (GPU, or a fresh video). Exit 3 = software."""
    job = {"out": str(out), "w": W2D, "frames": [{"key": k, "t": t} for k, t in rows]}
    jp = out / "job.json"
    jp.write_text(json.dumps(job), encoding="utf-8")
    p = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "frames", str(Path(d).resolve()), str(jp)],
                       capture_output=True, text=True)
    if p.returncode:
        raise MeasureError(f"remotion frames failed: {(p.stderr or p.stdout).strip()[-300:]}", 3 if p.returncode == 3 else 1)
    line = [x for x in p.stdout.splitlines() if x.startswith("{")]
    r = json.loads(line[-1]) if line else {}
    if r.get("mode") == "software":
        raise MeasureError("the frames were drawn in software, not on the GPU: stop and ask the owner", 3)
    return r


def _track(files: list) -> dict:
    sys.path.insert(0, str(ROOT / "tools" / "style-learn"))
    import numpy as np
    from PIL import Image
    from sl import camtrack
    fr = np.stack([np.asarray(Image.open(f).convert("L").resize((camtrack.RW, camtrack.RH))) for f in files])
    out = camtrack.track(fr.astype(np.uint8))
    out["view"] = view_path(camtrack, fr.astype(np.uint8))
    return out


def view_path(camtrack, frames) -> dict:
    """Where the camera frame is at each measured moment, drawn on one picture of the shot (the app's "Bố cục 2D"):
    {ref: "a"|"b", rects: [[x0, y0, x1, y1] in fractions of the picture]}. A push is drawn on the first frame (the view
    shrinks inside it), a pull on the last (the first view sits inside it)."""
    import numpy as np
    cv2 = camtrack._cv()
    Ts, T = [np.eye(3)], np.eye(3)
    for a, b in zip(frames[:-1], frames[1:]):
        M, _k = camtrack._pair(cv2, a, b)
        if M is not None:
            T = M @ T
        Ts.append(T.copy())
    W, H = camtrack.RW, camtrack.RH
    box = np.array([[0, 0, 1], [W, 0, 1], [W, H, 1], [0, H, 1]], float).T
    ref = 0 if camtrack._scale(Ts[-1]) >= 1 else len(Ts) - 1
    rects = []
    for Ti in Ts:
        try:
            c = Ts[ref] @ np.linalg.inv(Ti) @ box
        except np.linalg.LinAlgError:
            c = box
        xs, ys = c[0] / c[2], c[1] / c[2]
        rects.append([round(float(xs.min()) / W, 4), round(float(ys.min()) / H, 4),
                      round(float(xs.max()) / W, 4), round(float(ys.max()) / H, 4)])
    return {"ref": "a" if ref == 0 else "b", "rects": rects}


def measure_2d(d: Path, shots: list, draw=None, track=None) -> dict:
    tl = _timeline(d)
    fps = tl["fps"]
    rows, keys, ts_of = [], {}, {}
    for s in shots:
        sh = tl["shots"][s]
        a, n = int(sh["first"]), int(sh.get("len") or sh.get("frames") or 1)
        k = max(2, min(N_FRAMES, n))
        ts = [(a + round(i * (n - 1) / (k - 1))) / fps for i in range(k)]
        keys[s] = [f"{s}_{i}" for i in range(k)]
        ts_of[s] = [x - a / fps for x in ts]
        rows += list(zip(keys[s], ts))
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (draw or _draw)(d, rows, tmp)
        for s in shots:
            files = [tmp / f"{k}.jpg" for k in keys[s]]
            if not all(f.is_file() for f in files):
                out[s] = {"error": "frames not drawn"}
                continue
            keep = Path(d) / "camera" / "frames"     # the first and last frame, shown beside the words on the app
            keep.mkdir(parents=True, exist_ok=True)
            import shutil
            shutil.copyfile(files[0], keep / f"{s}-a.jpg")
            shutil.copyfile(files[-1], keep / f"{s}-b.jpg")
            for i, f in enumerate(files):           # every measured frame, for the film panel of the board
                shutil.copyfile(f, keep / f"{s}-{i}.jpg")
            t = (track or _track)(files)
            z, dr = float(t.get("zoom_pct") or 0), t.get("drift_px") or [0, 0]
            move, dd = "still", ""
            if abs(z) >= ZOOM_PCT:
                move, dd = ("push", "in") if z > 0 else ("pull", "out")
            elif math.hypot(*dr) >= DRIFT_PX:
                horiz = abs(dr[0]) >= abs(dr[1])
                move = "pan" if horiz else "tilt"
                dd = ("right" if dr[0] > 0 else "left") if horiz else ("down" if dr[1] > 0 else "up")
            # a cut, a wipe or a big move of the actors inside the shot: the track follows the picture, not the camera
            ok = t.get("reliable", True) is not False and math.hypot(*dr) <= DRIFT_MAX and abs(z) <= ZOOM_MAX
            out[s] = {"move": move, "dir": dd, "height": None, "look": None, "zoom_pct": round(z, 1),
                      "drift_px": [round(dr[0]), round(dr[1])], "reliable": ok,
                      "a": f"camera/frames/{s}-a.jpg", "b": f"camera/frames/{s}-b.jpg",
                      "frames": [f"camera/frames/{s}-{i}.jpg" for i in range(len(files))],
                      "t": [round(x, 3) for x in ts_of[s]], "view": t.get("view")}
    return out


# ---------- words and comparison ----------
MOVE_VI = {"still": "máy đứng yên", "push": "đẩy vào", "pull": "lùi ra", "pan": "lia", "tilt": "nghiêng",
           "track": "đi theo", "rail": "đi ngang", "orbit": "lượn quanh", "crane": "nâng/hạ"}
DIR_VI = {"left": "sang trái", "right": "sang phải", "up": "lên", "down": "xuống", "in": "", "out": ""}
HEIGHT_VI = {"low": "máy thấp", "eye": "ngang tầm mắt", "high": "máy cao"}


def _n(x: float, unit: str) -> str:
    return f"{x:.1f}".replace(".", ",") + f" {unit}"


def words(m: dict) -> str:
    if not m or m.get("error"):
        return (m or {}).get("error") or "chưa đo"
    if m.get("reliable") is False:
        return "không đo được (hình đổi trong shot: cắt, chuyển cảnh hay người chiếm khung)"
    parts = [MOVE_VI.get(m["move"], m["move"]) + (f" {DIR_VI[m['dir']]}" if DIR_VI.get(m.get("dir") or "") else "")]
    if m.get("travel_m"):
        parts.append(_n(m["travel_m"], "m"))
    if m.get("dy_m") and abs(m["dy_m"]) >= 0.1:
        parts.append(("nâng " if m["dy_m"] > 0 else "hạ ") + _n(abs(m["dy_m"]), "m"))
    if m.get("zoom_pct") and abs(m["zoom_pct"]) >= 1:
        parts.append(f"zoom {m['zoom_pct']:+.0f} %".replace(".", ","))
    if m.get("drift_px") and math.hypot(*m["drift_px"]) >= 10:
        parts.append(f"trôi {round(math.hypot(*m['drift_px']))} px")
    if m.get("height"):
        parts.append(HEIGHT_VI[m["height"]])
    if m.get("look"):
        parts.append(f"nhìn vào {m['look']}")
    return ", ".join(parts)


# moves that read the same on a flat picture: a 2D measure sees a rail as a pan, a crane as a tilt
SAME_2D = {"rail": "pan", "track": "pan", "orbit": "pan", "crane": "tilt"}


def mismatch(intent: dict, m: dict, flat: bool) -> list:
    """[(field, plan, measured)] where the measure contradicts the plan (FR-018b)."""
    if not intent or not m or m.get("error") or m.get("reliable") is False:
        return []
    out = []
    want, got = intent.get("move"), m.get("move")
    if flat:
        want = SAME_2D.get(want, want)
    if want != got and not (want in ("track",) and got in ("rail", "push", "pull")):
        out.append(("move", intent.get("move"), got))
    elif (intent.get("dir") or "") and m.get("dir") and intent["dir"] != m["dir"] and want not in ("still",):
        out.append(("dir", intent["dir"], m["dir"]))
    if not flat and intent.get("height") and m.get("height") and intent["height"] != m["height"]:
        out.append(("height", intent["height"], m["height"]))
    if not flat and intent.get("look") and m.get("look") and str(intent["look"]).lower() not in str(m["look"]).lower():
        out.append(("look", intent["look"], m["look"]))
    return out


def run(d: Path, scenes: list = None, draw=None, track=None, say=print, board3d=None) -> dict:
    """Measure the named scenes (default every scene of the plan) into camera/measure.json."""
    from filmcheck import board, shotnotes
    d = Path(d)
    plan = rmcamplan.load(d)
    if not plan["scenes"]:
        raise MeasureError(f"no camera plan: sh bin/studio remotion camera scenes {d.name} --write, then write the words", 2)
    want = scenes or list(plan["scenes"])
    flat = not rmcamplan.is_3d(d)
    shots = [s for k in want for s in plan["scenes"][k]["shots"]]
    stage = measure_stage(d, shots) if flat else {}
    got = measure_2d(d, shots, draw, track) if flat else measure_3d(d, shots)
    for s, m in stage.items():                                # the pictures of the 2D measure, the camera of the scene
        got[s] = {k: v for k, v in (got.get(s) or {}).items() if k in ("a", "b", "frames", "t", "view")} | m
    doc = load(d)
    doc["flat"] = flat
    sigs = board.rm_sigs(board.film(d))
    for k in want:
        sc = plan["scenes"][k]
        rows, bad = {}, []
        for s in sc["shots"]:
            m = dict(got.get(s) or {})
            m["words"] = words(m)
            m["sig"] = sigs.get(s)
            rows[s] = m
            bad += [{"shot": s, "field": f, "plan": p, "measured": v,
                     "why": f"{s}: {f} trong kế hoạch là {p!r}, đo được {v!r}"}
                    for f, p, v in mismatch(rmcamplan.intents(sc).get(s) or {}, m, flat and s not in stage)]
        clip = None
        if not flat:
            clip = (board3d or board_3d)(d, k, sc["shots"])
        doc["scenes"][k] = {"shots": rows, "mismatch": bad, "board": clip,
                            "words": "; ".join(f"{s}: {rows[s]['words']}" for s in sc["shots"])}
        say(f"{'✗' if bad else '✓'} {k} ({len(sc['shots'])} shots)" + (f" · {len(bad)} mismatch" if bad else ""))
        for b in bad:
            say(f"    {b['shot']}: {b['field']} plan {b['plan']!r}, measured {b['measured']!r}")
    path(d).parent.mkdir(parents=True, exist_ok=True)
    shotnotes.write_atomic(path(d), (json.dumps(doc, indent=1, ensure_ascii=False) + "\n").encode())
    return doc


def fresh(d: Path, k: str, doc: dict = None) -> bool:
    """The scene's measure is of the current shots (their signatures did not change)."""
    from filmcheck import board
    doc = doc or load(Path(d))
    row = (doc.get("scenes") or {}).get(k)
    if not row:
        return False
    sigs = board.rm_sigs(board.film(Path(d)))
    return all(r.get("sig") == sigs.get(s) for s, r in row["shots"].items())
