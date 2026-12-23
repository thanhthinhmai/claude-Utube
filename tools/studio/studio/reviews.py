"""Review requests and decisions: first decision wins (data-model.md: Review, Decision)."""
import re
import sys
from pathlib import Path

from . import jobs, resources, store
from .store import StudioError

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))     # tools/: filmcheck (review points, specs/026)

# job log text is English (005); question and treatment are for online film jobs (007 FR-014)
KINDS = {"style-1": "review 1", "style-2": "review 2", "question": "question", "treatment": "treatment review",
         "script": "script review", "cast": "cast review", "camera": "camera review", "board": "board review", "voice": "voice review", "animatic": "animatic review", "shots": "shots review", "mix": "mix review",
         "publish": "publish review", "design": "design review", "video": "video review",
         "actions": "actions review"}
POINT_KINDS = ("script", "cast", "camera", "design", "board", "voice", "animatic", "actions", "shots", "video", "mix",
               "publish")   # review points (specs/026, 034, 035, 039, 076)
VALUES = {"approve", "revise", "accept_anyway", "stop"}
LABEL = {"approve": "Approve", "revise": "Request changes", "accept_anyway": "Accept anyway", "stop": "Stop"}   # = DECISION in web/app.js
SOURCES = {"ui", "chat", "api", "reviewer", "autopilot"}   # reviewer: the reviewer agent (specs/077)
ID = re.compile(r"^r-\d{8}-\d{6}-[0-9a-f]{4}$")
RESUME_AFTER = 60       # decided, but nobody waited for this long → the job waits to be resumed
MAX_SUMMARY = 200_000
MAX_QUESTIONS = 3       # questions the studio may ask about one film (spec FR-014)


def check_id(rid: str) -> str:
    if not ID.match(rid or ""):
        raise StudioError("not_found", f"không có yêu cầu duyệt \"{rid}\"", 404)
    return rid


def load(rid: str, owner: str = None) -> dict:
    r = store.doc_get("review", check_id(rid))
    if not r or (owner and r.get("owner") != owner):
        raise StudioError("not_found", f"không có yêu cầu duyệt \"{rid}\"", 404)
    r["decision"] = _decision(rid)
    return r


def create(job_id: str, kind: str, set_name: str, summary_md: str, final_round: bool = False) -> dict:
    job = jobs.load(job_id)
    if kind not in KINDS:
        raise StudioError("invalid", "loại duyệt phải là " + ", ".join(sorted(KINDS)), 422)
    if len(summary_md.encode()) > MAX_SUMMARY:
        raise StudioError("invalid", "bản tóm tắt quá dài (tối đa 200 KB)", 422)
    if kind in POINT_KINDS and (job.get("kind") != "film" or film_folder(job) is None):
        raise StudioError("invalid", f"a {KINDS[kind]} needs a film job whose film folder exists", 422)
    if kind.startswith("style-") or set_name:         # question and treatment reviews have no reference set
        resources.check_name(set_name)
    if kind == "question" and sum(1 for x in job["review_ids"] if (store.doc_get("review", x) or {}).get("kind") == "question") >= MAX_QUESTIONS:
        raise StudioError("too_many_questions", f"mỗi phim chỉ hỏi lại tối đa {MAX_QUESTIONS} câu", 422)
    compare = None
    if kind == "style-2":
        compare = store.read_json(resources.set_dir(set_name) / "proof" / "compare.json")
        if not compare:
            raise StudioError("invalid", f"chưa có references/{set_name}/proof/compare.json: chạy learn compare trước", 422)
        compare = {k: compare.get(k) for k in ("luma_diff", "sat_median_diff", "dark_diff_pp", "palette_matched",
                                                "palette_needed", "pass", "round", "ref", "ours",
                                                "ref_palette", "our_palette")}
    r = {"id": jobs.new_id("r"), "owner": job.get("owner", "local"), "job_id": job_id, "kind": kind, "created_at": store.now_iso(),
         "summary_md": summary_md, "set": set_name or None, "compare": compare,
         "final_round": bool(final_round and kind == "style-2"), "waiting": {"last_poll_at": None}}
    store.doc_put("review", r["id"], r)
    if kind == "cast":                               # specs/034: Claude sends the cast again, the redraw lot is over
        _cast_notes(lambda cn, d: cn.end_lot(d), job)
    if kind == "animatic":                           # specs/035: the draft is back for review, the notes round is over
        _anim_notes(lambda an, d: an.notes_end(d), job)
    if kind == "mix":                                # specs/037: Claude sends the mix again, the sound-notes lot is over
        _sound_notes(lambda sn, d: sn.end_lot(d), job)
    if kind == "camera":                             # specs/039: the options are back for review, the notes lot is over
        _cam_notes(lambda cn, d: cn.end_lot(d), job)
    if kind == "board":                              # specs/045: the Board is back for review, the notes lot is over
        _board_notes(lambda bn, d: bn.end_lot(d), job)

    def f(j):
        if j["status"] in jobs.FINAL:
            raise StudioError("finished", "việc đã kết thúc", 409)
        j["status"] = "waiting_review"
        j["step"] = f"Waiting for {KINDS[kind]}"
        j["review_ids"].append(r["id"])
        j["log"].append(jobs._line(f"{KINDS[kind].capitalize()} requested"))
    jobs.update(job["id"], f)
    r["decision"] = None
    return r


