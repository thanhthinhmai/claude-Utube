"""specs/067 US2 (T014): measure each followed shot of a rendered film with the tracker that measured the reference
(style-learn sl.camtrack.measure) and compare it with its reference shot (research R5). Renders nothing.

Tolerances: same move; |zoom| within ZOOM_TOL points; ease within EASE_TOL at each quarter; drift in the same direction
on each axis where the reference drifts more than DRIFT_MIN px (1080p). Writes out/compare.json."""
import json
import statistics
import sys
from pathlib import Path

import follow as FW
import refdata

ZOOM_TOL, EASE_TOL, DRIFT_MIN = 1.0, 0.10, 15.0
KEYS = ("move", "zoom_pct", "ease", "drift_px", "start_speed", "reliable")


def _camtrack():
    sl = str(Path(__file__).resolve().parents[1] / "style-learn")
    if sl not in sys.path:
        sys.path.insert(0, sl)
    from sl import camtrack
    return camtrack


def verdict(ref: dict, film: dict) -> tuple:
    """(differences, ok, reasons) of one shot: pure, on two measurements {move, zoom_pct, ease, drift_px}."""
    why = []
    rz, fz = abs(float(ref.get("zoom_pct") or 0)), abs(float(film.get("zoom_pct") or 0))
    d = {"move": ref.get("move") == film.get("move"), "zoom": round(abs(rz - fz), 2), "ease": None, "drift_sign": True}
    if not d["move"]:
        why.append(f"move {film.get('move')} (reference {ref.get('move')})")
    if d["zoom"] > ZOOM_TOL:
        why.append(f"zoom {fz:.2f} % (reference {rz:.2f} %, off {d['zoom']:.2f} points > {ZOOM_TOL:g})")
    re_, fe = ref.get("ease"), film.get("ease")
    if re_ and fe:
        d["ease"] = [round(abs(float(a) - float(b)), 3) for a, b in zip(re_, fe)]
        worst = max(d["ease"])
        if worst > EASE_TOL:
            q = d["ease"].index(worst) + 1
            why.append(f"ease off {worst:.2f} at quarter {q} (> {EASE_TOL:g})")
    rd, fd = ref.get("drift_px") or [0, 0], film.get("drift_px") or [0, 0]
    for ax, a, b in (("x", rd[0], fd[0]), ("y", rd[1], fd[1])):
        if abs(float(a)) > DRIFT_MIN and float(a) * float(b) <= 0:
            d["drift_sign"] = False
            why.append(f"drift {ax} {float(b):+.0f} px, reference {float(a):+.0f} px (other way)")
    return d, not why, why


def compare(d: Path, video: Path = None, only=None, measure=None) -> dict:
    """Measure the film's followed shots (or only those) and compare. measure(path, t0, t1) defaults to camtrack."""
    d = Path(d)
    p = FW.plan(d)
    tl = json.loads((d / "episode" / "timeline.json").read_text(encoding="utf-8"))
    fps = float(tl.get("fps") or 30)
    if video is None:
        slug = json.loads((d / "film.json").read_text(encoding="utf-8")).get("slug") or d.name
        for name in (f"{slug}-final.mp4", f"{slug}-raw.mp4"):
            if (d / "out" / name).is_file():
                video = d / "out" / name
                break
    if video is None or not Path(video).is_file():
        raise FW.FollowError(f"no rendered video in {d / 'out'}: render the film first, or give --video", 3)
    if measure is None:
        ct = _camtrack()
        measure = lambda path, a, b: ct.measure(str(path), a, b, trim_in=ct.CUT_TRIM, trim_out=ct.CUT_TRIM)  # noqa: E731
    fol = FW.block(d)
    cams = {}
    rows = []
    for seg in tl["segments"]:
        sid = seg["shot"]
        if only and sid not in only:
            continue
        ent = fol["shots"].get(sid)
        if not ent or not ent.get("ref"):
            continue
        v, rs = refdata.parse_ref(ent["ref"])
        if v not in cams:
            cams[v] = refdata.camera(fol["set"], v)
        ref = cams[v].get(rs)
        if ref is None:
            rows.append({"id": sid, "ref": ent["ref"], "ok": False, "why": ["no reference measurement"]})
            continue
        fm = measure(video, seg["a"] / fps, seg["b"] / fps)
        dd, ok, why = verdict(ref, fm)
        row = {"id": sid, "ref": ent["ref"], "ref_m": {k: ref.get(k) for k in KEYS}, "film_m": {k: fm.get(k) for k in KEYS},
               "d": dd, "ok": ok, "why": why}
        if sid in p["shots"] and p["shots"][sid].get("why"):
            row["override"] = p["shots"][sid]["why"]
        rows.append(row)
    meas = [r for r in rows if "d" in r]
    zs = [r["d"]["zoom"] for r in meas]
    es = [max(r["d"]["ease"]) for r in meas if r["d"]["ease"]]
    summary = {"move": f"{sum(1 for r in meas if r['d']['move'])}/{len(meas)}",
               "zoom_p50": round(statistics.median(zs), 2) if zs else None,
               "ease_p50": round(statistics.median(es), 3) if es else None,
               "out": [r["id"] for r in rows if not r["ok"]], "own": p["own"], "video": str(video)}
    res = {"shots": rows, "summary": summary}
    (d / "out").mkdir(exist_ok=True)
    (d / "out" / "compare.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    return res


def table(res: dict) -> list:
    f = lambda v: "-" if v is None else (f"{v:.2f}" if isinstance(v, float) else str(v))  # noqa: E731
    out = [f"{'shot':5} {'ref':10} {'move ref/film':14} {'zoom % ref/film':18} {'ease ref → film':40} {'drift ref':12} {'drift film':12} ok"]
    for r in res["shots"]:
        if "d" not in r:
            out.append(f"{r['id']:5} {r['ref']:10} ✗ {'; '.join(r['why'])}")
            continue
        a, b = r["ref_m"], r["film_m"]
        dr = lambda m: str([round(x) for x in (m.get("drift_px") or [0, 0])])  # noqa: E731
        out.append(f"{r['id']:5} {r['ref']:10} {a['move'] + '/' + str(b['move']):14} {f(a['zoom_pct']) + ' / ' + f(b['zoom_pct']):18} "
                   f"{str(a['ease']) + ' → ' + str(b['ease']):40} {dr(a):12} {dr(b):12} {'✓' if r['ok'] else '✗ ' + '; '.join(r['why'])}")
    s = res["summary"]
    out.append(f"move {s['move']} · |zoom| off median {s['zoom_p50']} points · worst-quarter ease off median {s['ease_p50']}"
               f" · out of tolerance: {', '.join(s['out']) or 'none'}")
    return out
