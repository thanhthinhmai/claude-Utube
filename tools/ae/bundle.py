"""The jsx bundle of one AE build request (specs/032 contracts/film-ae.md).

bundle.tar holds kit/*.jsx (the studio's shared kit), ae/<ae_files> (the film's own shots), data/ (the film's data:
measured camera moves, snaps), bundle.json and entry.jsx. entry.jsx sets CU.WORK to the folder it runs in, so the
same bundle runs from any work folder on Windows or macOS.

specs/034: the bundle also carries every locked rig version the film's cast/cast.json names plus the newest one
(kit/rigs/<family>/v<N>/), and entry.jsx defines CU.rig(id), CU.CAST (the film's characters) and CU.char(id, o), so a
shot always draws a character with the rig version and spec that were approved. sheet=… builds the cast sheet
(kit/castsheet.jsx) instead of the film's shots; layers=… (specs/038 T044) draws the cast layers of Blender shots
(kit/castlayer.jsx, data/layers.json), one transparent AVI per job, instead of the film's shots."""
import io
import json
import os
import tarfile
from pathlib import Path

from ae import film as filmdoc
from ae import rigs

KIT = Path(__file__).resolve().parent / "kit"
KIT_FILES = ("lib.jsx", "chars.jsx", "scene.jsx", "persp.jsx", "motion.jsx", "build_core.jsx")
SHEET_FILE = "castsheet.jsx"
SHEET_DATA = "data/cast_sheet.json"
LAYER_FILE = "castlayer.jsx"
LAYER_DATA = "data/layers.json"
CAMERA_DATA = "data/camera.json"                 # specs/039: shot_plan.<S>.camera of the bundled shots
PROJ = "build.aep"
MAX_DATA = 50 * 1024 * 1024


def cast_doc(film_dir) -> dict:
    p = Path(film_dir) / "cast" / "cast.json"
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
        return doc if isinstance(doc, dict) and isinstance(doc.get("characters"), list) else {"characters": []}
    except (OSError, ValueError):
        return {"characters": []}


def rig_ids(cast: dict, extra=()) -> list:
    """Locked rig versions to carry: the ones the cast names (and extra), plus the newest of each family."""
    want = {c.get("rig") for c in cast.get("characters", []) if isinstance(c, dict)} | set(extra)
    fams = {rigs.parse(r)[0] for r in want if r and rigs.RIG_ID.fullmatch(r)} | {"ball"}
    want |= {rigs.latest(f) for f in fams}
    out = []
    for r in want:
        if not r or not rigs.RIG_ID.fullmatch(r):
            continue
        if not rigs.is_locked(r):
            raise filmdoc.FilmError("bad_rig", f"rig {r} is not in tools/ae/rigs.lock")
        out.append(r)
    return sorted(out, key=rigs.parse)


def rig_file(rig_id: str) -> str:
    fam, n = rigs.parse(rig_id)
    return f"rigs/{fam}/v{n}/{fam}.jsx"


def cast_js(cast: dict) -> str:
    """CU.CAST: {id: {rig, kind, spec | members, name}} of the film (approved data only, no notes)."""
    out = {}
    for c in cast.get("characters", []):
        if isinstance(c, dict) and isinstance(c.get("id"), str):
            out[c["id"]] = {k: c.get(k) for k in ("rig", "kind", "spec", "members", "name") if c.get(k) is not None}
    return json.dumps(out, ensure_ascii=False)


RIG_JS = """CU._rig = {};
CU.rig = function (id) { if (!CU.RIGS || !CU.RIGS[id]) { throw new Error("rig " + id + " is not in this bundle"); } return CU._rig[id] || (CU._rig[id] = CU.RIGS[id](CU)); };
CU.mergeSpec = function (a, b) { var o = {}, k; for (k in a) { if (a.hasOwnProperty(k)) { o[k] = a[k]; } } for (k in (b || {})) { if (b.hasOwnProperty(k)) { o[k] = b[k]; } } return o; };
// CU.char(id, o): a character of cast/cast.json drawn with its own rig version and spec (o: name, dur, view, keys, …;
// o.member = index for a group). Returns what the rig's make() returns ({comp, ctrl, …}).
CU.char = function (id, o) {
  var c = CU.CAST[id]; if (!c) { throw new Error("no character " + id + " in cast/cast.json"); }
  var spec = c.kind === "group" ? c.members[(o && o.member) || 0] : (c.spec || {});
  var p = CU.mergeSpec(spec, o); if (!p.name) { p.name = id; }
  if (p.hat && p.hat.kind === "none") { p.hat = null; }
  return CU.rig(c.rig).make(p);
};"""


