"""specs/072 US3: review the acting in motion, next to the reference.

`remotion acting <film> [--shots S1-S60] [--video F] [--no-label] [--probe-only]` writes films/<film>/out/acting/:
  probe.json   exact checks of the acting layer on the film's data (Node, the kit's own functions):
               SC-002 mouth open within 2 frames of every spoken word, shut outside the speaker's words;
               SC-003 the longest stretch without a visible change (head point moves < 2 px at scale 1, no blink,
                      dart, mouth or brow change) per named character;
               SC-004 the accent of each key with a `who`: wind-up ≥ 3 frames, overshoot on the key, settled ≤ 10.
  sbs.mp4      reference shot | our shot over the range, with the film's sound.
  flip-<S>-<k>.jpg  12 frames k−10…k+12 (every 2) around each key.
  sheets/      24 frames at 12 fps from the 2 s around each shot's middle: ours-<S>.jpg, ref-<v>_<S>.jpg.
  rates.json, report.md   face, mouth and pose changes per second, counted by the independent labeler (Opus,
               Read only) on the same kind of sheet for ours and the reference; a shot under 0.5 × the reference
               rate is flagged.
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

import film as F
import follow as FW
import refdata
from strip import ref_video

ROOT = Path(__file__).resolve().parents[2]
RM = Path(__file__).resolve().parent
ESBUILD = RM / "node_modules" / ".bin" / "esbuild"
SHEET_N, SHEET_FPS, TILE_W = 12, 6, 640


class ActError(Exception):
    def __init__(self, msg: str, code: int = 2):
        super().__init__(msg)
        self.code = code


def parse_shots(doc: dict, spec: str) -> list:
    """'S1-S60' or 'S3,S7' (or a mix) → shot ids in film order."""
    order = F.shots(doc)
    idx = {s: i for i, s in enumerate(order)}
    want = set()
    for part in [p.strip() for p in str(spec or "").split(",") if p.strip()]:
        if "-" in part:
            a, b = [x.strip() for x in part.split("-", 1)]
            if a not in idx or b not in idx:
                raise ActError(f"unknown shot in {part}")
            want.update(order[idx[a]: idx[b] + 1])
        else:
            if part not in idx:
                raise ActError(f"unknown shot {part}")
            want.add(part)
    return [s for s in order if s in want]


def out_dir(doc: dict) -> Path:
    d = F.out_dir(doc) / "acting"
    d.mkdir(parents=True, exist_ok=True)
    return d


def episode(doc: dict) -> dict:
    return json.loads((Path(doc["dir"]) / "episode" / "episode.json").read_text(encoding="utf-8"))


def uses_acting(doc: dict) -> bool:
    return F.uses_acting(doc)


# ---------------------------------------------------------------- probe (exact, Node)
PROBE = r"""
import { shotWords, speakerOf, mouthAt, blinkAt, dartAt, browAt, nodAt, breathAt, shiftAt, accentAt, hash } from '__KIT__/actface';
const IN = __DATA__;
const d = IN.d;
const out = { shots: {}, words: 0, late: [], openOutside: 0, still: [], keys: [], badKeys: [] };
const SC = 1; // scale for the head-point proxy (rig units ≈ px at scale 1)
for (const sh of IN.shots) {
  const sw = shotWords(d, sh.id);
  const names = new Set([...(d.speak?.[sh.id] ?? []).map((m) => m.who), ...(d.keys?.[sh.id] ?? []).filter((k) => k.who).map((k) => k.who)]);
  if (d.narration === 'hero') names.add(d.hero ?? 'you');
  const row = { words: sw.length, names: [...names], maxStill: {} };
  for (const name of names) {
    const own = sw.filter((x) => speakerOf(d, sh.id, x.i) === name);
    const m = []; for (let t = 0; t < sh.len; t++) m.push(mouthAt(t, own));
    for (const x of own) {
      out.words++;
      let ok = false; for (let t = x.f0; t <= Math.min(sh.len - 1, x.f0 + 2); t++) if (m[t] > 0) ok = true;
      if (!ok && x.f0 + 2 < sh.len) out.late.push(`${sh.id}:${x.w}@${x.f0}`);
    }
    for (let t = 0; t < sh.len; t++) if (m[t] > 0 && !own.some((x) => t >= x.f0 - 1 && t <= x.f1 + 1)) out.openOutside++;   // +1: drawn on twos
    // the longest stretch with no visible change: the head point (breath, shift lean, nod, accent) moves < 2 px over the
    // stretch, and no blink, dart, mouth or brow change happens in it
    const seed = hash(name);
    const ks = (d.keys?.[sh.id] ?? []).filter((k) => k.who === name).map((k) => k.frame);
    const head = (t) => {
      const F = sh.first + t;
      const b = breathAt(F, seed, d.fps), w = shiftAt(F, seed, d.fps), a = accentAt(t, ks);
      const tilt = w.tilt - w.dl * 0.12 - 2 * a;
      return { x: w.dl + Math.sin((tilt * Math.PI) / 180) * 300 + Math.sin(((b.head + nodAt(t, own)) * Math.PI) / 180) * 60,
               y: -(b.squash + 0.035 * a) * 300 };
    };
    let start = 0, best = 0, p0 = head(0);
    const ev = (t) => blinkAt(sh.first + t, seed, d.fps) !== blinkAt(sh.first + t - 1, seed, d.fps)
      || Math.abs(dartAt(sh.first + t, seed, d.fps) - dartAt(sh.first + t - 1, seed, d.fps)) > 0.05
      || m[t] !== m[t - 1] || Math.abs(browAt(t, own) - browAt(t - 1, own)) > 0.1;
    for (let t = 1; t < sh.len; t++) {
      const p = head(t);
      if (ev(t) || Math.hypot(p.x - p0.x, p.y - p0.y) * SC >= 2) { start = t; p0 = p; }
      best = Math.max(best, t - start);
    }
    row.maxStill[name] = best;
    if (best > d.fps) out.still.push(`${sh.id}:${name} ${(best / d.fps).toFixed(2)} s`);
  }
  for (const k of (d.keys?.[sh.id] ?? [])) {
    if (!k.who) continue;
    const a = []; for (let t = k.frame - 10; t <= k.frame + 12; t++) a.push(accentAt(t, [k.frame]));
    const wind = a.slice(0, 10).filter((x) => x > 0.3).length;
    const peak = a.indexOf(Math.min(...a.slice(8, 13)));
    const settled = a.slice(20).every((x) => Math.abs(x) < 0.05);
    const ok = wind >= 3 && peak === 10 && a[10] < -0.9 && settled;
    out.keys.push(`${sh.id}:${k.who}@${k.frame}`);
    if (!ok) out.badKeys.push(`${sh.id}:${k.who}@${k.frame}`);
  }
  out.shots[sh.id] = row;
}
console.log(JSON.stringify(out));
"""


def _run_node(code: str) -> dict:
    if not ESBUILD.is_file():
        raise ActError("Remotion is not installed: sh bin/studio deps remotion", 3)
    with tempfile.TemporaryDirectory(dir=RM) as td:
        entry = Path(td) / "entry.ts"
        entry.write_text(code.replace("__KIT__", str(RM / "kit")))
        out = Path(td) / "out.cjs"
        b = subprocess.run([str(ESBUILD), str(entry), "--bundle", "--format=cjs", "--platform=node", f"--outfile={out}",
                            "--log-level=error"], capture_output=True, text=True, cwd=RM, timeout=120)
        if b.returncode:
            raise ActError(f"probe build failed: {b.stderr[-400:]}", 1)
        r = subprocess.run(["node", str(out)], capture_output=True, text=True, cwd=RM, timeout=300)
        if r.returncode:
            raise ActError(f"probe failed: {r.stderr[-400:]}", 1)
        return json.loads(r.stdout)


def acting_data(doc: dict) -> dict:
    ep = Path(doc["dir"]) / "episode"
    e = episode(doc)
    words = json.loads((ep / "words.json").read_text(encoding="utf-8"))
    words = words.get("words", words) if isinstance(words, dict) else words
    tl = doc["timeline"]
    act = e.get("acting") or {}
    return {"fps": tl.get("fps") or 30, "shots": [{"id": s["id"], "first": s["first"], "len": s["len"]} for s in tl["shots"]],
            "words": [{"w": w["w"], "s": w["s"], "e": w["e"], "p": w.get("p", "")} for w in words],
            "keys": e.get("keys") or {}, "speak": e.get("speak") or {},
            "narration": act.get("narration", "off"), "hero": act.get("hero", "you")}


def validate(doc: dict, d: dict, shots: list) -> list:
    """Bad marks (data-model.md): who names must be known when the film lists them; ranges inside the shot."""
    errs = []
    names = set((episode(doc).get("acting") or {}).get("cast") or [])
    ids = {s["id"] for s in d["shots"]}
    for sid, marks in (d.get("speak") or {}).items():
        if sid not in ids:
            errs.append(f"speak: {sid} is not in the timeline")
            continue
        for m in marks:
            if names and m.get("who") not in names:
                errs.append(f"speak {sid}: unknown who {m.get('who')!r}")
            if not (0 <= int(m.get("from", -1)) <= int(m.get("to", -2))):
                errs.append(f"speak {sid}: from/to {m.get('from')}..{m.get('to')}")
    for sid, ks in (d.get("keys") or {}).items():
        for k in ks:
            if k.get("who") and names and k["who"] not in names:
                errs.append(f"keys {sid}: unknown who {k['who']!r}")
    return errs


def probe(doc: dict, shots: list) -> dict:
    d = acting_data(doc)
    errs = validate(doc, d, shots)
    if errs:
        raise ActError("bad acting marks:\n  " + "\n  ".join(errs[:20]), 2)
    want = set(shots)
    data = {"d": d, "shots": [s for s in d["shots"] if s["id"] in want]}
    r = _run_node(PROBE.replace("__DATA__", json.dumps(data)))
    r["ok"] = not r["late"] and not r["openOutside"] and not r["still"] and not r["badKeys"]
    (out_dir(doc) / "probe.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    return r


# ---------------------------------------------------------------- pictures (ffmpeg, CPU)
def _ff(args: list) -> None:
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def sheet(src: Path, t0: float, t1: float, out: Path) -> Path:
    """12 frames at 6 fps from the 2 s around the middle of [t0, t1] (the whole span when shorter), 4×3 tiles of
    640 px (in reading order), so faces are big enough to read frame by frame."""
    dur = min(2.0, max(0.1, t1 - t0))
    a = max(t0, (t0 + t1) / 2 - dur / 2)
    _ff(["-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", str(src), "-vf",
         f"fps={SHEET_FPS},scale={TILE_W}:-2,tpad=stop_mode=clone:stop={SHEET_N},"
         f"tile=4x3:padding=6:color=white",
         "-frames:v", "1", "-q:v", "3", str(out)])
    return out


def flipbook(src: Path, fps: float, f: int, out: Path) -> Path:
    """12 frames f−10 … f+12, every 2, 6×2 tiles (absolute frames of the film video)."""
    a = max(0, f - 10)
    _ff(["-ss", f"{a / fps:.4f}", "-t", f"{24 / fps:.4f}", "-i", str(src), "-vf",
         f"select='not(mod(n\\,2))',scale={TILE_W}:-2,tile=6x2:padding=4:color=white", "-vsync", "vfr",
         "-frames:v", "1", "-q:v", "3", str(out)])
    return out


def video_of(doc: dict, video=None) -> Path:
    if video:
        v = Path(video)
    else:
        c = [p for p in (F.final(doc), F.raw(doc)) if p.is_file()]
        if not c:
            raise ActError("no rendered video: render the film first, or give --video", 3)
        v = max(c, key=lambda p: p.stat().st_mtime)
    if not v.is_file():
        raise ActError(f"no video {v}", 3)
    return v


def pictures(doc: dict, shots: list, video: Path) -> dict:
    od = out_dir(doc)
    (od / "sheets").mkdir(exist_ok=True)
    fps = doc["timeline"].get("fps") or 30
    rows = {sid: (a0, b0) for sid, a0, b0 in F.ranges(doc, shots)}
    fol = FW.block(Path(doc["dir"]))
    e = episode(doc)
    made = {"ours": {}, "ref": {}, "flip": []}
    for sid in shots:
        a0, b0 = rows[sid]
        made["ours"][sid] = str(sheet(video, a0 / fps, b0 / fps, od / "sheets" / f"ours-{sid}.jpg"))
        ent = (fol.get("shots") or {}).get(sid) or {}
        if ent.get("ref"):
            v, rs = refdata.parse_ref(ent["ref"])
            r = refdata.shots(fol["set"], v).get(rs)
            if r:
                p = od / "sheets" / f"ref-{v}_{rs}.jpg"
                if not p.is_file():
                    sheet(ref_video(fol["set"], v), float(r["t0"]), max(float(r["t0"]) + 0.1, float(r["t1"]) - 0.1), p)
                made["ref"][sid] = {"ref": ent["ref"], "sheet": str(p)}
        for i, k in enumerate((e.get("keys") or {}).get(sid) or []):
            if isinstance(k.get("frame"), int):
                made["flip"].append(str(flipbook(video, fps, a0 + k["frame"], od / f"flip-{sid}-{i}.jpg")))
    return made


def sbs_with_sound(doc: dict, shots: list, video: Path) -> Path:
    import sbs as SB
    od = out_dir(doc)
    fps = doc["timeline"].get("fps") or 30
    rows = F.ranges(doc, shots)
    a0, b1 = rows[0][1], rows[-1][2]
    silent = SB.sbs(doc, od / "sbs-silent.mp4", video, shots)
    out = od / "sbs.mp4"
    _ff(["-i", str(silent), "-ss", f"{a0 / fps:.4f}", "-t", f"{(b1 - a0) / fps:.4f}", "-i", str(video),
         "-map", "0:v", "-map", "1:a?", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", str(out)])
    silent.unlink(missing_ok=True)
    return out


# ---------------------------------------------------------------- the labeler (Opus, Read only)
SYSTEM = """You describe cartoon frames, frame by frame, literally. Each image is a sheet of 12 consecutive
frames (6 per second, 2 seconds), left to right, top to bottom. Pick the MAIN character: the one whose face is
biggest. If no face is big enough to read, return main: null. For each of the 12 frames give that character's:
mouth: closed | half | open (open = a clearly open dark or light shape; a smile line or a still grin is closed);
eyes: open | half | shut, plus the gaze: left | centre | right (e.g. "open-left");
brows: none | low | mid | high;
head: a short code for the head's tilt and turn, the same code while it does not visibly change (e.g. "up-tilt-r");
body: a short code for the arms and torso pose, the same code while it does not visibly change (e.g. "arm-r-up").
Change a code only when you can see the change between two frames; do not guess motion you cannot see.
Answer only in the asked JSON."""
FRAME = {"type": "object", "properties": {k: {"type": "string"} for k in ("mouth", "eyes", "brows", "head", "body")},
         "required": ["mouth", "eyes", "brows", "head", "body"]}
SCHEMA = {"type": "object", "properties": {"sheets": {"type": "array", "items": {"type": "object", "properties": {
    "id": {"type": "string"}, "main": {"type": ["string", "null"]},
    "frames": {"type": "array", "items": FRAME}}, "required": ["id", "main", "frames"]}}}, "required": ["sheets"]}
PER_CALL = 6


def _label_call(items: list, timeout: int = 900) -> dict:
    import sys
    sys.path.insert(0, str(ROOT / "tools"))
    from filmcheck import editor, labeler, models
    prompt = "Read each sheet and describe its main character frame by frame:\n" + "\n".join(f"- id {i}: {p}" for i, p in items)
    args = [editor.claude_bin(), "-p", "--system-prompt", SYSTEM, "--tools", "Read", "--allowedTools", "Read",
            "--json-schema", json.dumps(SCHEMA), "--output-format", "json", "--no-session-persistence",
            "--model", models.current()]
    for _ in range(2):
        try:
            p = subprocess.run(args, input=prompt, capture_output=True, text=True, timeout=timeout,
                               env=labeler._env(), cwd=str(Path(items[0][1]).parent))
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ActError(f"the labeler did not finish: {e}", 3) from None
        try:
            out = json.loads(p.stdout or "{}")
        except ValueError:
            out = {}
        got = (out.get("structured_output") or {}).get("sheets")
        if isinstance(got, list):
            return {str(s.get("id")): {"main": s.get("main"), "frames": s.get("frames") or []} for s in got}
    raise ActError("the labeler did not answer in the asked form (twice)", 3)


def label(items: list) -> dict:
    """items: [(id, sheet path)] → {id: [characters]} (cached per sheet file in <dir>/labels.json)."""
    out = {}
    cache_f = {}
    todo = []
    for i, p in items:
        cf = Path(p).parent / "labels.json"
        if cf not in cache_f:
            try:
                cache_f[cf] = json.loads(cf.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                cache_f[cf] = {}
        key = f"{Path(p).name}:{int(Path(p).stat().st_mtime)}"
        if key in cache_f[cf]:
            out[i] = cache_f[cf][key]
        else:
            todo.append((i, p, cf, key))
    for k in range(0, len(todo), PER_CALL):
        part = todo[k:k + PER_CALL]
        got = _label_call([(i, p) for i, p, _, _ in part])
        for i, p, cf, key in part:
            out[i] = cache_f[cf][key] = got.get(i, {"main": None, "frames": []})
        for cf, c in cache_f.items():
            cf.write_text(json.dumps(c, indent=1), encoding="utf-8")
    return out


def rate(lab, secs: float = 2.0) -> dict:
    """Changes per second of the main character, counted from its frame-by-frame states (12 frames, 6 fps):
    mouth = mouth state changes; face = eyes or brows changes; pose = head or body code changes."""
    fr = (lab or {}).get("frames") or [] if isinstance(lab, dict) else []
    if not (lab or {}).get("main") or len(fr) < 2:
        return {"mouth": 0.0, "face": 0.0, "pose": 0.0, "total": 0.0, "n": 0}
    norm = lambda x: str(x or "").strip().lower()
    ch = lambda k: sum(1 for a, b in zip(fr, fr[1:]) if norm(a.get(k)) != norm(b.get(k)))
    m = ch("mouth")
    f = sum(1 for a, b in zip(fr, fr[1:]) if norm(a.get("eyes")) != norm(b.get("eyes")) or norm(a.get("brows")) != norm(b.get("brows")))
    p = sum(1 for a, b in zip(fr, fr[1:]) if norm(a.get("head")) != norm(b.get("head")) or norm(a.get("body")) != norm(b.get("body")))
    return {"mouth": round(m / secs, 2), "face": round(f / secs, 2), "pose": round(p / secs, 2),
            "total": round((m + f + p) / secs, 2), "n": 1}


def rates(doc: dict, made: dict) -> dict:
    items = [(f"ours-{s}", p) for s, p in made["ours"].items()] + \
            [(f"ref-{v['ref']}", v["sheet"]) for v in made["ref"].values()]
    seen, uniq = set(), []
    for i, p in items:
        if i not in seen:
            seen.add(i)
            uniq.append((i, p))
    lab = label(uniq)
    rows, flags = {}, []
    for s in made["ours"]:
        o = rate(lab.get(f"ours-{s}", []))
        rr = made["ref"].get(s)
        r = rate(lab.get(f"ref-{rr['ref']}", [])) if rr else None
        ratio = round(o["total"] / r["total"], 2) if r and r["total"] > 0 else None
        flag = ratio is not None and ratio < 0.5
        rows[s] = {"ours": o, "ref": r, "ref_shot": rr["ref"] if rr else None, "ratio": ratio, "flag": flag}
        if flag:
            flags.append(s)

    def med(key, side):
        xs = sorted(v[side][key] for v in rows.values() if v[side])
        return xs[len(xs) // 2] if xs else None
    summ = {side: {k: med(k, side) for k in ("mouth", "face", "pose", "total")} for side in ("ours", "ref")}
    both = [v for v in rows.values() if v["ref"]]
    summ["ratio_sum"] = round(sum(v["ours"]["total"] for v in both) / max(1e-9, sum(v["ref"]["total"] for v in both)), 2) if both else None
    summ["flags"] = flags
    res = {"shots": rows, "summary": summ}
    od = out_dir(doc)
    (od / "rates.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    lines = ["# Acting rates (changes per second of the main character, from frame-by-frame states on 2 s sheets at 6 fps)", "",
             "| shot | ours m/f/p | ref m/f/p | ref shot | ratio |", "|---|---|---|---|---|"]
    for s, v in rows.items():
        o, r = v["ours"], v["ref"]
        lines.append(f"| {s}{' ⚑' if v['flag'] else ''} | {o['mouth']}/{o['face']}/{o['pose']} | "
                     f"{(str(r['mouth']) + '/' + str(r['face']) + '/' + str(r['pose'])) if r else '—'} | {v['ref_shot'] or '—'} | {v['ratio'] if v['ratio'] is not None else '—'} |")
    lines += ["", f"Median ours: {summ['ours']} · reference: {summ['ref']} · ours/ref (sum): {summ['ratio_sum']}",
              f"Flagged (< 0.5 × reference): {', '.join(flags) or 'none'}"]
    (od / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return res


def review(doc: dict, shots: list, video=None, labels: bool = True, probe_only: bool = False) -> dict:
    if uses_acting(doc):
        res = {"probe": probe(doc, shots)}
    elif probe_only:
        raise ActError(f"{doc['slug']} does not use acting: wrap the episode with withActing (episode/index.tsx)", 2)
    else:
        res = {"probe": None}                       # a film without acting: rates only (a baseline)
    if probe_only:
        return res
    v = video_of(doc, video)
    res["pictures"] = pictures(doc, shots, v)
    res["sbs"] = str(sbs_with_sound(doc, shots, v))
    if labels:
        res["rates"] = rates(doc, res["pictures"])
    return res
