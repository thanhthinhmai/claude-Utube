"""QC tier results, source fingerprints, shot exceptions and the render gate (specs/020 FR-009, FR-015, FR-021;
research R7, R10; contracts/checks.md). Results live in checks.json → tiers.<tier>; exceptions in qc-exceptions.json."""
import hashlib
import json
import os
import time
from pathlib import Path

from filmcheck import report

TIERS = ("voice", "plan", "shots", "render", "final")
# specs/086: remotion stage --check (cut_180 and cut_jump are the ones of specs/043), by the user only
STAGE_RULES = ("hand_off", "reach", "elbows", "floating", "sink", "card_cut", "order", "pop", "slide", "face_cut", "face_hidden", "edge_on", "speaker", "stiff",
               "cut_hold", "cut_place", "cut_time", "cut_twice", "cut_heading", "cut_prop")
SET_RULES = ("set_sky", "set_dark", "set_burnt", "set_bare")       # specs/089: a set of the stage scenes, by its name (kitchen)
EXCEPTABLE = ("flat", "dark", "blown", "still", "shot_long", "text_over_subtitle", "blurred",   # blurred: specs/021
              "craft_action",   # specs/027: the shot leaves the action share at the next qc plan
              "depth_close", "depth_shallow", "card_angle",   # specs/038: qc depth, by the user only (FR-014)
              "cam_zoom", "cam_dir", "cam_ease", "cam_parallax", "cam_transition",   # specs/039: qc camera (FR-019)
              "cut_180", "cut_jump", "eyeline_flip", "travel_flip",   # specs/043: qc angles, by the user only (FR-008)
              "motion",   # specs/045: the motion gate, the whole film (shot "*"), by the user only (FR-020)
              "cam_inside_wall", "cam_edge_empty", "cam_reverse", "cam_jump", "cam_orbit", "cam_room_turn",
              "card_flip",   # specs/065: remotion camcheck, by the user only (as specs/039)
              "rm_key_word", "rm_key_word_missing",   # specs/067: key actions on the words, by the user only
              "pause_in_line",   # qc voice: a pause the owner heard and wants, by the user only
              *STAGE_RULES, *SET_RULES)
VOICE_RULES = ("pause_in_line",)       # excepted by the voice line (b025, L0815), not by the shot
DEPTH_RULES = ("depth_close", "depth_shallow", "card_angle")
CAMERA_RULES = ("cam_zoom", "cam_dir", "cam_ease", "cam_parallax", "cam_transition")
RM_CAM_RULES = ("cam_inside_wall", "cam_edge_empty", "cam_reverse", "cam_jump", "cam_orbit", "cam_room_turn", "card_flip")
RM_KEY_RULES = ("rm_key_word", "rm_key_word_missing")
ANGLE_RULES = ("cut_180", "cut_jump", "eyeline_flip", "travel_flip")
FILM_RULES = ("motion",)          # excepted for the whole film only: shot "*"
SKIP_DIRS = {"out", "stills", "publish", ".check", "node_modules", "compare", ".rm"}   # .rm: the Remotion stage (specs/044)   # as tools/render/lib.mjs; compare/: specs/023 sheets
SKIP_SUFFIX = (".mp4", ".log", ".pyc")
SKIP_NAMES = {"checks.json", "CHECKS.md", "qc-exceptions.json", ".job", ".job.out", "mix.json"}   # .job: the job id is not the film (specs/023); mix.json: the mix is not the picture (specs/026)
EXC_FILE = "qc-exceptions.json"
REASON_MAX = 200


class TierError(Exception):
    """Bad input to a tier command (exit code 2)."""


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _files(d: Path, part: str) -> list:
    if part == "voice":
        from filmcheck import rmfilm
        if rmfilm.is_remotion(d):                    # specs/044: one voice file and its word times
            return [p for p in (d / "public" / "voice.wav", d / "episode" / "words.json", d / "episode" / "episode.json")
                    if p.is_file()]
        out = [d / "lines.json"] if (d / "lines.json").is_file() else []
        v = d / "voices"
        return out + (sorted(p for p in v.rglob("*") if p.is_file()) if v.is_dir() else [])
    out = []
    for p in sorted(d.rglob("*")):
        rel = p.relative_to(d)
        if rel.parts[0] in SKIP_DIRS or "__pycache__" in rel.parts or not p.is_file():
            continue
        if p.name.endswith(SKIP_SUFFIX) or p.name in SKIP_NAMES:
            continue
        out.append(p)
    return out