def entry_text(doc: dict, shots: list, film_name: str, proj: str = PROJ, rig_list=(), cast: dict = None,
               sheet: bool = False, draft: bool = False, layers: bool = False) -> str:
    ids = ", ".join(json.dumps(s[1:]) for s in shots)
    w, h = doc["size"]
    lines = [f"// entry.jsx (tools/ae/bundle.py): builds {', '.join(shots)} of {film_name} into {proj}.",
             '#include "kit/lib.jsx"',
             'CU.WORK = (new File($.fileName)).parent.fsName.replace(/\\\\/g, "/");',
             'CU.MOTION = CU.WORK + "/data/motion/";',
             f"CU.FPS = {doc['fps']}; CU.W = {w}; CU.H = {h};"]
    lines += [f'#include "kit/{f}"' for f in KIT_FILES[1:]]
    lines += [f'#include "kit/{rig_file(r)}"' for r in rig_list]
    lines += [RIG_JS, f"CU.CAST = {cast_js(cast or {})};"]
    if sheet:
        lines += [f'#include "kit/{SHEET_FILE}"', f"CU.PROJ = {json.dumps(proj)};",
                  'CU.RENDER = "master.mp4";   // rendered inside After Effects (no aerender)',
                  f'CU.build(CU.castSheet(CU.readJSON(CU.WORK + "/{SHEET_DATA}")));', ""]
        return "\n".join(lines)
    if layers:
        lines += [f'#include "kit/{LAYER_FILE}"', f'CU.castLayers(CU.readJSON(CU.WORK + "/{LAYER_DATA}"));', ""]
        return "\n".join(lines)
    if draft:
        lines += ["CU.DRAFT = true;   // ae draft (specs/035): quarter resolution, draft quality",
                  f"CU.DRAFT_FPS = {int(os.environ.get('STUDIO_AE_DRAFT_FPS') or 0)};   // 0: the film's own rate"]
        if os.environ.get("STUDIO_AE_CAMSTILL") == "1":     # specs/039 R8: camera stills want the whole set at scale 1
            lines += ["CU.CAMSTILL = true;   // camera stills: every CU.camera holds scale 1 on the middle"]
    lines += [f'#include "ae/{f}"' for f in doc["ae_files"]]
    lines += [f"CU.PROJ = {json.dumps(proj)};", 'CU.RENDER = "master.mp4";   // rendered inside After Effects (no aerender)',
              f"CU.build([{ids}]);", ""]
    return "\n".join(lines)


def _add(tar: tarfile.TarFile, name: str, data: bytes) -> None:
    ti = tarfile.TarInfo(name)
    ti.size, ti.mode, ti.mtime = len(data), 0o644, 0
    tar.addfile(ti, io.BytesIO(data))


