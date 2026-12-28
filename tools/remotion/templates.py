"""specs/052: a Remotion film saved as a template in my-styles/<name>/, and new films opened from it.

my-styles/<name>/
  style.json, STYLE.md, styleframe.jpg     so the app shows it with the other own styles
  remotion/template.json                   what was kept (parts, voice, moods, chapters, preview, warnings)
  remotion/film.json                       engine, fps, method (no slug)
  remotion/episode/index.tsx, parts.tsx    the film's look and its own drawings, copied as they are
  remotion/episode/<helper>.ts(x)          the film's helper files (camera, shot kinds, inserts; specs/055), as they are
  remotion/episode/episode.json            only the settings in KEEP; chapters without their times; sound without events
  remotion/preview/S<n>.jpg                ≤ 12 frames of the master, the first shot using each part

Never kept: the script, the science, the shot list, shot code, words, chapter times, the self-check, any audio or
picture of the film (FR-003). The kit is not touched (FR-008)."""
import datetime
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import film as F
import uses as U

HERE = Path(__file__).resolve().parent
SOURCE = "remotion-template"
KEEP = ("id", "accent", "voice", "gaps", "sound", "fx")
CHAPTER_KEYS = ("id", "beat", "title", "mood")
NOT_HELPERS = ("shots.tsx", "index.tsx", "parts.tsx")
DECL_EXPORT = re.compile(r"^export\s+(?:default\s+)?(?:declare\s+)?(?:async\s+)?(?:const|let|var|function\*?|type|interface|class|enum)\s+([A-Za-z_$][\w$]*)", re.M)
MAX_PREVIEW = 12
EXPORT = re.compile(r"^export\s+const\s+(\w+)\s*(?::\s*([^=]+?))?\s*=\s*(.*)$", re.M)
EXPORT_LIST = re.compile(r"^export\s*\{([^}]*)\}", re.M)
STATIC = re.compile(r"staticFile\(\s*['\"`]([^'\"`]+)")


def say(msg: str) -> None:
    print(msg, flush=True)


def styles_dir() -> Path:
    return F.ROOT / "my-styles"


def _check_name(name: str) -> None:
    if not F.SLUG.fullmatch(name or ""):
        raise F.RmError("bad", f"bad template name: {name!r} (lowercase letters, digits, dashes)")