_FP_CACHE: dict = {}

RM_DATA = ("words.json", "chapters.json")
RM_WITHOUT = {"timeline.json": "audio", "episode.json": "sound"}


def _remotion(d: Path) -> bool:
    try:
        return json.loads((d / "film.json").read_text(encoding="utf-8")).get("engine") == "remotion"
    except (OSError, ValueError, AttributeError):
        return False


def _rm_files(d: Path) -> list:
    """specs/054: what a Remotion film's picture and plan come from: film.json, the episode code, words, chapters,
    timeline.json and episode.json (read without their sound keys). Not notes, public/ sound, selfcheck.json."""
    ep = d / "episode"
    out = [d / "film.json"] if (d / "film.json").is_file() else []
    if ep.is_dir():
        out += [f for f in ep.iterdir() if f.is_file() and (f.suffix in (".ts", ".tsx") or f.name in RM_DATA
                                                             or f.name in RM_WITHOUT)]
    return out


def _rm_bytes(p: Path) -> bytes:
    key = RM_WITHOUT.get(p.name) if p.parent.name == "episode" else None
    if not key:
        return p.read_bytes()
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return p.read_bytes()
    if isinstance(doc, dict):
        doc.pop(key, None)
    return json.dumps(doc, sort_keys=True, ensure_ascii=False).encode()


VOICE_KEYS = ("script", "voice", "chapters")      # what a Remotion voice is read from in episode.json


def _spoken(p: Path, script) -> bool:
    """The script beside this episode.json says exactly the words the voice says (words.json, letter case and
    punctuation aside)."""
    try:
        words = json.loads((p.parent / "words.json").read_text(encoding="utf-8"))
        flat = lambda texts: "".join(ch for t in texts for ch in t.lower() if ch.isalnum())     # noqa: E731
        said = flat(w["w"] for w in words)
        return bool(said) and said == flat(b["text"] for b in script)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _voice_bytes(p: Path, whole: bool = False) -> bytes:
    """A Remotion film's episode.json as the voice sees it: the lines and the voice settings, not shots or edit
    (adding a shot after the voice was approved does not make the voice stale). A script that says the words already
    spoken adds nothing (specs/088): writing the lines down, or marking a paragraph, keeps the approval. whole: with
    the script always in, as approvals before specs/088 were given."""
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return p.read_bytes()
    if not isinstance(doc, dict):
        return p.read_bytes()
    if not whole and _spoken(p, doc.get("script")):
        doc["script"] = None
    return json.dumps({k: doc.get(k) for k in VOICE_KEYS}, sort_keys=True, ensure_ascii=False).encode()


def fingerprint(film_dir: Path, part: str = "all", legacy=False) -> str:
    """SHA-256 (16 hex) over the film's source files: sorted relative path + bytes (data-model "Tier result").
    legacy: a Remotion voice as older approvals were given, so they still hold: True over the whole episode.json,
    "script" with the script always in (before specs/088)."""
    d = Path(film_dir)
    rm = part == "all" and _remotion(d)
    rv = part == "voice" and legacy is not True and _remotion(d)
    files = sorted(_rm_files(d) if rm else _files(d, part), key=lambda p: p.relative_to(d).as_posix())
    key = (str(d.resolve()), part + (f"~{legacy}" if legacy else ""), tuple((p.relative_to(d).as_posix(), st.st_mtime_ns, st.st_size)
                                         for p in files for st in (p.stat(),)))
    hit = _FP_CACHE.get(key[:2])
    if hit and hit[0] == key[2]:            # same files, times and sizes: same bytes (specs/026: /steps < 300 ms)
        return hit[1]
    h = hashlib.sha256()
    for p in files:
        h.update(p.relative_to(d).as_posix().encode() + b"\0")
        h.update(_rm_bytes(p) if rm else _voice_bytes(p, legacy == "script") if rv and p.name == "episode.json" else p.read_bytes())
        h.update(b"\0")
    _FP_CACHE[key[:2]] = (key[2], h.hexdigest()[:16])
    return h.hexdigest()[:16]


def voice_fingerprints(film_dir: Path) -> tuple:
    """Every fingerprint of the current voice an approval or a voice check may carry (the first is today's)."""
    return tuple(fingerprint(film_dir, "voice", legacy=x) for x in (False, "script", True))