def make(film_dir, shots=None, out=None, proj: str = PROJ, sheet: dict = None, draft: bool = False,
         layers: dict = None) -> dict:
    """Write bundle.tar for these shots (default: all); returns {path, shots, proj, files}.
    sheet: the cast sheet plan of tools/ae/sheet.py ({frames:[…], …}); the bundle then draws one shot per frame.
    draft: `ae draft` (specs/035): CU.DRAFT = true. The film's timing.json goes in as data/timing.json."""
    d = Path(film_dir)
    doc = filmdoc.require_ae(d)
    cast = sheet.get("cast") if sheet else cast_doc(d)
    if layers:
        shots = [j["name"] for j in layers.get("jobs", [])]
        if not shots:
            raise filmdoc.FilmError("bad_layers", "the layers plan has no layers to draw")
    elif sheet:
        shots = [f"S{i + 1}" for i in range(len(sheet["frames"]))]
        if not shots:
            raise filmdoc.FilmError("bad_cast", "the cast sheet has no pictures to draw")
    else:
        shots = filmdoc.pick_shots(doc, shots)
    if not shots:
        raise filmdoc.FilmError("bad_shot", "film.json lists no shots")
    rig_list = rig_ids(cast)
    out = Path(out or d / "out" / "bundle.tar")
    out.parent.mkdir(parents=True, exist_ok=True)
    files, size = [], 0
    with tarfile.open(out, "w") as tar:
        for f in KIT_FILES + ((SHEET_FILE,) if sheet else ()) + ((LAYER_FILE,) if layers else ()):
            _add(tar, f"kit/{f}", (KIT / f).read_bytes()); files.append(f"kit/{f}")
        for r in rig_list:
            _add(tar, f"kit/{rig_file(r)}", (KIT / rig_file(r)).read_bytes()); files.append(f"kit/{rig_file(r)}")
        if sheet:
            _add(tar, SHEET_DATA, json.dumps(sheet, ensure_ascii=False).encode()); files.append(SHEET_DATA)
        if layers:
            _add(tar, LAYER_DATA, json.dumps(layers, ensure_ascii=False).encode()); files.append(LAYER_DATA)
        for f in ([] if sheet or layers else doc["ae_files"]):
            _add(tar, f"ae/{f}", (d / "ae" / f).read_bytes()); files.append(f"ae/{f}")
        data = d / "ae" / "data"
        if data.is_dir() and not sheet and not layers:
            for p in sorted(data.rglob("*")):
                if p.is_file() and not p.is_symlink() and "heads" not in p.relative_to(data).parts:
                    size += p.stat().st_size
                    if size > MAX_DATA:
                        raise filmdoc.FilmError("bundle_too_big", "ae/data is larger than 50 MB")
                    rel = "data/" + p.relative_to(data).as_posix()
                    _add(tar, rel, p.read_bytes()); files.append(rel)
        cams = {s: (doc.get("shot_plan") or {}).get(s, {}).get("camera") for s in shots}
        cams = {s: c for s, c in cams.items() if c}
        cams, cam_warn = cam_data(d, cams)
        if cams and not sheet and not layers:                # specs/039 R7: CU.planCam reads it
            _add(tar, CAMERA_DATA, json.dumps(cams, ensure_ascii=False, sort_keys=True).encode()); files.append(CAMERA_DATA)
        tj = d / "timing.json"
        if tj.is_file() and not sheet and not layers:        # specs/035: CU.shotFrames reads it
            _add(tar, "data/timing.json", tj.read_bytes()); files.append("data/timing.json")
        ti = tarfile.TarInfo("data/heads"); ti.type, ti.mode, ti.mtime = tarfile.DIRTYPE, 0o755, 0
        tar.addfile(ti)
        meta = {"film": d.name, "shots": shots, "proj": proj, "fps": doc["fps"], "size": doc["size"], "rigs": rig_list,
                "kind": "layers" if layers else "sheet" if sheet else ("draft" if draft else "film")}
        _add(tar, "bundle.json", json.dumps(meta, ensure_ascii=False).encode())
        _add(tar, "entry.jsx", entry_text(doc, shots, d.name, proj, rig_list, cast, bool(sheet), draft,
                                             bool(layers)).encode())
        files += ["bundle.json", "entry.jsx"]
    return {"path": str(out), "shots": shots, "proj": proj, "files": files, "warnings": cam_warn}


def cam_data(d: Path, cams: dict):
    """specs/045 US2: what the kit needs on top of the chosen camera blocks — a seed for the float (from film + shot, so
    two builds bake the same keys) and the time in the shot of every hit (its sound cue, from the sound plan and
    timing.json). A hit whose cue is dropped, missing or outside its shot is left out and said. Old blocks pass as is."""
    from ae import campath
    out, warn, plan = {}, [], None
    for sid, c in cams.items():
        if not campath.is_new(c):
            out[sid] = c
            continue
        c = json.loads(json.dumps(c))
        if c.get("float") and not c.get("seed"):
            c["seed"] = campath.seed_of(d.name, sid)
        if c.get("hits"):
            if plan is None:
                try:
                    from filmcheck import soundplan
                    plan = soundplan.resolve(d)
                except Exception as e:                       # no sound plan yet: the hits wait for it
                    plan = {"cues": [], "t0": {}, "t1": {}, "_why": str(e).splitlines()[0] if str(e) else "no sound plan"}
            by_id = {x.get("id"): x for x in plan.get("cues") or []}
            keep = []
            for h in c["hits"]:
                cue = by_id.get(h.get("cue"))
                t0, t1 = (plan.get("t0") or {}).get(sid), (plan.get("t1") or {}).get(sid)
                if not cue or cue.get("at") is None or t0 is None:
                    why = (cue or {}).get("why") or plan.get("_why") or "no such cue in sound/plan.json"
                    warn.append(f"{sid}: hit on {h.get('cue')} left out ({why})")
                    continue
                if not t0 <= cue["at"] < t1:
                    warn.append(f"{sid}: hit on {h.get('cue')} left out (the cue at {cue['at']:.2f} s is outside the shot)")
                    continue
                keep.append({**h, "t": round(cue["at"] - t0, 4)})
            c["hits"] = keep
        out[sid] = c
    return out, warn


def extract(tar_path, dest) -> Path:
    """Unpack a bundle safely (no absolute paths, no .., no links) into dest."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    root = dest.resolve()
    with tarfile.open(tar_path) as tar:
        for m in tar.getmembers():
            p = (root / m.name).resolve()
            if not p.is_relative_to(root) or m.issym() or m.islnk() or not (m.isfile() or m.isdir()):
                raise filmdoc.FilmError("bad_bundle", f"unsafe entry in bundle: {m.name}")
        try:
            tar.extractall(root, filter="data")
        except TypeError:          # Python before 3.12
            tar.extractall(root)
    return root
