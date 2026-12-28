"""specs/067 US5 (research R7): the sounds a reference uses in each setting a film follows, per film shot.

For each film shot that follows a reference shot (episode.json → follow), the setting of that reference shot
(profile/sets.json, else the shot alone) gives the spans of all its reference shots; inside them:
  sure / likely   events of learn sfx (profile/<v>/sfx.json, trust sure|likely, repeats dropped) counted by label
  per_min         sure events per minute of the setting
  quiet           the learned silences
  markers         caption markers of learn lines (profile/<v>/lines.json), when present
Each kind is matched by words against the names of the local sound library ($STUDIO_DATA/remotion/sfx/<name>-<hash>.mp3)
and the prompts of sound.clips in the films' episode.json. Only names and prompts are read: no audio file is opened,
nothing goes to any model (FR-021). Claude still places every sound on a visible action."""
import json
import os
import re
from pathlib import Path

import follow as FW
import refdata

STOP = {"a", "an", "the", "of", "on", "in", "at", "to", "and", "or", "with", "for", "from", "into", "onto", "by", "no",
        "clothing", "sound", "sounds", "effect", "small", "big", "soft", "short", "bright", "cartoon"}
_HASH = re.compile(r"^(.*)-[0-9a-f]{6,}$")


def data_dir() -> Path:
    return Path(os.environ.get("STUDIO_DATA") or Path.home() / ".local" / "share" / "claude-utube").expanduser()


def stem(w: str) -> str:
    w = w.lower()
    for suf in ("ing", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 3 and w[-1] == w[-2]:                       # dropp → drop
        w = w[:-1]
    return w


def stems(text: str) -> set:
    return {stem(w) for w in re.findall(r"[a-zA-Z]+", str(text or "")) if w.lower() not in STOP and len(w) > 1}


def library(film_dir: Path = None, sfx_dir: Path = None) -> dict:
    """{clip name: prompt} from the library's file names and the films' sound.clips prompts. Reads no audio."""
    lib = {}
    d = Path(sfx_dir) if sfx_dir else data_dir() / "remotion" / "sfx"
    if d.is_dir():
        for f in d.iterdir():
            if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".ogg", ".m4a"):
                m = _HASH.match(f.stem)
                lib.setdefault(m.group(1) if m else f.stem, "")
    if not film_dir:
        return lib
    own = Path(film_dir) / "episode" / "episode.json"
    # the film's own clips all count; another film's clip only gives the prompt of a clip the library holds
    for p in [own] + [q for q in sorted(Path(film_dir).parent.glob("*/episode/episode.json")) if q != own]:
        try:
            clips = (json.loads(p.read_text(encoding="utf-8")).get("sound") or {}).get("clips") or {}
        except (OSError, ValueError, AttributeError):
            continue
        for name, v in clips.items():
            prompt = v[0] if isinstance(v, list) and v else (v.get("prompt") if isinstance(v, dict) else "")
            if (p == own or name in lib) and not lib.get(name):
                lib[name] = str(prompt or "")
    return lib


def kind(label: str) -> str:
    """A learned label as a sound kind: lower case, no parenthesis ("Zipper (clothing)" → "zipper")."""
    return re.sub(r"\s*\([^)]*\)", "", str(label or "?")).strip().lower() or "?"


def match(label: str, lib: dict):
    """The library clip whose name (first) or prompt holds the label's words, or None. A label of several names
    ("vehicle horn, car horn, honking") matches on any of them."""
    parts = [x for x in str(label).split(",") if x.strip()]
    if len(parts) > 1:
        for x in parts:
            m = match(x, lib)
            if m:
                return m
        return None
    want = stems(label)
    if not want:
        return None
    best, score = None, (0, 0)
    for name, prompt in lib.items():
        ns, ps = stems(name.replace("_", " ").replace("-", " ")), stems(prompt)
        share = len(want & (ns | ps)) / len(want)
        in_name = len(want & ns)
        if share >= 1 or (share >= 0.5 and in_name):
            sc = (share, in_name)
            if sc > score:
                best, score = name, sc
    return best


def _spans(name: str, video: str, ids: list) -> list:
    sh = refdata.shots(name, video)
    return [(float(sh[i]["t0"]), float(sh[i]["t1"])) for i in ids if i in sh]


def _inside(t: float, spans: list) -> bool:
    return any(a <= t < b for a, b in spans)


