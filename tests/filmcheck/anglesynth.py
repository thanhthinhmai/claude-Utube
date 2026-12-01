"""Synthetic AE films for specs/043 (blocking.json + film.json + timing.json), no AE or Blender needed.

Kitchen-like set, mom at (-0.8, 2.6) facing +x, kid at (0.9, 2.6) facing −x: the line of action is y = 2.6, side A is
y > 2.6 (left of mom→kid), side B is y < 2.6 (where the plates look from)."""
import json
from pathlib import Path

VIEWS = {
    "wide":      {"frm": [0.0, -1.2, 1.5], "look": [0.0, 4.4, 1.1], "lens": 24, "plate": "ae/data/plates/wide.png"},
    "two":       {"frm": [0.05, 0.2, 1.2], "look": [0.05, 2.6, 0.9], "lens": 30, "plate": "ae/data/plates/two.png"},
    "two_near":  {"frm": [0.35, 0.3, 1.2], "look": [0.05, 2.6, 0.9], "lens": 30, "plate": "ae/data/plates/two_near.png"},
    "ots_kid":   {"frm": [1.8, 2.2, 1.15], "look": [-0.8, 2.6, 1.0], "lens": 45},
    "ots_mom":   {"frm": [-1.7, 2.2, 1.2], "look": [0.9, 2.6, 0.9], "lens": 45},
    "single_mom": {"frm": [0.5, 1.1, 1.1], "look": [-0.8, 2.6, 1.05], "lens": 50},
    "reverse":   {"frm": [0.0, 5.2, 1.3], "look": [0.0, 2.6, 0.9], "lens": 30},
    "dad_view":  {"frm": [-0.6, 5.0, 1.25], "look": [0.9, 3.3, 0.9], "lens": 35},
}
CAST = {"mom": {"at": [-0.8, 2.6], "face": [1, 0], "h": 1.6}, "kid": {"at": [0.9, 2.6], "face": [-1, 0], "h": 1.3}}


def make(root: Path, name: str, rows: list, *, sizes=None, extra_scenes=None, cast=None, frames=90, style=None,
         last_frames=None, plan_extra=None) -> Path:
    """rows: [(shot, view, frame list, extra dict)], all in scene A unless extra_scenes holds other scenes."""
    d = Path(root) / "films" / name
    (d / "ae").mkdir(parents=True, exist_ok=True)
    (d / "ae" / "shots.jsx").write_text("// test\n")
    shots = [r[0] for r in rows]
    plan = {}
    for i, r in enumerate(rows):
        if sizes and sizes[i]:
            plan[r[0]] = {"size": sizes[i]}
    for k, v in (plan_extra or {}).items():
        plan.setdefault(k, {}).update(v)
    film = {"engine": "ae", "fps": 30, "size": [1920, 1080], "shots": shots, "ae_files": ["shots.jsx"], "shot_plan": plan}
    if style:
        film["style"] = style
    (d / "film.json").write_text(json.dumps(film))
    fr = {s: frames for s in shots}
    if last_frames:
        fr[shots[-1]] = last_frames
    (d / "timing.json").write_text(json.dumps({"version": 1, "fps": 30, "frames": fr}))
    scenes = extra_scenes or [{"id": "A", "set": "kitchen", "shots": shots, "cast": cast or CAST, "pair": ["mom", "kid"]}]
    blk = {"version": 1,
           "sets": {"kitchen": {"floor": [[-4, -2], [4, 6]], "can_render": True, "views": VIEWS}},
           "scenes": scenes,
           "shots": {r[0]: {"view": r[1], "frame": r[2], **(r[3] if len(r) > 3 else {})} for r in rows if r[1]}}
    (d / "blocking.json").write_text(json.dumps(blk))
    return d


def style(root: Path, slug: str = "sty", grammar=None) -> Path:
    s = Path(root) / "my-styles" / slug
    s.mkdir(parents=True, exist_ok=True)
    (s / "style.json").write_text(json.dumps({"slug": slug}))
    g = grammar or {"version": 1, "step_share": {"0": 0.36, "1": 0.45, "2": 0.15, "3+": 0.04},
                    "direction_share": {"tighter": 0.33, "looser": 0.31, "same": 0.36}, "run_p95": 3, "run_max": 10,
                    "angle_share": {"eye": 0.91, "ots": 0.04, "high": 0.03, "top": 0.01, "low": 0.01},
                    "high_by_size": {"huge": 0.22, "wide": 0.02},
                    "framing_share": {"single": 0.3, "two": 0.26, "group": 0.19, "crowd": 0.16, "none": 0.09},
                    "pairs": {}, "end": {"dur_over_median": 1.9, "pull_share": 0.42}}
    (s / "grammar.json").write_text(json.dumps(g))
    return s