def _cast_notes(fn, job: dict):
    """Run fn(castnotes, film folder); a broken notes file never blocks the review itself."""
    d = film_folder(job)
    if d is None:
        return None
    try:
        from filmcheck import castnotes
        return fn(castnotes, d)
    except Exception:                                # noqa: BLE001
        return None


def _anim_notes(fn, job: dict):
    """Run fn(animatic, film folder); a broken notes file never blocks the review itself."""
    d = film_folder(job)
    if d is None:
        return None
    try:
        from filmcheck import animatic
        return fn(animatic, d)
    except Exception:                                # noqa: BLE001
        return None


def _sound_notes(fn, job: dict):
    """Run fn(soundnotes, film folder) for an AE film's Sound notes (specs/037); never blocks the review itself."""
    d = film_folder(job)
    if d is None or not (d / "sound" / "notes.json").is_file():
        return None
    try:
        from filmcheck import soundnotes
        return fn(soundnotes, d)
    except Exception:                                # noqa: BLE001
        return None


def _board_notes(fn, job: dict):
    """Run fn(board, film folder) for an AE film's Board notes (specs/045); never blocks the review itself."""
    d = film_folder(job)
    if d is None or not (d / "board" / "notes.json").is_file():
        return None
    try:
        from filmcheck import board
        return fn(board, d)
    except Exception:                                # noqa: BLE001
        return None


def _wf_notes(kind: str, fn, job: dict):
    """Run fn(module, film folder) for a Remotion film's Design or Video notes (specs/076); never blocks the review."""
    d = film_folder(job)
    if d is None:
        return None
    try:
        from filmcheck import design, partvideo
        return fn(design if kind == "design" else partvideo, d)
    except Exception:                                # noqa: BLE001
        return None


def _rm2_notes(kind: str, job: dict):
    """The open notes of a workflow v2 film's Camera, Animatic or Actions (specs/076 wave 2), or None for other films."""
    d = film_folder(job)
    if d is None:
        return None
    try:
        from filmcheck import points
        if not points.rm_camera(d):
            return None
        from filmcheck import rmactions, rmanimatic, rmcamera
        return {"camera": rmcamera, "animatic": rmanimatic, "actions": rmactions}[kind].notes_summary(d)
    except Exception:                                # noqa: BLE001
        return None


def _cam_notes(fn, job: dict):
    """Run fn(camnotes, film folder) for an AE film's Camera notes (specs/039); never blocks the review itself."""
    d = film_folder(job)
    if d is None or not (d / "camera" / "notes.json").is_file():
        return None
    try:
        from filmcheck import camnotes
        return fn(camnotes, d)
    except Exception:                                # noqa: BLE001
        return None


def film_folder(job: dict):
    from . import donesofar
    return donesofar.film_dir(job)