def suggest(film_dir: Path, sfx_dir: Path = None) -> dict:
    d = Path(film_dir)
    fol = FW.block(d)
    name = fol["set"]
    table = refdata.sets(name)
    tl = json.loads((d / "episode" / "timeline.json").read_text(encoding="utf-8"))
    lib = library(d, sfx_dir)
    cache, out, own = {}, {}, []
    for seg in tl["segments"]:
        sid = seg["shot"]
        ent = fol["shots"].get(sid) or {}
        if not ent.get("ref"):
            own.append(sid)
            continue
        v, rs = refdata.parse_ref(ent["ref"])
        if v not in cache:
            sx = refdata.sfx(name, v)
            if sx is None:
                raise FW.FollowError(f"references/{name}/profile/{v}/sfx.json is missing: sh bin/studio learn sfx {name}", 3)
            cache[v] = (sx, refdata.lines(name, v) or {})
        sx, lines = cache[v]
        setting, ids = refdata.setting_of(name, v, rs, table)
        spans = _spans(name, v, ids)
        secs = sum(b - a for a, b in spans)
        sure, likely = {}, {}
        for e in sx.get("events") or []:
            if e.get("dup_of") is not None or e.get("trust") not in ("sure", "likely") or not _inside(float(e["t"]), spans):
                continue
            lab = kind(e.get("label"))
            bag = sure if e["trust"] == "sure" else likely
            bag[lab] = bag.get(lab, 0) + 1
        quiet = [{"t": round(float(q["t"]), 2), "len": q.get("len"), "word": q.get("word")}
                 for q in sx.get("silences") or [] if _inside(float(q["t"]), spans)]
        markers = sorted({str(m.get("kind")) for i in ids for m in (lines.get(i) or {}).get("markers") or []
                          if isinstance(m, dict) and m.get("kind")})
        kinds = list(sure) + [k for k in likely if k not in sure]
        libm = {k: match(k, lib) for k in kinds}
        out[sid] = {"ref": ent["ref"], "setting": setting, "ref_shots": len(spans), "seconds": round(secs, 2),
                    "sure": dict(sorted(sure.items(), key=lambda x: -x[1])),
                    "likely": dict(sorted(likely.items(), key=lambda x: -x[1])),
                    "per_min": round(sum(sure.values()) / secs * 60, 1) if secs else 0.0,
                    "quiet": quiet, "markers": markers,
                    "library": {k: m for k, m in libm.items() if m}, "to_make": [k for k, m in libm.items() if not m]}
    to_make = sorted({k for r in out.values() for k in r["to_make"]})
    sure_make = sorted({k for r in out.values() for k in r["to_make"] if k in r["sure"]})
    return {"shots": out, "own": own, "to_make": to_make, "to_make_sure": sure_make,
            "markers_learned": any(c[1] for c in cache.values())}


def stage(film_dir: Path, sfx_dir: Path = None) -> list:
    """specs/086: what is heard in the stage scenes, on the film's clock: [{"t", "shot", "kind", "who", "library"?}]. The events a
    scene names, and what its solved frames show by themselves: a foot that comes down, a thing taken, put down or caught."""
    d, out = Path(film_dir), []
    tl, lib = json.loads((d / "episode" / "timeline.json").read_text(encoding="utf-8")), library(d, sfx_dir)
    for seg in tl["segments"]:
        try:
            sc = json.loads((d / "out" / "stage" / seg["shot"] / "scene.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        fps, rows, n, got = sc["fps"], sc["rows"], seg["b"] - seg["a"], []
        for e in sc.get("events") or []:
            got.append((round(e["t"] * fps), e["kind"], {"who": e["who"]} if e.get("who") else {}))
        for a, b in zip(rows, rows[1:]):
            for who, f in b["figs"].items():
                was = a["figs"].get(who)
                if was and f.get("go") and any(q and not p for p, q in zip(was["planted"], f["planted"])):
                    got.append((b["i"], "footstep", {"who": who}))
            for x, p in b["props"].items():
                was = a["props"].get(x)
                if was and (was.get("by") or was.get("fly")) and p.get("on") and not p.get("by") and not p.get("fly"):
                    got.append((b["i"], f"put down {x}", {"who": was["by"]} if was.get("by") else {}))
                elif was and p.get("by") and was.get("by") != p["by"]:
                    got.append((b["i"], f"take {x}", {"who": p["by"]}))
        if seg["t1"] - seg["t0"] != n:                          # a clock that stands or runs back makes no sound by itself
            continue
        for i, k, more in got:
            if seg["t0"] <= i < seg["t1"]:
                m = match(k, lib)
                f = seg["a"] + i - seg["t0"]
                out.append({"t": round(f / fps, 3), "shot": seg["shot"], "kind": k, "who": more.get("who", ""), **({"library": m} if m else {})})
    return sorted(out, key=lambda e: e["t"])


def write(film_dir: Path, res: dict) -> Path:
    p = Path(film_dir) / "out" / "sound-suggest.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return p


def table(res: dict) -> list:
    out = [f"{e['t']:7.2f} s  {e['shot']}  {e['kind']}" + (f" ({e['who']})" if e["who"] else "") + f"  → {e.get('library', 'to make')}" for e in res.get("stage", [])]
    if "shots" not in res:
        return out or ["no events yet: draw or check the scenes first (sh bin/studio remotion stage <film> --check)"]
    kv = lambda d: ", ".join(f"{k} ×{n}" for k, n in d.items()) or "-"  # noqa: E731
    for sid, r in res["shots"].items():
        out.append(f"{sid} {r['ref']} · {r['setting']} ({r['ref_shots']} reference shots, {r['seconds']:.0f} s) · "
                   f"{r['per_min']}/min sure")
        out.append(f"   sure:   {kv(r['sure'])}")
        out.append(f"   likely: {kv(r['likely'])}")
        if r["quiet"]:
            out.append(f"   quiet:  {len(r['quiet'])} × (" + ", ".join(f"{q['t']:.1f}s {q['len']}s" for q in r["quiet"][:4]) + ")")
        if r["markers"]:
            out.append(f"   markers: {', '.join(r['markers'])}")
        lib = ", ".join(f"{k} → {m}" for k, m in r["library"].items())
        out.append(f"   in the library: {lib or '-'} · to make: {'; '.join(r['to_make']) or '-'}")
    if res["own"]:
        out.append(f"own shots (no reference): {', '.join(res['own'])}")
    if not res["markers_learned"]:
        out.append("no caption markers learned (sh bin/studio learn captions|lines <set>)")
    out.append(f"to make: {len(res['to_make'])} kind(s) ({len(res['to_make_sure'])} sure): {'; '.join(res['to_make']) or 'none'}")
    return out
