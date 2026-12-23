"""specs/076 wave 2, R11 (FR-019–021): the Actions step of a Remotion film on the workflow v2.

A repeated action (flip a coin, wash dishes, sit, lie down, walk, hold a thing) is made by shared code that many shots
use. Approving it once approves how it is done for every shot that has it. Actions are declared in the film:

    episode/actions.json: {"coin-flip": {"label": "tung xu", "sample": "S28", "shots": ["S2", …],
                                           "how": ["coinFlight", "act:raise"]}}

`how` names the shared helpers (top-level declarations of the episode's helper files) and `act:<name>` acts the action
is made of; an action's fingerprint is the code of those helpers and of its sample shot, so changing how the action is
done asks for it again (FR-021), and editing an unrelated shot does not. `suggest` proposes actions from what shots use
directly (act literals and helper calls); Claude curates the list (FR-020).

Each action shows a 5-frame flipbook and a short clip of its sample shot (actions/<name>.jpg, actions/<name>.mp4), drawn
on the GPU. Approvals are keyed `actions@<name>` in checks.json."""
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

from filmcheck import pins, shotnotes

ROOT = Path(__file__).resolve().parents[2]
DIR = "actions"
KEY = "actions@{}"
NAME = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
NOTES = pins.Book(f"{DIR}/notes.json", "actions")
ROUNDS = f"{DIR}/rounds.json"
FRAMES = 5
FRAME_W = 384
MIN_SHOTS, MAX_SHARE = 2, 0.6       # a suggestion: in 2 shots or more, and not in most shots (plumbing, not an action)


class ActionError(Exception):
    def __init__(self, message: str, code: str = "bad", exit_code: int = 1):
        super().__init__(message)
        self.message, self.code, self._exit = message, code, exit_code

    def exit_code(self) -> int:
        return self._exit


def applies(d: Path) -> bool:
    from filmcheck import workflow
    d = Path(d)
    return workflow.is_workflow(d) and workflow.version(d) >= 2


FILE = "episode/actions.json"       # its own file: declaring actions never touches the Voice or Shots fingerprints