def animatic_summary(job: dict) -> str:
    """"N notes on: S2, S6" for "Send notes to Claude" at the Animatic (specs/035)."""
    return _anim_notes(lambda an, d: an.notes_summary(d), job) or ""


def _parts_round(d) -> None:
    """The Board review of a film in parts closes once the parts sent in this round are approved (each with its own
    "Approve <part>"): the job then goes on to those parts' videos, and the other parts come in later rounds."""
    from filmcheck import boardparts
    sm = boardparts.summary(d)
    waiting = [p["id"] for p in sm if p["state"] == "waiting"]
    if not any(p["state"] == "approved" for p in sm):
        raise StudioError("checks_not_passed", "approve a part first (Approve <part> on the Board)", 422)
    if waiting:
        raise StudioError("checks_not_passed", f"approve the parts sent for review first: {', '.join(waiting)}", 422)


def _round(d, mod, what: str, by=None, source: str = "ui") -> list:
    """specs/076 R10/R11: a step reviewed in rounds (Camera scenes, Actions). "Approve <step>" approves every item sent
    in this round that is clean (the owner may also approve them one by one first); an item with a problem (a camera
    that does not do its words, an open note) keeps the round open and is named. Items of later rounds (not drawn or
    not sent yet) are left alone. Returns the ids approved here."""
    its = mod.items(d)
    if not any(i["state"] in ("approved", "waiting") for i in its):
        raise StudioError("checks_not_passed", f"no {what} was sent for review yet", 422)
    done, why = [], []
    for i in its:
        if i["state"] != "waiting":
            continue
        code, w = mod.approve(d, i["id"], None, source, by or "owner")
        if code:
            why.append(f"{i['id']}: {(w or ['cannot be approved'])[0]}")
        else:
            done.append(i["id"])
    if why:
        raise StudioError("checks_not_passed", f"{len(why)} {what}(s) cannot be approved yet: " + "; ".join(why[:5])
                          + (f" (approved: {', '.join(done)})" if done else ""), 422)
    return done


def point_decision(r: dict, value: str, note: str, source: str, base, by, anyway: bool = False) -> None:
    """A review point (specs/026 R3): approve records the approval in the film's checks.json, on the content shown
    (base) and only when the point's checks pass; revise records the rejection. Raises StudioError otherwise."""
    from filmcheck import points
    d = film_folder(jobs.load(r["job_id"]))
    if d is None:
        raise StudioError("not_found", "the film folder of this job is gone", 404)
    if value == "revise":
        points.reject(d, r["kind"], note, by or r.get("owner") or "local")
        return
    if r["kind"] == "board" and points.is_workflow(d):
        if source in ("reviewer", "autopilot"):     # specs/077/078: approve the clean parts it looked at
            from filmcheck import boardparts
            boardparts.approve_clean(d, source, by or source)
        _parts_round(d)                             # specs/076: a Board in parts is approved part by part
        return
    if r["kind"] == "video" and points.is_workflow(d):
        from filmcheck import partvideo             # specs/076: part videos in rounds; later parts come in later rounds
        _round(d, partvideo, "part video", by, source if source in ("reviewer", "autopilot") else "ui")
        return
    if r["kind"] == "camera" and points.rm_camera(d):
        from filmcheck import rmcamera              # specs/076 R10: Camera scene by scene, in rounds
        _round(d, rmcamera, "scene", by, source if source in ("reviewer", "autopilot") else "ui")
        return
    if r["kind"] == "actions" and points.rm_camera(d):
        from filmcheck import rmactions             # specs/076 R11: action by action, in rounds
        _round(d, rmactions, "action", by, source if source in ("reviewer", "autopilot") else "ui")
        return
    code, why = points.approve(d, r["kind"], base, "api" if source == "api" else source, by or r.get("owner") or "local", r["id"],
                               anyway=anyway and source == "ui")
    if code == 1 and r["kind"] == "animatic" and any("approve anyway?" in w for w in why):
        raise StudioError("needs_anyway", "; ".join(why), 422)    # FR-010: only the owner, from the page, approves anyway
    if code == 4:
        raise StudioError("changed", "the film changed since you opened it: reload the page", 409)
    if code:
        raise StudioError("checks_not_passed", "; ".join(why), 422)
    if r["kind"] == "cast":                         # specs/034 FR-015: "Approve cast" saves to the channel's cast
        from filmcheck import castlib
        castlib.save_if_wanted(d, None, by or r.get("owner"))