def _read(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write(p: Path, doc) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def is_template(d: Path) -> bool:
    return (d / "remotion" / "template.json").is_file() and (_read(d / "style.json") or {}).get("source") == SOURCE


# ------------------------------------------------------------------ parts
def parts(src: str) -> list:
    """[{name, kind}] for each export of parts.tsx: component (React.FC), look (Look), helper (arrow), value."""
    out = []
    for m in EXPORT.finditer(src):
        name, typ, val = m.group(1), (m.group(2) or "").strip(), m.group(3).strip()
        if "FC" in typ:
            kind = "component"
        elif re.fullmatch(r"Look\b.*", typ) or re.match(r"(\{\s*\.\.\.)?LOOKS\.", val):
            kind = "look"
        elif re.match(r"(async\s*)?(\([^)]*\)|\w+)\s*(:\s*[^=]+)?=>", val) or val.startswith("function"):
            kind = "helper"
        else:
            kind = "value"
        out.append({"name": name, "kind": kind})
    seen = {p["name"] for p in out}
    for m in EXPORT_LIST.finditer(src):
        for n in (x.strip().split(" as ")[-1].strip() for x in m.group(1).split(",")):
            if n and n not in seen:
                out.append({"name": n, "kind": "re-export"})
                seen.add(n)
    return out


def _master(d: Path, slug: str):
    for p in (d / "out" / f"{slug}-final.mp4", d / f"{d.name}.mp4", d / "out" / f"{slug}-raw.mp4"):
        if p.is_file() and p.stat().st_size > 0:
            return p
    return None


def _helper_kinds(d: Path, shots_f: Path) -> dict:
    """{shot: exported helper names its own code calls} (wide, macro, sch …)."""
    names = {n for p in helper_files(d / "episode") for n in exports(p.read_text(encoding="utf-8"))}
    if not names:
        return {}
    _, bl = U.blocks(shots_f.read_text(encoding="utf-8"))
    return {shot: sorted(F._words(b, names)) for shot, b in bl.items()}


def _shot_uses(d: Path, shots_f: Path, names: list) -> dict:
    """{shot: names of parts it uses}, directly in shots.tsx or through the film's helper files (specs/055: a shot
    that calls `macro` from inserts.tsx shows the parts `macro` draws)."""
    used = {k: set(v) for k, v in U.uses(shots_f, names).items()}
    helper_src = [p.read_text(encoding="utf-8") for p in helper_files(d / "episode")]
    if helper_src:
        texts = {}
        for src in helper_src:
            for n, t in F._split_top(src)[0]:
                texts[n] = texts.get(n, "") + t
        parts_of = {n: F._words(t, names) for n, t in texts.items()}
        h = F.helpers({"dir": d})
        _, bl = U.blocks(shots_f.read_text(encoding="utf-8"))
        for shot, b in bl.items():
            for n in F._reach(b, h):
                used.setdefault(shot, set()).update(parts_of.get(n, ()))
    return {k: sorted(v) for k, v in used.items()}


def _preview(d: Path, slug: str, plist: list, dest: Path, warnings: list) -> list:
    """≤ 12 frames: for each component/look, the middle of the first shot (timeline order) that uses it. Cut from
    the master; a film without one (a cast and set pack) uses the stills of `remotion build` (out/.stills/S<n>.png)."""
    master = _master(d, slug)
    stills = d / "out" / ".stills"
    if not master and not any(stills.glob("S*.png")):
        warnings.append("no master and no build stills: no preview frames")
        return []
    shots_f, tl = d / "episode" / "shots.tsx", _read(d / "episode" / "timeline.json") or {}
    names = [p["name"] for p in plist if p["kind"] in ("component", "look")]
    if not names or not shots_f.is_file() or not tl.get("segments"):
        return []
    used = _shot_uses(d, shots_f, names)
    fps = tl.get("fps") or 30
    first, rows = {}, []
    for seg in tl["segments"]:
        for n in used.get(seg["shot"], []):
            first.setdefault(n, seg)
    by_shot = {}
    for n in names:
        if n in first:
            by_shot.setdefault(first[n]["shot"], (first[n], []))[1].append(n)
    kinds = _helper_kinds(d, shots_f)                     # specs/055: one frame per shot kind of the helper files
    for seg in tl["segments"]:
        for k in kinds.get(seg["shot"], []):
            if not any(k in v[1] for v in by_shot.values()):
                by_shot.setdefault(seg["shot"], (seg, []))[1].append(k)
    order = sorted(by_shot.values(), key=lambda v: v[0]["a"])
    if len(order) > MAX_PREVIEW:
        warnings.append(f"{len(order)} shots show the parts: only the first {MAX_PREVIEW} are in the preview")
    dest.mkdir(parents=True, exist_ok=True)
    for seg, ns in order[:MAX_PREVIEW]:
        f = dest / f"{seg['shot']}.jpg"
        t = (seg["a"] + seg["b"]) / 2 / fps
        still = stills / f"{seg['shot']}.png"
        if master:
            src = ["-ss", f"{t:.3f}", "-i", str(master)]
        elif still.is_file():
            src = ["-i", str(still)]
        else:
            warnings.append(f"no build still for {seg['shot']}: run sh bin/studio remotion build first")
            continue
        r = subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-frames:v", "1",
                            "-vf", "scale=480:-2", "-q:v", "4", str(f)], capture_output=True, text=True)
        if r.returncode == 0 and f.is_file():
            rows.append({"shot": seg["shot"], "names": ns, "file": f"remotion/preview/{f.name}"})
        else:
            warnings.append(f"preview of {seg['shot']} failed: {r.stderr.strip()[:120]}")
    return rows


