"""The reviewer's settings and log for one film (specs/077).

Settings: film.json → "reviewer": {"on": bool, "steps": [kind…]} (a film without film.json: .check/reviewer.json →
"settings"; absent = the job's input `reviewer`, else off).
Log: .check/reviewer.json → {"log": [...], "rounds": {kind: n}, "undone": {kind: fingerprint}}.
Only review points are ever reviewed; questions, paid runs and qc exceptions stay with the owner (FR-003/004).
"""
import json
import sys
import time
from pathlib import Path

STEPS = ("script", "cast", "camera", "design", "voice", "animatic", "actions", "board", "video", "shots", "mix",
         "publish")
MAX_AUTOPILOT = 3       # specs/078: autopilot decisions on one step since its last approval, then the owner
MAX_ROUNDS = 2          # FR-007: notes sent twice on one step, the third verdict goes to the owner
BY = "reviewer"
LOG_KEEP = 200


class ReviewerError(Exception):
    def __init__(self, message: str, code: int = 2):
        super().__init__(message)
        self.message, self.code = message, code


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _film_json(d: Path) -> dict:
    try:
        return json.loads((Path(d) / "film.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def settings(d: Path, job: dict = None) -> dict:
    """{on, steps, from}: film.json wins; else the job's New film box; else off."""
    s = _film_json(d).get("reviewer")
    if not isinstance(s, dict):
        s = book(d).get("settings")                       # a film with no film.json (a page film) keeps it here
    if isinstance(s, dict):
        steps = [k for k in (s.get("steps") or STEPS) if k in STEPS]
        return {"on": bool(s.get("on")), "steps": steps, "from": "film", "autopilot": bool(s.get("autopilot"))}
    inp = (job or {}).get("input") or {}
    if inp.get("reviewer"):
        return {"on": True, "steps": list(STEPS), "from": "job", "autopilot": bool(inp.get("autopilot"))}
    return {"on": False, "steps": list(STEPS), "from": "default", "autopilot": False}


def autopilot_on(d: Path, job: dict = None) -> bool:
    """specs/078: the autopilot answers the reviewer's asks; it needs the reviewer on."""
    s = settings(d, job)
    return s["on"] and s["autopilot"]


def enabled(d: Path, kind: str, job: dict = None) -> bool:
    s = settings(d, job)
    return s["on"] and kind in s["steps"]


def set_on(d: Path, on: bool, steps=None, autopilot: bool = None) -> dict:
    d = Path(d)
    p = d / "film.json"
    if not d.is_dir():
        raise ReviewerError(f"no film folder {d}")
    if steps is not None:
        bad = [k for k in steps if k not in STEPS]
        if bad:
            raise ReviewerError(f"unknown step(s) {', '.join(bad)} (one of {', '.join(STEPS)})")
    cur = settings(d)
    new = {"on": bool(on), "steps": list(steps if steps is not None else cur["steps"]),
           "autopilot": bool(cur["autopilot"] if autopilot is None else autopilot)}
    if p.is_file():
        fj = _film_json(d)
        fj["reviewer"] = new
        tmp = p.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(fj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(p)
    else:
        b = book(d)
        b["settings"] = new
        _write(d, b)
    return settings(d)


def _book_path(d: Path) -> Path:
    return Path(d) / ".check" / "reviewer.json"


def book(d: Path) -> dict:
    try:
        b = json.loads(_book_path(d).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        b = {}
    out = {"log": list(b.get("log") or []), "rounds": dict(b.get("rounds") or {}), "undone": dict(b.get("undone") or {}),
           "autopilot": dict(b.get("autopilot") or {})}
    if isinstance(b.get("settings"), dict):
        out["settings"] = b["settings"]
    return out


def _write(d: Path, b: dict) -> None:
    p = _book_path(d)
    p.parent.mkdir(parents=True, exist_ok=True)
    b["log"] = b["log"][-LOG_KEEP:]
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(b, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(p)


def fingerprint(d: Path, kind: str) -> str:
    """The content the reviewer saw: the point's own fingerprint ('' when it cannot be read)."""
    try:
        from filmcheck import points
        return str(points.fingerprint(Path(d), kind) or "")
    except Exception:   # noqa: BLE001 - a film the point does not know yet
        return ""


def record(d: Path, review: str, kind: str, verdict: str, fp: str, failed=(), note: str = "") -> None:
    b = book(d)
    b["log"].append({"review": review, "kind": kind, "verdict": verdict, "fingerprint": fp, "at": now(),
                     "items_failed": list(failed)[:20], **({"note": note[:300]} if note else {})})
    if verdict == "notes":
        b["rounds"][kind] = int(b["rounds"].get(kind) or 0) + 1
    elif verdict == "approve":
        b["rounds"].pop(kind, None)
        b["undone"].pop(kind, None)
        b["autopilot"].pop(kind, None)
    _write(d, b)


def autopilot_count(d: Path, kind: str) -> int:
    return int(book(d)["autopilot"].get(kind) or 0)


def autopilot_record(d: Path, review: str, kind: str, value: str, note: str = "") -> None:
    b = book(d)
    b["autopilot"][kind] = int(b["autopilot"].get(kind) or 0) + 1
    b["log"].append({"review": review, "kind": kind, "verdict": f"autopilot-{value}", "at": now(),
                     **({"note": note[:300]} if note else {})})
    _write(d, b)


def approved(d: Path, kind: str) -> None:
    """A step was approved (by anyone): the autopilot's count on it starts again."""
    b = book(d)
    if kind in b["autopilot"]:
        b["autopilot"].pop(kind)
        _write(d, b)


def rounds(d: Path, kind: str) -> int:
    return int(book(d)["rounds"].get(kind) or 0)


def reset_rounds(d: Path, kind: str) -> None:
    """The owner decided on the step: the reviewer's round count starts again."""
    b = book(d)
    if kind in b["rounds"]:
        b["rounds"].pop(kind)
        _write(d, b)


def undone_at(d: Path, kind: str) -> str:
    return book(d)["undone"].get(kind) or ""


def undo(d: Path, kind: str, by: str = "owner") -> list:
    """Remove every approval the reviewer made on this step (the step itself and its scenes, actions, parts or
    groups); the reviewer then leaves this step's current content to the owner. Returns the keys removed."""
    from filmcheck import points
    d = Path(d)
    removed = []

    def f(rv):
        for k in list(rv["approved"]):
            a = rv["approved"][k] or {}
            if a.get("by") in (BY, "autopilot") and (k == kind or k.startswith(kind + "@")):
                rv["approved"].pop(k)
                removed.append(k)
    points._save(d, f)
    b = book(d)
    b["undone"][kind] = fingerprint(d, kind) or "*"
    b["rounds"].pop(kind, None)
    b["log"].append({"review": None, "kind": kind, "verdict": "undone", "by": by, "at": now(), "keys": removed})
    _write(d, b)
    return removed


def frames(video: Path, every: float = 2.0, out: Path = None, width: int = 640, most: int = 400) -> list:
    """One picture every `every` seconds of a video (no sound ever leaves it: FR-012). Returns the files."""
    import shutil
    import subprocess
    import tempfile
    if not Path(video).is_file():
        raise ReviewerError(f"no video {video}")
    if not shutil.which("ffmpeg"):
        raise ReviewerError("ffmpeg is missing", 3)
    every = max(0.5, float(every))
    out = Path(out) if out else Path(tempfile.mkdtemp(prefix="reviewer-frames."))
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-an", "-vf", f"fps=1/{every},scale={width}:-2",
                    "-frames:v", str(most), "-q:v", "4", str(out / "t%04d.jpg")], check=False, timeout=900)
    got = sorted(out.glob("t*.jpg"))
    named = []
    for i, f in enumerate(got):              # t0012.jpg → at-22.0s.jpg: the second the picture shows
        g = f.with_name(f"at-{i * every:07.1f}s.jpg")
        f.replace(g)
        named.append(str(g))
    return named


def status(d: Path, job: dict = None) -> dict:
    b = book(d)
    return {**settings(d, job), "rounds": b["rounds"], "undone": b["undone"], "autopilot_count": b["autopilot"],
            "last": b["log"][-10:]}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="studio reviewer", description="The reviewer agent of a film (specs/077)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("on", "off", "status"):
        p = sub.add_parser(c)
        p.add_argument("film")
        if c == "on":
            p.add_argument("--steps", help="comma list of steps (default all: " + ",".join(STEPS) + ")")
    p = sub.add_parser("autopilot", help="answer the reviewer's asks for the owner (specs/078)")
    p.add_argument("state", choices=["on", "off"])
    p.add_argument("film")
    p = sub.add_parser("frames", help="pictures of a video for the reviewer (read-only, no sound)")
    p.add_argument("video")
    p.add_argument("--every", type=float, default=2.0)
    p.add_argument("--out")
    a = ap.parse_args(argv)
    if a.cmd == "autopilot":
        d = Path(a.film) if Path(a.film).is_dir() else Path("films") / a.film
        if not d.is_dir():
            print(f"no film {a.film}", file=sys.stderr)
            return 2
        cur = settings(d)
        s = set_on(d, cur["on"] or a.state == "on", None, a.state == "on")
        print(f"reviewer: {'on' if s['on'] else 'off'} · autopilot: {'on' if s['autopilot'] else 'off'}")
        return 0
    if a.cmd == "frames":
        try:
            for f in frames(Path(a.video), a.every, Path(a.out) if a.out else None):
                print(f)
        except ReviewerError as e:
            print(e.message, file=sys.stderr)
            return e.code
        return 0
    d = Path(a.film)
    if not d.is_dir():
        d = Path("films") / a.film
    if not d.is_dir():
        print(f"no film {a.film}", file=sys.stderr)
        return 2
    try:
        if a.cmd == "on":
            s = set_on(d, True, [x.strip() for x in a.steps.split(",") if x.strip()] if a.steps else None)
        elif a.cmd == "off":
            s = set_on(d, False)
        else:
            s = status(d)
    except ReviewerError as e:
        print(e.message, file=sys.stderr)
        return e.code
    print(f"reviewer: {'on' if s['on'] else 'off'} ({s['from']}) · autopilot: {'on' if s['autopilot'] else 'off'} · "
          f"steps: {', '.join(s['steps'])}")
    if a.cmd == "status":
        for k, n in s["rounds"].items():
            print(f"  notes rounds on {k}: {n}/{MAX_ROUNDS}")
        for k in s["undone"]:
            print(f"  {k}: the owner undid the reviewer's approval; the owner reviews it")
        for e in s["last"]:
            print(f"  {e['at']}  {e['kind']}: {e['verdict']}" + (f" ({', '.join(e.get('items_failed') or [])})" if e.get("items_failed") else ""))
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    sys.exit(main())