def decide(rid: str, value: str, note: str = None, source: str = "ui", base: str = None, by: str = None,
           anyway: bool = False) -> dict:
    r = load(rid)
    note = (note or "").strip()
    if value not in VALUES:
        raise StudioError("value_not_allowed", "quyết định không hợp lệ", 422)
    if source not in SOURCES:
        raise StudioError("invalid", "nguồn phải là ui, chat hoặc api", 422)
    if r["kind"] in POINT_KINDS and value not in ("approve", "revise"):
        raise StudioError("value_not_allowed", "a review point is approved or sent back with a note", 422)
    if value in ("accept_anyway", "stop") and not (r["kind"] == "style-2" and r["final_round"]):
        raise StudioError("value_not_allowed", "chỉ chọn được khi đã hết vòng sửa ở lần duyệt 2", 422)
    if r["kind"] == "question" and value != "approve":
        raise StudioError("value_not_allowed", "câu hỏi chỉ cần trả lời", 422)
    if r["kind"] == "question" and len(note) < 1:
        raise StudioError("note_required", "hãy ghi câu trả lời", 422)
    if r["kind"] == "cast" and value == "revise" and not note:     # "Send notes to Claude" (specs/034 FR-011)
        note = _cast_notes(lambda cn, d: cn.summary(d), jobs.load(r["job_id"])) or ""
    if r["kind"] in ("camera", "animatic", "actions") and value == "revise" and not note:   # 076 wave 2
        note = _rm2_notes(r["kind"], jobs.load(r["job_id"])) or ""
    if r["kind"] == "animatic" and value == "revise" and not note:  # "Send notes to Claude" (specs/035 FR-019)
        note = animatic_summary(jobs.load(r["job_id"]))
    if r["kind"] == "mix" and value == "revise" and not note:      # "Send notes to Claude" on the Sound panel (037)
        note = _sound_notes(lambda sn, d: sn.summary(d), jobs.load(r["job_id"])) or ""
    if r["kind"] == "camera" and value == "revise" and not note:   # "Send notes to Claude" on the Camera page (039)
        note = _cam_notes(lambda cn, d: cn.summary(d), jobs.load(r["job_id"])) or ""
    if r["kind"] == "board" and value == "revise" and not note:    # "Send notes to Claude" on the Board (045)
        note = _board_notes(lambda bn, d: bn.notes_summary(d), jobs.load(r["job_id"])) or ""
    if r["kind"] in ("design", "video") and value == "revise" and not note:   # "Send notes to Claude" (076)
        note = _wf_notes(r["kind"], lambda m, d: m.notes_summary(d), jobs.load(r["job_id"])) or ""
    if value == "revise" and len(note) < 3:
        raise StudioError("note_required", "hãy ghi góp ý (ít nhất 3 ký tự) khi yêu cầu sửa", 422)
    if len(note) > 4000:
        raise StudioError("invalid", "góp ý tối đa 4000 ký tự", 422)
    if r["kind"] in POINT_KINDS:
        if store.doc_get("decision", rid):
            raise StudioError("already_decided", "yêu cầu này đã được duyệt", 409)
        point_decision(r, value, note, source, base, by, anyway)
        if r["kind"] == "cast" and value == "revise":
            _cast_notes(lambda cn, d: cn.start_lot(d, r["job_id"]), jobs.load(r["job_id"]))
        if r["kind"] == "animatic" and value == "revise":
            _anim_notes(lambda an, d: an.notes_start(d, r["job_id"]), jobs.load(r["job_id"]))
        if r["kind"] == "mix" and value == "revise":
            _sound_notes(lambda sn, d: sn.start_lot(d, r["job_id"]), jobs.load(r["job_id"]))
        if r["kind"] == "board" and value == "revise":
            _board_notes(lambda bn, d: bn.start_lot(d, r["job_id"], list(bn.open_notes(d))), jobs.load(r["job_id"]))
        if r["kind"] == "camera" and value == "revise":
            _cam_notes(lambda cn, d: cn.start_lot(d, r["job_id"], cn.open_shots(d)), jobs.load(r["job_id"]))
    d = {"value": value, "note": note, "source": source, "at": store.now_iso()}
    if not store.doc_create("decision", rid, {**d, "owner": r.get("owner", "local")}):
        raise StudioError("already_decided", "yêu cầu này đã được duyệt", 409)
    where = {"ui": "UI", "reviewer": "the reviewer", "autopilot": "the autopilot"}.get(source, "chat")
    if r["kind"] in POINT_KINDS:                    # specs/077/078: the reviewer's rounds and the autopilot's count
        try:
            from filmcheck import reviewerset
            fd = film_folder(jobs.load(r["job_id"]))
            if fd is not None and source != "reviewer":
                reviewerset.reset_rounds(fd, r["kind"])
            if fd is not None and value == "approve":
                reviewerset.approved(fd, r["kind"])
        except Exception:   # noqa: BLE001 - the reviewer's book never blocks a decision
            pass
    jobs.log(r["job_id"], f"{KINDS[r['kind']].capitalize()}: {LABEL[value]} (via {where})" + (f": {note[:200]}" if note else ""))
    return d


