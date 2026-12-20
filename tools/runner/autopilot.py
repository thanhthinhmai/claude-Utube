"""The autopilot (specs/078): it answers the reviewer agent's asks for the owner, so a film job goes on to the end.

It only ever decides an open review point the reviewer asked about (or failed on), with the reviewer's own
recommendation. It never answers a question review (credits, content questions from Claude), never excepts a check,
never replaces a film on the app. At most MAX_AUTOPILOT decisions per step since its last approval; then the owner.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE.parent), str(HERE.parent / "studio")):
    if p not in sys.path:
        sys.path.insert(0, p)

from filmcheck import reviewerset  # noqa: E402

STUCK_S = 30 * 60
APPROVE = re.compile(r"\bapprove\b", re.I)
NOT_APPROVE = re.compile(r"\b(don'?t|do not|not|never|before|after|first|then)\b[^.]{0,40}\bapprove", re.I)


def decide(v: dict) -> tuple:
    """("approve" | "revise", note) from the reviewer's verdict (valid() shape)."""
    failed = [i for i in v.get("items") or [] if i.get("result") != "pass"]
    qs = v.get("questions") or []
    recs = [q.get("recommend") or "" for q in qs]
    says_approve = qs and all(APPROVE.search(r) and not NOT_APPROVE.search(r) for r in recs)
    if not failed and says_approve:
        return "approve", ""
    lines = ["Autopilot (deciding for the owner on the reviewer's questions):"]
    if v.get("summary"):
        lines.append(f"Reviewer: {v['summary']}")
    for i in failed:
        lines.append(f"- {i.get('result')}: {i.get('id')}: {i.get('why')}")
    for q in qs:
        lines.append(f"- Q: {q.get('text')} → do: {q.get('recommend') or (q.get('options') or ['fix it'])[0]}")
    lines.append("First run `workflow status`: rebuild and send for review again any step before this one that is stale "
                 "(each its own review request), then fix what is listed here and send this step again. Never spend "
                 "credits or except a check without the owner: ask with a question review when that is the only way.")
    return "revise", "\n".join(lines)[:3900]


def act(rid: str, d: Path) -> str:
    """Decide review rid for the owner. Returns approved | revised | owner | skipped."""
    from studio import jobs, reviews
    from studio.store import StudioError
    r = reviews.load(rid)
    kind = r["kind"]
    v = r.get("reviewer") or {}
    if r["decision"] or kind not in reviewerset.STEPS or v.get("state") != "done" or v.get("verdict") != "ask":
        return "skipped"
    if reviewerset.autopilot_count(d, kind) >= reviewerset.MAX_AUTOPILOT:
        if not v.get("autopilot_gave_up"):
            from studio import store
            store.doc_update("review", rid, lambda x: x.setdefault("reviewer", {}).update(autopilot_gave_up=True))
            jobs.log(r["job_id"], f"Autopilot: {kind} was sent back {reviewerset.MAX_AUTOPILOT} times; it waits for the owner")
        return "owner"
    value, note = decide(v)
    try:
        reviews.decide(rid, value, note, source="autopilot", by="autopilot")
    except StudioError as e:
        if e.code == "already_decided":
            return "skipped"
        if value == "approve":                       # the studio refused: send it back with the reason instead
            value, note = "revise", decide({**v, "questions": [{"text": f"Approve refused: {e.message[:300]}",
                                                                 "recommend": "fix what blocks it"}]})[1]
            reviews.decide(rid, value, note, source="autopilot", by="autopilot")
        else:
            raise
    reviewerset.autopilot_record(d, rid, kind, value, note)
    return "approved" if value == "approve" else "revised"