def _sheet(files: list, out: Path) -> bool:
    """The preview frames in a grid of up to 3 columns: the template's picture in the app."""
    if not files:
        return False
    if len(files) == 1:
        shutil.copy(files[0], out)
        return True
    cols = min(3, len(files))
    lay = "|".join(f"{'+'.join(['w0'] * (i % cols)) or '0'}_{'+'.join(['h0'] * (i // cols)) or '0'}" for i in range(len(files)))
    args = ["ffmpeg", "-v", "error", "-y"]
    for f in files:
        args += ["-i", str(f)]
    fc = "".join(f"[{i}:v]scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2[v{i}];"
                 for i in range(len(files)))
    fc += "".join(f"[v{i}]" for i in range(len(files))) + f"xstack=inputs={len(files)}:layout={lay}:fill=black"
    r = subprocess.run(args + ["-filter_complex", fc, "-frames:v", "1", "-q:v", "4", str(out)], capture_output=True, text=True)
    return r.returncode == 0 and out.is_file()


# ------------------------------------------------------------------ save
def helper_files(ep_dir: Path) -> list:
    """specs/055: the film's own helper files: every episode/*.ts(x) but shots.tsx, index.tsx, parts.tsx."""
    return sorted(p for p in ep_dir.glob("*.ts*") if p.suffix in (".ts", ".tsx") and p.name not in NOT_HELPERS)


def exports(src: str) -> list:
    """Exported names of a helper file, in file order: declarations and `export { a, b as c }`."""
    found = [(m.start(), m.group(1)) for m in DECL_EXPORT.finditer(src)]
    for m in EXPORT_LIST.finditer(src):
        for item in m.group(1).split(","):
            name = item.strip().split(" as ")[-1].strip()
            if name:
                found.append((m.start(), name))
    out = []
    for _, n in sorted(found):
        if n not in out:
            out.append(n)
    return out


def _episode_settings(ep: dict) -> dict:
    out = {k: ep[k] for k in KEEP if k in ep}
    if isinstance(out.get("sound"), dict):                       # per-shot events belong to the film (specs/055)
        out["sound"] = {k: v for k, v in out["sound"].items() if k != "events"}
    out["chapters"] = [{k: c[k] for k in CHAPTER_KEYS if k in c} for c in ep.get("chapters") or []]
    return out