CAP_ERROR = "The job used more than its token limit"


def resume_job(job_id: str, by: str = None) -> dict:
    """specs/079: the owner resumes a failed or stopped film job of the app from where it stopped, in the same Claude
    session, with no new charge. A job ended at its token limit needs the limit raised first."""
    from . import quotas
    j = jobs.load(job_id)
    if j.get("kind") != "film" or j["status"] not in ("failed", "stopped") or "charged" not in j:
        raise StudioError("not_allowed", "only a failed or stopped film job of the app can be resumed", 409)
    from . import db
    if not (db.data_dir() / "jobs" / job_id).is_dir():
        raise StudioError("not_allowed", "the work folder of this job is gone: it cannot be resumed", 409)
    cap = quotas.settings()["job_token_cap"]
    if (j.get("error") or "").startswith(CAP_ERROR) and int(j.get("tokens") or 0) >= cap:
        raise StudioError("token_limit", f"the job used {int(j.get('tokens') or 0):,} tokens and the limit is {cap:,}: "
                          "raise the token limit per job in Settings first", 409)
    why = j.get("error") or j["status"]
    msg = (f"The owner resumed this job after it stopped ({why}). Your work is as you left it. First read "
           f"`sh /studio/bin/studio workflow status {(j.get('input') or {}).get('film') or '<film>'}`, then go on from "
           "where you stopped (finish the step you were on and send it for review as usual).")

    def f(x):
        if x["status"] not in ("failed", "stopped"):
            raise StudioError("changed", "the job changed: reload the page", 409)
        x["status"], x["step"], x["error"], x["resume"] = "queued", "Queued", None, msg
        x["log"].append(jobs._line("Resumed by the owner" + (f" ({by})" if by else "")))
    return jobs.update(job_id, f)


