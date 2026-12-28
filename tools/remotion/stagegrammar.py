"""How a film of stage scenes is told, next to the reference it follows (specs/086 FR-007, SC-005): shot sizes, camera
heights, cuts a minute, how often the place changes, how much of the film one place takes. Reads the solved scenes and the
reference's own measures (<reference>/profile/summary.json and craft-labels.json, or my-styles/<style>/measurements/summary.json).
It says where the film is off; it stops nothing: the numbers are a guide, the eye decides."""
import json
import statistics
from pathlib import Path

from filmcheck import blocking as bk

SLACK = 5.0                                                   # percentage points either side of what the reference has
TOP_PLACE = 25.0


def reference(name: str, root: Path) -> dict:
    """The ranges of a reference set or a style: {"size": {name: (lo, hi)} in %, "angle": {…}, "cuts": (lo, hi) | None, "place_s": (lo, hi)}."""
    for p in (root / "references" / name / "profile", root / "my-styles" / name / "measurements"):
        if (p / "summary.json").is_file():
            break
    else:
        raise FileNotFoundError(f"no measures of “{name}” (references/{name}/profile/ or my-styles/{name}/measurements/summary.json)")
    s = json.loads((p / "summary.json").read_text(encoding="utf-8"))
    g = next(iter(s["by_orientation"].values()))["shot_grammar"] if len(s["by_orientation"]) == 1 else s["by_orientation"][s["majority_orientation"]]["shot_grammar"]
    pct = lambda k: (max(0.0, g[k]["min"] * 100 - SLACK), g[k]["max"] * 100 + SLACK)  # noqa: E731
    out = {"size": {k[6:]: pct(k) for k in g if k.startswith("scale_") and k != "scale_change_share"},
           "angle": {k[6:]: pct(k) for k in g if k.startswith("angle_")},
           "place_s": (g["set_change_s_p50"]["min"], g["set_change_s_p50"]["max"]) if "set_change_s_p50" in g else None, "cuts": None}
    lab = p / "craft-labels.json"
    if lab.is_file():                                         # the labelled shots: the automatic cut counter misses cuts of a flat drawing
        v = json.loads(lab.read_text(encoding="utf-8"))["videos"]
        per = [len(x["labels"]) / (s["measured_seconds"] / s["videos_measured"] / 60) for x in v.values()]
        out["cuts"] = (min(per), max(per))
    return out


def look(sc: dict, tick: int, key: str = None) -> dict:
    """What one frame is: {"size", "angle"} by who is biggest in it; no people → huge or insert by nothing said."""
    row = sc["rows"][tick]
    c = row["cam"]
    v = bk.View("cam", c["pos"], c["look"], c["lens"])
    fig = []
    for n, f in row["figs"].items():
        h = v.project(f["world"]["head"])
        if h and -100 < h[0] < 2020 and -200 < h[1] < 1280:
            z = v.depth(f["world"]["head"])
            fig.append((1.7 * f["sc"] * v.f / z / 1080, n, f["view"], abs(h[0] - 960)))
    size = "huge"
    if fig:
        front = [x for x in fig if x[2] != "back"] or fig     # over a shoulder the one spoken to counts, not the back before us
        size = bk.size_of_ratio(max(front)[0])
    ots = any(x[2] == "back" and any(x[0] > 1.25 * y[0] for y in fig if y[2] != "back") for x in fig)
    return {"size": size, "angle": "ots" if ots else v.height}


def measure(doc: dict, got: dict) -> dict:
    """got: {shot: scene.json}. Every segment of the film counts once."""
    fps, rows, prev, runs = doc["fps"], [], None, []
    for s in doc["timeline"]["segments"]:
        sc = got.get(s["shot"])
        n = s["b"] - s["a"]
        x = {"shot": s["shot"], "s": n / fps}
        if sc:
            x.update(look(sc, min(len(sc["rows"]) - 1, round((s["t0"] + s["t1"]) / 2))), place=sc["place"])
        rows.append(x)
        p = x.get("place")
        if p and p == prev:
            runs[-1] += n / fps
        elif p:
            runs.append(n / fps)
        prev = p
    m, total = [r for r in rows if "size" in r], sum(r["s"] for r in rows)
    share = lambda k: {v: round(100 * sum(1 for r in m if r[k] == v) / len(m), 1) for v in sorted({r[k] for r in m})}  # noqa: E731
    places = {}
    for r in m:
        places[r["place"]] = places.get(r["place"], 0) + 1
    return {"shots": len(rows), "seconds": round(total, 1), "cuts": round((len(rows) - 1) / total * 60, 1), "size": share("size"), "angle": share("angle"),
            "place_s": round(statistics.median(runs), 2) if runs else None, "places": len(places), "top": round(100 * max(places.values()) / len(m), 1) if m else 0}


def compare(m: dict, ref: dict) -> list:
    """[what is off]. With few shots one shot is many percent: nothing is said that one shot could mend."""
    out, one = [], 100 / max(1, m["shots"])
    for k, name in (("size", "size"), ("angle", "camera")):
        for v, (lo, hi) in ref[k].items():
            x = m[k].get(v, 0)
            if x < lo - one / 2 or x > hi + one / 2:
                out.append(f"{name} {v}: {x:.0f} % of the shots, the reference {lo:.0f}–{hi:.0f} %")
    if ref["cuts"] and not ref["cuts"][0] - .5 <= m["cuts"] <= ref["cuts"][1] + .5:
        out.append(f"{m['cuts']:.0f} cuts a minute, the reference {ref['cuts'][0]:.0f}–{ref['cuts'][1]:.0f}")
    if ref["place_s"] and m["place_s"] and not ref["place_s"][0] - .05 <= m["place_s"] <= ref["place_s"][1] + .05:
        out.append(f"the place changes every {m['place_s']:.1f} s (median), the reference {ref['place_s'][0]:.1f}–{ref['place_s'][1]:.1f} s")
    if m["top"] > TOP_PLACE:
        out.append(f"one place takes {m['top']:.0f} % of the shots, at most {TOP_PLACE:.0f} %")
    return out


def report(doc: dict, got: dict, root: Path, say) -> dict:
    m = measure(doc, got)
    pct = lambda d: " ".join(f"{k} {v:.0f}%" for k, v in d.items())  # noqa: E731
    say(f"  {m['shots']} shots in {m['seconds']:.0f} s · {m['cuts']:.0f} cuts/min · {m['places']} places, a new one every {m['place_s'] or 0:.1f} s · size {pct(m['size'])} · camera {pct(m['angle'])}")
    film = json.loads((doc["dir"] / "film.json").read_text(encoding="utf-8"))
    name = film.get("reference") or film.get("style")
    if not name:
        return m
    try:
        off = compare(m, reference(name, root))
    except (FileNotFoundError, KeyError) as e:
        say(f"  ! {e}")
        return m
    for x in off:
        say(f"  ! {x}")
    m["off"] = off
    return m