def _declared(d: Path) -> dict:
    try:
        a = json.loads((Path(d) / FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return a.get("actions", a) if isinstance(a, dict) else {}


def load(d: Path) -> dict:
    """{name: {label, sample, shots, how}} from episode/actions.json."""
    a = _declared(d) or {}
    return a if isinstance(a, dict) else {}


def _rm(d: Path):
    from filmcheck import board
    F, _ = board._rm()
    return F, F.load(Path(d))


def _shot_blocks(d: Path) -> dict:
    """{shot: its own source}: `export const S28 = …` in shots.tsx or any episode helper file (chapters keep shots there)."""
    ep = Path(d) / "episode"
    out = {}
    for f in sorted(ep.glob("*.ts*")):
        src = f.read_text(encoding="utf-8")
        hits = list(re.finditer(r"^export const (S[0-9]{1,4}[a-z]?)\b", src, re.M))
        for i, m in enumerate(hits):
            block = src[m.start():hits[i + 1].start() if i + 1 < len(hits) else len(src)]
            out[m.group(1)] = out.get(m.group(1), "") + block
    return out


def _uses(d: Path) -> dict:
    """{shot: set of 'act:<name>' and helper names it uses directly}."""
    F, rm = _rm(d)
    h = F.helpers(rm)
    decls = {n for n in h["decls"] if n[:1].islower()}
    out = {}
    for s, block in _shot_blocks(d).items():
        acts = {f"act:{a}" for a in re.findall(r"\bact\s*:\s*['\"]([a-zA-Z_-]+)['\"]", block)}
        calls = {n for n in re.findall(r"\b([a-z][A-Za-z0-9_]*)\s*\(", block) if n in decls}
        out[s] = acts | calls
    return out


def suggest(d: Path) -> list:
    """[{use, shots[], sample}] sorted by shots: what 2 or more shots do directly (FR-020 proposal)."""
    from filmcheck import rmcamplan
    order = rmcamplan.shot_order(d)
    uses = _uses(d)
    by = {}
    for s in order:
        for u in uses.get(s, ()):
            by.setdefault(u, []).append(s)
    n = max(1, len(order))
    rows = [{"use": u, "shots": ss, "sample": ss[len(ss) // 2]} for u, ss in by.items()
            if len(ss) >= MIN_SHOTS and len(ss) / n <= MAX_SHARE]
    return sorted(rows, key=lambda r: (-len(r["shots"]), r["use"]))


def check(d: Path, acts: dict = None) -> list:
    """Problems of the declared actions: ['coin-flip: …']."""
    from filmcheck import rmcamplan
    acts = acts if acts is not None else load(d)
    known = set(rmcamplan.shot_order(d))
    F, rm = _rm(d)
    decls = set(F.helpers(rm)["decls"])
    out = []
    for k, a in acts.items():
        if not NAME.fullmatch(k):
            out.append(f"{k}: an action name is lowercase letters, digits and dashes")
        if not isinstance(a, dict):
            out.append(f"{k}: an action is {{label, sample, shots, how}}")
            continue
        if not (a.get("label") or "").strip():
            out.append(f"{k}: no label (what the action is, in the film's words)")
        shots = a.get("shots") or []
        if len(shots) < MIN_SHOTS:
            out.append(f"{k}: an action is in {MIN_SHOTS} shots or more")
        bad = [s for s in shots if s not in known]
        if bad:
            out.append(f"{k}: not shots of the film: {', '.join(bad[:6])}")
        if a.get("sample") not in shots:
            out.append(f"{k}: the sample shot must be one of its shots")
        how = a.get("how") or []
        if not how:
            out.append(f"{k}: how is the shared code of the action (helper names or act:<name>)")
        out += [f"{k}: {h} is not a helper of the film" for h in how if not h.startswith("act:") and h not in decls]
    return out


def fingerprint(d: Path, k: str = None, acts: dict = None, doc=None, legacy: bool = False) -> str:
    """How the action is done (FR-021: changing it asks again): its entry in actions.json and the code of its helpers
    (specs/081). The sample shot's code counts only for an action written inside the shot (no named helper, or an
    "act:" part): a Board fix to the sample shot's framing or props keeps the approval. k None: the step's (every
    action's). legacy: the fingerprint before 081 (the sample shot always counted), so approvals and rounds made then
    still hold while nothing changed."""
    acts = acts if acts is not None else load(d)
    if k is None:
        return hashlib.sha256("|".join(f"{x}:{fingerprint(d, x, acts, legacy=legacy)}" for x in sorted(acts)).encode()).hexdigest()[:16]
    a = acts.get(k) or {}
    from filmcheck import board
    F, rm = doc or _rm(d)
    h = F.helpers(rm)
    how = a.get("how") or []
    named = [n for n in how if not n.startswith("act:")]
    inline = legacy or not named or len(named) < len(how)
    sigs = board.rm_sigs(board.film(Path(d))) if inline else {}
    parts = {"a": a, "sample": sigs.get(a.get("sample")) if inline else None,
             "how": {n: h["decls"].get(n) for n in named}}
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _rounds(d: Path) -> dict:
    try:
        return json.loads((Path(d) / ROUNDS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _approved(d: Path) -> dict:
    from filmcheck import points
    return points.load(Path(d)).get("approved") or {}


def _notes(d: Path) -> dict:
    try:
        return NOTES.load(Path(d))
    except pins.PinError:
        return NOTES.empty()


def open_notes(d: Path) -> dict:
    out = {}
    for k, n in NOTES.all_notes(_notes(d)):
        if not n.get("done"):
            out.setdefault(k, []).append(n)
    return out


def drawn(d: Path, k: str) -> bool:
    m = _meta(d).get(k) or {}
    return (Path(d) / DIR / f"{k}.jpg").is_file() and m.get("fp") in (fingerprint(d, k), fingerprint(d, k, legacy=True))


def problems(d: Path, k: str, acts: dict = None) -> list:
    acts = acts if acts is not None else load(d)
    if k not in acts:
        return [f"no action {k}"]
    why = [p for p in check(d, {k: acts[k]})]
    if not drawn(d, k):
        old = (Path(d) / DIR / f"{k}.jpg").is_file()
        why.append(f"{k}: " + ("the flipbook is older than the action" if old else "not drawn yet")
                   + f" (sh bin/studio remotion actions build {Path(d).name} {k})")
    if open_notes(d).get(k):
        why.append(f"{k}: open notes: send them to Claude first")
    return why


def state(d: Path, k: str, acts: dict = None, pending: bool = False) -> str:
    """not_reached (not drawn) · ready · waiting · approved · stale."""
    fp = fingerprint(d, k, acts)
    a = _approved(d).get(KEY.format(k))
    old = None                                    # the fingerprint before specs/081, read only when needed
    if a:
        if a.get("fingerprint") == fp:
            return "approved"
        old = fingerprint(d, k, acts, legacy=True)
        if a.get("fingerprint") == old:
            return "approved"                         # approved before 081, nothing changed since
    if not a and not (Path(d) / DIR / f"{k}.jpg").is_file():
        return "not_reached"
    sent = (_rounds(d).get(k) or {}).get("sent_fp")
    if sent and sent != fp and old is None:
        old = fingerprint(d, k, acts, legacy=True)
    resent = pending or (bool(sent) and sent in (fp, old))
    # approved before, changed since: "waiting" once it was sent again as it is now (a resent round), else stale
    return ("waiting" if resent else "stale") if a else ("waiting" if resent else "ready")


def items(d: Path, pending: bool = False) -> list:
    acts = load(d)
    ap = _approved(d)
    return [{"id": k, "state": state(d, k, acts, pending), "approved_at": (ap.get(KEY.format(k)) or {}).get("at"),
             "shots": a.get("shots") or []} for k, a in acts.items()]


def overall(d: Path, pending: bool = False) -> str:
    st = [i["state"] for i in items(d, pending)]
    if not st:
        return "not_reached"
    if all(s == "approved" for s in st):
        return "approved"
    if pending:
        return "waiting"
    if "stale" in st:
        return "stale"
    return "not_reached" if all(s == "not_reached" for s in st) else "ready"


def approve(d: Path, k: str, base: str = None, source: str = "chat", by: str = "local") -> tuple:
    from filmcheck import points
    d = Path(d)
    acts = load(d)
    if k not in acts:
        return 2, [f"no action {k}"]
    fp = fingerprint(d, k, acts)
    if base is not None and base != fp:
        return 4, [f"{k} changed since it was shown: reload"]
    why = problems(d, k, acts)
    if why:
        return 1, why

    def f(rv):
        rv["approved"][KEY.format(k)] = {"fingerprint": fp, "at": points.now(), "by": by or "local", "source": source}
        rv["rejected"].pop(KEY.format(k), None)
    points._save(d, f)
    return 0, []


def approve_clean(d: Path, source: str = "chat", by: str = "local") -> tuple:
    done, why = [], []
    for it in items(d):
        if it["state"] == "approved":
            continue
        code, w = approve(d, it["id"], None, source, by)
        if code:
            why += w[:3]
        else:
            done.append(it["id"])
    return done, why


def send(d: Path, names=None) -> dict:
    from filmcheck import points
    d = Path(d)
    acts = load(d)
    p = d / ROUNDS
    p.parent.mkdir(parents=True, exist_ok=True)
    with shotnotes.locked(p):
        r = _rounds(d)
        sent = {}
        for it in items(d):
            k = it["id"]
            if names and k not in names or it["state"] == "approved" or not names and it["state"] == "not_reached":
                continue
            why = [w for w in problems(d, k, acts) if "open notes" not in w]
            if why:
                raise ActionError(f"{k} cannot be sent: " + "; ".join(why[:4]))
            row = r.setdefault(k, {})
            row["round"] = int(row.get("round") or 0) + 1
            row["sent_at"] = points.now()
            row["sent_fp"] = fingerprint(d, k, acts)
            sent[k] = row["round"]
        shotnotes.write_atomic(p, (json.dumps(r, indent=1) + "\n").encode())
    return sent


def gate(d: Path) -> list:
    return [f"Action {i['id']} is {i['state'].replace('_', ' ')} (approve it on the job page)" for i in items(d)
            if i["state"] != "approved"]


def unapproved_shots(d: Path, shots) -> dict:
    """{shot: [actions not approved yet]} for the Board of a part (FR-021)."""
    if not applies(d):
        return {}
    want, out = set(shots), {}
    for it in items(d):
        if it["state"] == "approved":
            continue
        for s in it["shots"]:
            if s in want:
                out.setdefault(s, []).append(it["id"])
    return out


# ---------- the flipbook and the clip ----------
def _meta(d: Path) -> dict:
    try:
        return json.loads((Path(d) / DIR / "drawn.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _draw(d: Path, rows: list, out: Path) -> None:
    job = {"out": str(out), "w": FRAME_W, "frames": [{"key": k, "t": t} for k, t in rows]}
    jp = out / "job.json"
    jp.write_text(json.dumps(job), encoding="utf-8")
    p = subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", "frames", str(Path(d).resolve()), str(jp)],
                       capture_output=True, text=True)
    if p.returncode:
        raise ActionError(f"remotion frames failed: {(p.stderr or p.stdout).strip()[-300:]}", "render",
                          3 if p.returncode == 3 else 1)
    line = [x for x in p.stdout.splitlines() if x.startswith("{")]
    if line and json.loads(line[-1]).get("mode") == "software":
        raise ActionError("the frames were drawn in software, not on the GPU: stop and ask the owner", "render", 3)


def _clip(d: Path, s: str, out: Path) -> bool:
    """A clip of the sample shot with its voice: cut from the film's latest video when that video has the shot's current
    code, otherwise drawn on the GPU (half size). Software refused (exit 3)."""
    from filmcheck import board
    try:
        r = board.cut_clips(Path(d), [s], say=lambda *_: None)
    except Exception:          # noqa: BLE001 - no video yet: drawn below
        r = {}
    src = Path(d) / board.CLIP_DIR / f"{s}.mp4"
    if s in r.get("cut", []) and src.is_file():
        import shutil
        shutil.copyfile(src, out)
        return True
    F, doc = _rm(d)
    import fixer
    try:
        fixer.render_clip(doc, s, out)
    except F.RmError as e:
        raise ActionError(f"the clip of {s} could not be drawn: {e.message}", "render", 3 if e.code == "software" else 1)
    return True


def build(d: Path, names=None, draw=None, clip=None, say=print) -> dict:
    """Flipbooks (5 frames of the sample shot, GPU) and clips of the named actions (default: those not drawn)."""
    from PIL import Image
    from filmcheck import rmanimatic
    d = Path(d)
    acts = load(d)
    why = check(d, acts)
    if why:
        raise ActionError("; ".join(why[:6]), "bad", 2)
    want = [k for k in (names or acts) if k in acts and (names or not drawn(d, k))]
    if not want:
        say("= every action is drawn")
        return {"drawn": []}
    tl = {s["id"]: s for s in rmanimatic.timeline(d)["shots"]}
    fps = rmanimatic.timeline(d)["fps"]
    rows = []
    for k in want:
        s = tl[acts[k]["sample"]]
        n = s["b"] - s["a"]
        rows += [(f"{k}__{i}", (s["a"] + round(i * (n - 1) / (FRAMES - 1))) / fps) for i in range(FRAMES)]
    out_dir = d / DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = _meta(d)
    with tempfile.TemporaryDirectory() as tmp:
        (draw or _draw)(d, rows, Path(tmp))
        for k in want:
            ims = [Image.open(Path(tmp) / f"{k}__{i}.jpg").convert("RGB") for i in range(FRAMES)]
            w, h = ims[0].size
            strip = Image.new("RGB", (w * FRAMES + 4 * (FRAMES - 1), h), (12, 16, 22))
            for i, im in enumerate(ims):
                strip.paste(im, (i * (w + 4), 0))
            strip.save(out_dir / f"{k}.jpg", quality=88)
            has_clip = (clip or _clip)(d, acts[k]["sample"], out_dir / f"{k}.mp4")
            meta[k] = {"fp": fingerprint(d, k, acts), "clip": bool(has_clip)}
            say(f"✓ {k}: flipbook of {acts[k]['sample']}" + (" + clip" if has_clip else " (no clip: the film's video is older)"))
    shotnotes.write_atomic(out_dir / "drawn.json", (json.dumps(meta, indent=1) + "\n").encode())
    return {"drawn": want}


# ---------- notes ----------
def notes_base(d: Path) -> str:
    return NOTES.base(Path(d))


def note_add(d: Path, k: str, text: str, x=None, y=None, frame: int = None, by: str = "owner", b: str = None,
             images=None) -> dict:
    from filmcheck import design
    d = Path(d)
    try:
        NOTES.check_base(d, b)
        if k not in load(d):
            raise ActionError(f"no action {k or '?'}", "bad", 2)
        x, y = pins.xy(x if x is not None else 50, y if y is not None else 50)
        imgs = list(images or [])
        if len(imgs) > shotnotes.MAX_IMAGES:
            raise ActionError(f"a note can have up to {shotnotes.MAX_IMAGES} pictures", "bad_image", 2)
        for im in imgs:
            if not design.image_path(d, im).is_file():
                raise ActionError(f"no picture {im}", "bad_image", 2)
        if imgs and not (text or "").strip():
            text = "(see the picture)"
        book = NOTES.load(d)
        n = NOTES.new(book, k, by=by, x=x, y=y, text=pins.text(text),
                      **({"frame": int(frame)} if frame is not None else {}), **({"images": imgs} if imgs else {}))
        NOTES.write(d, book)
        return n
    except pins.PinError as e:
        raise ActionError(e.message, e.code, e.exit_code()) from None


def note_remove(d: Path, nid: str, b: str = None) -> None:
    try:
        for key, n in NOTES.all_notes(NOTES.load(Path(d))):
            if n.get("id") == nid:
                NOTES.delete(Path(d), key, nid, b)
                return
    except pins.PinError as e:
        raise ActionError(e.message, e.code, e.exit_code()) from None
    raise ActionError(f"no note {nid}", "no_note", 2)


def note_reply(d: Path, nid: str, text: str, done: bool = None, b: str = None) -> dict:
    try:
        return NOTES.reply(Path(d), nid, text, done, b)
    except pins.PinError as e:
        raise ActionError(e.message, e.code, e.exit_code()) from None


def notes_summary(d: Path) -> str:
    by = open_notes(d)
    n = sum(len(v) for v in by.values())
    return f"{n} Actions note{'' if n == 1 else 's'} on: {', '.join(sorted(by))}" if n else ""


def summary(d: Path, pending: bool = False) -> dict:
    d = Path(d)
    acts = load(d)
    meta = _meta(d)
    opn = open_notes(d)
    ap = _approved(d)
    rows = []
    for k, a in acts.items():
        rows.append({"id": k, "label": a.get("label") or k, "sample": a.get("sample"), "shots": a.get("shots") or [],
                     "how": a.get("how") or [], "state": state(d, k, acts, pending), "fingerprint": fingerprint(d, k, acts),
                     "flip": f"{DIR}/{k}.jpg" if (d / DIR / f"{k}.jpg").is_file() else None,
                     "clip": f"{DIR}/{k}.mp4" if (meta.get(k) or {}).get("clip") and (d / DIR / f"{k}.mp4").is_file() else None,
                     "problems": problems(d, k, acts), "open_notes": len(opn.get(k, [])),
                     "approved_at": (ap.get(KEY.format(k)) or {}).get("at")})
    return {"actions": rows, "state": overall(d, pending), "notes": _notes(d), "notes_base": notes_base(d),
            "summary": notes_summary(d), "frames": FRAMES}