def result(tier: str, issues: list, measures: dict, skipped: list, seconds: float, fp: str, **extra) -> dict:
    for i in issues:
        i["tier"] = tier
    r = {"pass": not any(i["severity"] == "block" and not i.get("excepted") for i in issues), "fingerprint": fp,
         "at": now(), "issues": issues, "measures": measures, "skipped": skipped, "seconds": round(seconds, 2)}
    r.update(extra)
    return r


def save_tier(film_dir: Path, tier: str, res: dict) -> dict:
    def put(x):
        x.setdefault("tiers", {})
        old = x["tiers"].get(tier) or {}
        if tier == "shots" and "style_accept" not in res:      # a new run keeps the reason only for the same source
            res["style_accept"] = old.get("style_accept") if old.get("fingerprint") == res.get("fingerprint") else None
        x["tiers"][tier] = res
    report.update(film_dir, put)
    return res


def load_tier(film_dir: Path, tier: str):
    return (report.load(film_dir).get("tiers") or {}).get(tier)


# ---------- exceptions (FR-015) ----------
def load_exceptions(film_dir: Path) -> list:
    try:
        data = json.loads((Path(film_dir) / EXC_FILE).read_text(encoding="utf-8"))
        return [e for e in data if isinstance(e, dict)] if isinstance(data, list) else []
    except (OSError, ValueError):
        return []


def shot_ids(film_dir: Path):
    from filmcheck import rmfilm
    if rmfilm.is_remotion(film_dir):              # a Remotion film (specs/044): its shots are in episode/timeline.json
        try:
            return {s["id"] for s in rmfilm.shots(film_dir)}
        except (OSError, ValueError, KeyError, TypeError):
            return None
    try:                                         # an AE film (specs/032): its shots are in film.json
        doc = json.loads((Path(film_dir) / "film.json").read_text(encoding="utf-8"))
        if doc.get("engine") == "ae" and isinstance(doc.get("shots"), list):
            return set(doc["shots"])
    except (OSError, ValueError, AttributeError):
        pass
    try:
        inp = json.loads((Path(film_dir) / ".check" / "plan-input.json").read_text(encoding="utf-8"))
        return {s["id"] for s in inp.get("shots") or []}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def add_exception(film_dir: Path, shot: str, rule: str, reason: str) -> dict:
    reason = (reason or "").strip()
    if rule not in EXCEPTABLE:
        raise TierError(f"rule \"{rule}\" cannot be excepted; only {', '.join(EXCEPTABLE)}")
    if rule in DEPTH_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/038 FR-014): fix the shot "
                        "to the measured depth, or ask the user")
    if rule in CAMERA_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/039 FR-019): build the shot "
                        "with the chosen camera, or ask the user")
    if rule in RM_CAM_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/065): fix the scene path "
                        "or the shot, or ask the user")
    if rule in RM_KEY_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/067): move the key pose "
                        "onto its word (episode/shot-words.md), or ask the user")
    if rule in STAGE_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/086): mend the scene, say what "
                        "changes on purpose in episode/stage/ledger.json, or ask the user")
    if rule in SET_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/089): mend blender/sets/{shot}.py, "
                        "or ask the user")
    if rule in ANGLE_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job (specs/043 FR-008): take the "
                        "suggested angle (sh bin/studio angles suggest), or ask the user")
    if rule in FILM_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is waived by the user only, never inside a job (specs/045 FR-020): add motion to "
                        "the weak shots, or ask the user")
    if rule in VOICE_RULES and os.environ.get("STUDIO_JOB"):
        raise TierError(f"\"{rule}\" is excepted by the user only, never inside a job: split the line or read it again, "
                        "or ask the user")
    if rule in FILM_RULES and shot != "*":
        raise TierError(f"\"{rule}\" is waived for the whole film: use the shot \"*\"")
    if not reason:
        raise TierError("an exception needs a reason (--reason \"…\")")
    if len(reason) > REASON_MAX:
        raise TierError(f"the reason is {len(reason)} characters; at most {REASON_MAX}")
    if rule in VOICE_RULES:
        ids = {i.get("ref") for i in (load_tier(film_dir, "voice") or {}).get("issues") or [] if i.get("rule") == rule}
        if shot not in ids:
            raise TierError(f"the voice check has no {rule} on \"{shot}\" (run: sh bin/studio qc voice <film>)")
    elif rule in SET_RULES:
        ids = {p.stem for p in (Path(film_dir) / "blender" / "sets").glob("*.py")}
        if shot not in ids:
            raise TierError(f"no set \"{shot}\" (there: {', '.join(sorted(ids)) or 'none'})")
    else:
        ids = shot_ids(film_dir) if rule not in FILM_RULES else {"*"}
    if ids is None:
        raise TierError("no shot list yet: run sh bin/studio qc plan <film> first")
    if shot not in ids:
        raise TierError(f"no shot \"{shot}\" in the film's shot list (window.SHOTS)")
    exc = [e for e in load_exceptions(film_dir) if not (e.get("shot") == shot and e.get("rule") == rule)]
    e = {"shot": shot, "rule": rule, "reason": reason, "at": now(), **({"by": "user"} if rule in DEPTH_RULES + CAMERA_RULES + RM_CAM_RULES + RM_KEY_RULES + STAGE_RULES + SET_RULES + ANGLE_RULES + FILM_RULES + VOICE_RULES else {})}
    exc.append(e)
    report._write(Path(film_dir) / EXC_FILE, json.dumps(exc, ensure_ascii=False, indent=1))
    return e