def _write_md(tdir: Path, name: str, meta: dict) -> None:
    kinds = {"component": "hình (bối cảnh, đạo cụ, hiệu ứng)", "look": "trang phục nhân vật", "helper": "hàm phụ",
             "value": "hằng (màu, toạ độ)", "re-export": "xuất lại từ kit"}
    shot_of = {n: r["shot"] for r in meta["preview"] for n in r["names"]}
    v = meta.get("voice") or {}
    lines = [
        f"# Template Remotion: {name}",
        "",
        f"Lưu từ phim `{meta['source']}` ngày {meta['saved']}. Cách làm: `{meta.get('method') or 'remotion'}`"
        f"{', tập dài ' + str(meta['chapters']) + ' chương' if meta['chapters'] else ''}.",
        "",
        "Mở phim mới từ template này:",
        "",
        "```bash",
        f"sh bin/studio remotion new <phim> --template {name}",
        "```",
        "",
        "Phim mới có sẵn phần vẽ riêng, look, giọng, khoảng lặng, nhạc theo tâm trạng và khung chương của phim gốc;"
        " chưa có kịch bản, shot, giọng đã đọc hay nhạc đã dựng. Look trong `episode/index.tsx` (màu, khung, chip"
        " tên năng lực) là của phim gốc: đổi theo đề mới ở bước Storyboard.",
        "",
        f"## Phần vẽ riêng ({len(meta['parts'])})",
        "",
    ]
    if meta["parts"]:
        lines += ["| Tên | Loại | Thấy ở shot (phim gốc) |", "|---|---|---|"]
        lines += [f"| `{p['name']}` | {kinds.get(p['kind'], p['kind'])} | {shot_of.get(p['name'], '')} |" for p in meta["parts"]]
    else:
        lines.append("Không có: phim gốc chỉ dùng bộ dựng chung.")
    hl = meta.get("helpers") or []
    if hl:
        lines += ["", f"## Tệp trợ giúp ({len(hl)})", "",
                  "Máy quay, kiểu shot, cảnh chèn của phim gốc (`episode/`), chép nguyên vào phim mới. Shot gọi chúng"
                  " trong `shots.tsx`.", "", "| Tệp | Xuất |", "|---|---|"]
        lines += [f"| `{h['file']}` | {', '.join('`' + n + '`' for n in h['exports'])} |" for h in hl]
    idx = tdir / "remotion" / "episode" / "index.tsx"
    cam = re.search(r"^withCam\(.*$", idx.read_text(encoding="utf-8"), re.M) if idx.is_file() else None
    if cam:
        lines += ["", "## Máy quay 3D (specs/065)", "",
                  "Phim mới mở từ template này có máy quay 3D bật sẵn: phòng được quay bằng một máy đứng trong phòng"
                  " (đi ngang, tiến nhẹ, êm), người xoay theo máy, có bóng đổ trên sàn và mặt sáng, mặt tối theo đèn chính"
                  " của bối cảnh. Dòng trong `episode/index.tsx`:", "", "```tsx", cam.group(0), "```", "",
                  "- `auto: false` tắt máy tự động (shot chỉ đi theo đường máy cảnh viết riêng ở `path` của shot); `volume: false` tắt"
                  " khối và bóng; xoá cả dòng thì về máy 2D cũ, hình ra y hệt trước.",
                  "- Duyệt máy: `sh bin/studio remotion camboard <phim>` (bảng 4 ô) và `remotion camcheck <phim>`"
                  " (máy trong tường, viền trống, đi lùi, giật, lượn quá 30° quanh người, phòng xoay quá giới hạn)."]
    lines += ["", "## Thiết lập", ""]
    lines.append(f"- Giọng: {v.get('engine', '?')} {v.get('model', '')} `{v.get('id', '')}`".rstrip())
    if meta["moods"]:
        lines.append(f"- Nhạc theo tâm trạng: {', '.join(meta['moods'])}")
    if meta["chapters"]:
        lines.append(f"- Khung chương: {meta['chapters']} chương (nhịp, tên, tâm trạng; không có giờ)")
    if meta["preview"]:
        lines += ["", "## Ảnh xem trước", ""]
        lines += [f"![{r['shot']}: {', '.join(r['names'])}]({r['file']})  \n{r['shot']}: {', '.join(r['names'])}" for r in meta["preview"]]
    if meta["warnings"]:
        lines += ["", "## Cảnh báo khi lưu", ""] + [f"- {w}" for w in meta["warnings"]]
    (tdir / "STYLE.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def rewrite_md(name: str) -> None:
    """Write STYLE.md again from the saved template.json (previews and files untouched)."""
    tdir = styles_dir() / name
    meta = _read(tdir / "remotion" / "template.json")
    if not meta:
        raise F.RmError("bad", f"my-styles/{name} is not a Remotion template")
    _write_md(tdir, name, meta)


def save(film: str, name: str, force: bool = False) -> dict:
    _check_name(name)
    d = F.ROOT / "films" / film
    fj = _read(d / "film.json")
    if not fj or fj.get("engine") != "remotion":
        raise F.RmError("bad", f"{d} is not a Remotion film (film.json → engine \"remotion\")")
    if not (d / "episode" / "index.tsx").is_file() or not (d / "episode" / "episode.json").is_file():
        raise F.RmError("bad", f"{d}/episode needs index.tsx and episode.json")
    if (d / "episode" / "plates.ts").exists() or (d / "blender" / "sets").is_dir() or (d / "episode" / "stage").is_dir():
        raise F.RmError("bad", f"{film} has Blender backgrounds (specs/085): a template cannot carry them yet, so it is not saved")
    dest = styles_dir() / name
    if dest.exists():
        if not is_template(dest):
            raise F.RmError("bad", f"my-styles/{name} is a style, not a Remotion template: pick another name")
        if not force:
            raise F.RmError("bad", f"template {name} already exists (--force to replace it)")
    slug = fj.get("slug") or film
    ep = _read(d / "episode" / "episode.json") or {}
    src_parts = (d / "episode" / "parts.tsx").read_text(encoding="utf-8") if (d / "episode" / "parts.tsx").is_file() else ""
    warnings = []
    helpers = helper_files(d / "episode")
    for f in ["index.tsx", "parts.tsx"] + [h.name for h in helpers]:
        p = d / "episode" / f
        found = sorted(set(STATIC.findall(p.read_text(encoding="utf-8")))) if p.is_file() else []
        if found:
            warnings.append(f"{f} uses files of public/ that are not copied: {', '.join(found)}")
    styles_dir().mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix=f".{name}-", dir=styles_dir()))
    try:
        r = tmp / "remotion"
        (r / "episode").mkdir(parents=True)
        _write(r / "film.json", {k: fj[k] for k in ("engine", "fps", "method") if k in fj})
        shutil.copy2(d / "episode" / "index.tsx", r / "episode" / "index.tsx")
        if src_parts:
            shutil.copy2(d / "episode" / "parts.tsx", r / "episode" / "parts.tsx")
        hlist = []
        for h in helpers:
            shutil.copy2(h, r / "episode" / h.name)
            hlist.append({"file": h.name, "exports": exports(h.read_text(encoding="utf-8"))})
        settings = _episode_settings(ep)
        _write(r / "episode" / "episode.json", settings)
        plist = parts(src_parts)
        preview = _preview(d, slug, plist, r / "preview", warnings)
        today = datetime.date.today().isoformat()
        old = _read(dest / "style.json") or {}
        voice = settings.get("voice") or {}
        meta = {"name": name, "source": film, "saved": today, "method": fj.get("method"), "parts": plist, "helpers": hlist,
                "voice": {k: voice[k] for k in ("engine", "model", "id") if k in voice},
                "moods": sorted((settings.get("sound") or {}).get("moods") or {}), "chapters": len(settings["chapters"]),
                "preview": preview, "warnings": warnings}
        _write(r / "template.json", meta)
        if _sheet([tmp / p["file"] for p in preview], tmp / "styleframe.jpg") is False and preview:
            warnings.append("styleframe.jpg could not be made")
        n_draw = sum(1 for p in plist if p["kind"] in ("component", "look"))
        _write(tmp / "style.json", {
            "slug": name, "en": name, "cn": "", "source": SOURCE, "engine": "remotion", "method": fj.get("method"),
            "film": film, "based_on": "", "borrows": [],
            "line": f"Template Remotion từ phim {film}: {n_draw} phần vẽ riêng"
                    f"{', ' + str(meta['chapters']) + ' chương' if meta['chapters'] else ''}. "
                    f"Mở phim mới: sh bin/studio remotion new <phim> --template {name}",
            "created": old.get("created") or today, "updated": today})
        _write_md(tmp, name, meta)
        if dest.exists():
            shutil.rmtree(dest)
        tmp.rename(dest)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
    return meta