def resend_cast(job_id: str, by: str = None) -> dict:
    """specs/034 edge "redraw fails": the film job failed or stopped during a cast redraw; its notes are still open.
    "Send notes again" reopens that same job at the Cast step (no new credit) and the worker resumes Claude's session."""
    from . import quotas
    j = jobs.load(job_id)
    if j.get("kind") != "film" or j["status"] not in ("failed", "stopped") or "charged" not in j:
        raise StudioError("not_allowed", "only a failed or stopped film job of the app can send its notes again", 409)
    d = film_folder(j)
    doc = _cast_notes(lambda cn, f: cn.load(f), j) if d is not None else None
    if not doc or (doc.get("failed_lot") or {}).get("job") != job_id:
        raise StudioError("not_allowed", "this job did not stop during a cast redraw, or its film folder is gone", 409)
    if not _cast_notes(lambda cn, f: sum(cn.open_counts(f).values()), j):
        raise StudioError("no_notes", "there are no open notes to send", 422)
    with db_read() as con:
        n = con.execute("SELECT COUNT(*) FROM docs WHERE kind = 'job' AND owner = ? AND status IN (?, ?, ?, ?)",
                        (j["owner"], *quotas.OPEN)).fetchone()[0]
    if n >= quotas.MAX_OPEN:
        raise StudioError("too_many_queued", f"at most {quotas.MAX_OPEN} unfinished jobs per account", 409)

    if not j.get("charged"):                      # a studio failure gave the credit back: the film takes it again
        from . import accounts
        acc = accounts.get(j["owner"])
        if acc is None or quotas.used(j["owner"], "film") >= quotas.limit(acc, "film"):
            e = StudioError("quota_exceeded", "no film credit left this month to finish this film", 402)
            e.extra = {"resets_at": quotas.next_reset_vn().isoformat(timespec="seconds")}
            raise e

    def f(x):
        if x["status"] not in ("failed", "stopped"):
            raise StudioError("changed", "the job changed: reload the page", 409)
        x["status"], x["error"] = "waiting_review", None          # create() below adds the cast review to it
        if not x.get("charged"):
            x["charged"] = True
            x["log"].append(jobs._line("Credit used again (it was given back when the redraw failed)"))
        x["log"].append(jobs._line("Reopened to send the cast notes again"))
    jobs.update(job_id, f)
    r = create(job_id, "cast", None, "Cast notes sent again after the redraw did not finish.")
    decide(r["id"], "revise", "", "ui", by=by)
    return jobs.load(job_id)


def db_read():
    from . import db
    return db.read()


def poll(rid: str):
    """One check by `review wait`: records that someone is waiting, returns the decision or None."""
    check_id(rid)
    with store.lock(rid):
        r = store.doc_get("review", rid)
        if not r:
            raise StudioError("not_found", f"không có yêu cầu duyệt \"{rid}\"", 404)
        r["waiting"] = {"last_poll_at": store.now_iso()}
        store.doc_put("review", rid, r)
    return _decision(rid)


def _decision(rid: str):
    d = store.doc_get("decision", rid)
    if d:
        d.pop("owner", None)
    return d


def open_reviews(j: dict) -> list:
    """specs/081: the job's reviews still waiting for a decision, newest first. A review sent again later of the same
    kind replaces the earlier one (that one is not waited for any more). Claude may send two at once (Camera and
    Actions): the job goes on only when none is open."""
    latest = {}
    for n, rid in enumerate(j.get("review_ids") or []):
        try:
            r = load(rid)
        except StudioError:
            continue
        latest[r["kind"]] = (n, r)
    return [r for _, r in sorted(latest.values(), key=lambda x: x[0], reverse=True) if not r["decision"]]


def resume(rid: str, d: dict) -> None:
    r = load(rid)
    jobs.set_status(r["job_id"], "running", f"Resumed after {KINDS[r['kind']]}: {LABEL[d['value']]}")


def all_reviews(status: str = None, owner: str = None) -> list:
    out = []
    for r in store.doc_list("review", owner):
        r["decision"] = _decision(r["id"])
        if status == "pending" and r["decision"]:
            continue
        if status == "decided" and not r["decision"]:
            continue
        out.append(r)
    out.sort(key=lambda r: r["created_at"], reverse=True)
    return out


def job_view(j: dict) -> dict:
    """A job as shown: inactive when stale; waiting_resume when its last review is decided but nobody picked it up."""
    v = dict(j)
    v.pop("film_dir", None)                      # specs/025: a server path, never shown
    v["status"] = jobs.shown_status(j)
    if j["status"] == "waiting_review" and j["review_ids"]:
        try:
            last = load(j["review_ids"][-1])
        except StudioError:
            return v
        if last["decision"] and store.age_seconds(last["waiting"].get("last_poll_at")) > RESUME_AFTER:
            v["status"] = "waiting_resume"
    return v