def remove_exception(film_dir: Path, shot: str, rule: str) -> bool:
    exc = load_exceptions(film_dir)
    left = [e for e in exc if not (e.get("shot") == shot and e.get("rule") == rule)]
    if len(left) == len(exc):
        return False
    report._write(Path(film_dir) / EXC_FILE, json.dumps(left, ensure_ascii=False, indent=1))
    return True


def apply_exceptions(issues: list, exceptions: list) -> list:
    by = {(e.get("shot"), e.get("rule")): e for e in exceptions}
    for i in issues:
        e = by.get((i.get("ref"), i.get("rule"))) if i.get("rule") in EXCEPTABLE else None
        i["excepted"] = {"reason": e["reason"], "at": e.get("at")} if e else None
    return issues


def recompute(film_dir: Path) -> dict:
    """After `qc except`: the plan and shots results again from their stored issues (no new pictures)."""
    exc = load_exceptions(film_dir)

    def fix(x):
        for t in ("voice", "plan", "shots"):
            r = (x.get("tiers") or {}).get(t)
            if r:
                apply_exceptions(r["issues"], exc)
                r["pass"] = not any(i["severity"] == "block" and not i.get("excepted") for i in r["issues"])
                r["exceptions"] = exc
    return report.update(film_dir, fix)


# ---------- render gate (contracts/checks.md) ----------
def gate(film_dir: Path) -> list:
    """[] when the film may be rendered; else one line per reason, each with the command to run."""
    d = Path(film_dir)
    name = d.name
    tiers = report.load(d).get("tiers") or {}
    fp = fingerprint(d)
    why = []
    plan = tiers.get("plan")
    if not plan or plan.get("fingerprint") != fp:
        why.append(f"the plan check has not run on the current film (run: sh bin/studio qc plan {name})")
    elif not plan["pass"]:
        n = sum(1 for i in plan["issues"] if i["severity"] == "block" and not i.get("excepted"))
        why.append(f"the plan check has {n} open problem(s) (run: sh bin/studio qc plan {name})")
    shots = tiers.get("shots")
    if not shots or shots.get("fingerprint") != fp:
        why.append(f"the shot check has not run on the current film (run: sh bin/studio qc shots {name})")
    else:
        n = sum(1 for i in shots["issues"] if i["severity"] == "block" and not i.get("excepted"))
        if n:
            why.append(f"the shot check has {n} open frame problem(s) (run: sh bin/studio qc shots {name}, "
                       f"or mark a deliberate shot: sh bin/studio qc except {name} <shot> <rule> --reason \"…\")")
        w = sum(1 for i in shots["issues"] if i["severity"] == "warn")
        if w and not ((shots.get("style_accept") or {}).get("reason")):
            why.append(f"{w} style warning(s) are open (run: sh bin/studio qc accept-style {name} --reason \"…\")")
    return why


def record_skip(film_dir: Path, reason: str) -> None:
    def put(x):
        x.setdefault("tiers", {})
        r = x["tiers"].get("render") or {}
        r["skipped_checks"] = {"reason": reason, "at": now(), "fingerprint": fingerprint(film_dir)}
        x["tiers"]["render"] = r
    report.update(film_dir, put)