# ------------------------------------------------------------------ list / new
def list_() -> list:
    out = []
    base = styles_dir()
    for d in sorted(base.iterdir()) if base.is_dir() else []:
        if d.is_dir() and is_template(d):
            m = _read(d / "remotion" / "template.json") or {}
            out.append({"name": d.name, "source": m.get("source"), "saved": m.get("saved"), "method": m.get("method"),
                        "parts": len(m.get("parts") or []), "chapters": m.get("chapters", 0)})
    return out


def new_from(film: str, name: str) -> Path:
    if not F.SLUG.fullmatch(film or ""):
        raise F.RmError("bad", f"bad film name: {film!r}")
    t = styles_dir() / (name or "")
    if not name or not is_template(t):
        have = ", ".join(x["name"] for x in list_()) or "none"
        raise F.RmError("bad", f"no Remotion template {name!r} in my-styles/ (templates: {have})")
    d = F.ROOT / "films" / film
    if (d / "film.json").is_file() or (d / "episode").exists():
        raise F.RmError("bad", f"{d} already has a film")
    d.mkdir(parents=True, exist_ok=True)
    shutil.copytree(HERE / "template" / "episode", d / "episode")      # the starter timeline and shots: it builds
    (d / "public").mkdir(exist_ok=True)
    for f in ["index.tsx", "parts.tsx"] + [h.name for h in helper_files(t / "remotion" / "episode")]:
        p = t / "remotion" / "episode" / f
        if p.is_file():
            shutil.copy2(p, d / "episode" / f)
    ep = _read(t / "remotion" / "episode" / "episode.json") or {}
    _write(d / "episode" / "episode.json", {**ep, "slug": film, "topic": "", "title": [film.upper()]})
    tl = _read(d / "episode" / "timeline.json")
    tl["slug"] = film
    _write(d / "episode" / "timeline.json", tl)
    _write(d / "film.json", {**(_read(t / "remotion" / "film.json") or {"engine": "remotion"}), "slug": film,
                             "template": name})
    return d
