"""Moving approved model sheets from a separate sheet film into a film's own Design step (specs/076 FR-028, SC-002).

Before 076 the owner approved coin-flip's characters and sets on a separate film (coin-flip-sheet), whose Board parts
"Characters" and "Sets" hold the approved stills (board/.approved/<part>.json, grey copies at 1/12, specs/075 FR-011).
`remotion workflow on <film> --from <sheet film> --map Characters=cast,Sets=sets` draws the film's own sheets and
compares them in order with the sheet film's part: the n-th sheet of the group against the n-th shot of the part. First
the sheet film's still must still be the approved one (its grey copy matches); then its picture (the still less its label
band) is compared with the sheet. A group whose every picture matches is approved as carried; any other group stays for
the owner, with the sheets that differ named. Flipbooks of several frames are never compared (one frame per still only)."""
from pathlib import Path

import json
import subprocess

from filmcheck import boardparts, design, picapprove, points

LABEL_H = 22                     # the label band under a Board still (tools/remotion/flipbook.py)


def _size(p: Path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "json", str(p)], capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except (ValueError, KeyError, IndexError):
        return None


def _same(still: Path, sheet) -> bool:
    """The still's picture (above its label band, one 16:9 frame) looks like the sheet."""
    wh = _size(still)
    if not sheet or not wh or abs(wh[0] / max(1, wh[1] - LABEL_H) - 16 / 9) > 0.03:
        return False
    return picapprove.same_picture(picapprove.fit_thumb(still, LABEL_H) or b"", picapprove.fit_thumb(sheet) or b"")


def _parse_map(text: str) -> list:
    out = []
    for pair in [x for x in str(text or "").split(",") if x.strip()]:
        part, _, group = pair.partition("=")
        if group.strip().lower() not in design.GROUPS:
            raise design.DesignError(f"--map {pair}: the group is cast, sets or props")
        out.append((part.strip(), group.strip().lower()))
    if not out:
        raise design.DesignError("--map Part=group,… (e.g. Characters=cast,Sets=sets)")
    return out


def carry_from(d: Path, src: Path, mapping: str, say=print, draw=None) -> list:
    """Lines to print, one per group."""
    d, src = Path(d), Path(src)
    if not design.exists(d):
        raise design.DesignError(f"{d.name} has no episode/design.tsx yet: write its sheets (in the order of the sheet "
                                 f"film's parts), then run again")
    lines = []
    design.build(d, say=say, draw=draw)
    shas, b = design.src_shas(d), design.load(d)
    approved = points.load(src)["approved"]
    for part, group in _parse_map(mapping):
        if not approved.get(boardparts.KEY.format(part)):
            lines.append(f"{group}: {src.name} part {part} is not approved: nothing to carry")
            continue
        snap = picapprove.load(boardparts._pics_path(src, part))
        try:
            src_shots = boardparts._get(src, part)
        except Exception as e:                       # noqa: BLE001 (BoardError)
            lines.append(f"{group}: {getattr(e, 'message', e)}")
            continue
        ids = design.group_ids(d, group)
        if len(ids) != len(src_shots):
            lines.append(f"{group}: {len(ids)} sheets but {part} has {len(src_shots)} stills: write the sheets in the same order")
            continue
        pics = design._pics(d, ids, shas, b)
        stills = {s: src / "board" / f"{s}.jpg" for s in src_shots}
        kept = picapprove.matches(snap, stills)               # the sheet film's stills are still the approved ones
        if not all(kept.values()):
            lines.append(f"{group}: {src.name} {part} changed since it was approved "
                         f"({', '.join(s for s, k in kept.items() if not k)}): the owner reviews this group")
            continue
        bad = [i for i, s in zip(ids, src_shots) if not _same(stills[s], pics.get(i))]
        if bad:
            lines.append(f"{group}: {len(ids) - len(bad)}/{len(ids)} pictures match {src.name} {part}; "
                         f"differ: {', '.join(bad)} (the owner reviews this group)")
            continue
        src_by = approved[boardparts.KEY.format(part)]
        fp = design.fingerprint(d, group, shas)

        def f(rv, group=group, fp=fp, src_by=src_by):
            rv["approved"][design.KEY.format(group)] = {"fingerprint": fp, "at": src_by.get("at") or points.now(),
                                                        "by": src_by.get("by") or "owner",
                                                        "source": f"carried from {src.name} {part}", "carried_at": points.now()}
        points._save(d, f)
        picapprove.snapshot(design._snap_path(d, group), {s: p for s, p in pics.items() if p}, design._aux(d, ids))
        lines.append(f"{group}: approved (carried from {src.name} {part}, {len(ids)}/{len(ids)} pictures match)")
    return lines
