"""specs/067 US2 (T013): a film's camera from the reference shots it follows (research R4).

episode.json → follow: {"set": "ifnation-reborn",
                        "shots": {"S1": {"ref": "v01:S028"}, …},
                        "override": {"S13": {"px": -1177.3, "py": -82.4, "why": "tracker locked on the fish"}}}
Each followed shot gets the measured move of its reference shot (learn camera, references/<set>/profile/<v>/camera.json):
  push  z = [1, 1 + |zoom|]          pull  z = [1 / (1 − |zoom|), 1]   (a pull starts zoomed in, so the ratio is reached)
  drift px, py = − measured drift_px (the measure is the camera window; the film moves the world)
  ease e = the measured quarters (kit easeRef; smoothstep when unreliable)
An override (keys move, zoom_pct, ease, px, py) replaces the measure and must carry a non-empty "why" (FR-008). A
measurement marked unreliable is refused unless overridden. A shot without an entry is an own shot (still camera).
`write` produces episode/follow.tsx: FOLLOW (Record<shot, Mv>) and followShot(id, draw)."""
import json
from pathlib import Path

import refdata

OVERRIDE_KEYS = ("move", "zoom_pct", "ease", "px", "py")


class FollowError(Exception):
    def __init__(self, message: str, exit: int = 2):
        super().__init__(message)
        self.message, self.exit = message, exit


def episode(d: Path) -> dict:
    try:
        return json.loads((Path(d) / "episode" / "episode.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise FollowError(f"episode/episode.json cannot be read: {e}") from None


def block(d: Path) -> dict:
    fol = episode(d).get("follow")
    if not isinstance(fol, dict) or not fol.get("set") or not isinstance(fol.get("shots"), dict):
        raise FollowError("episode.json has no follow block: add \"follow\": {\"set\": …, \"shots\": {\"S1\": {\"ref\": "
                          "\"v01:S028\"}}} (specs/067 data-model)")
    return fol


def timeline_ids(d: Path) -> list:
    try:
        tl = json.loads((Path(d) / "episode" / "timeline.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise FollowError(f"episode/timeline.json cannot be read: {e}") from None
    return [s["shot"] for s in tl.get("segments") or []]


def camera_of(meas: dict, ov: dict = None) -> dict:
    """The Mv numbers of one shot from a measurement (and an override). Pure; raises ValueError on a bad override."""
    ov = dict(ov or {})
    move = ov.get("move") or meas.get("move") or "static"
    zp = ov["zoom_pct"] if "zoom_pct" in ov else (meas.get("zoom_pct") or 0.0)
    z = abs(float(zp)) / 100
    if move == "push":
        zz = [1.0, round(1 + z, 4)]
    elif move == "pull":
        if z >= 0.95:
            raise ValueError(f"pull of {zp} % cannot start zoomed in")
        zz = [round(1 / (1 - z), 4), 1.0]
    else:
        zz = [1.0, 1.0]
    dr = meas.get("drift_px") or [0.0, 0.0]
    px = float(ov["px"]) if "px" in ov else -float(dr[0])
    py = float(ov["py"]) if "py" in ov else -float(dr[1])
    e = ov["ease"] if "ease" in ov else meas.get("ease")
    out = {"move": move, "z": zz, "px": round(px + 0.0, 1), "py": round(py + 0.0, 1)}
    if e:
        out["e"] = [float(x) for x in e][:3]
    return out


def plan(d: Path) -> dict:
    """{shots: {S1: {ref, cam, why?}}, own: [..], refused: {S7: reason}, set}. Reads the reference, writes nothing."""
    fol = block(d)
    name = fol["set"]
    ovs = fol.get("override") or {}
    ids = timeline_ids(d)
    cams, out, own, refused = {}, {}, [], {}
    for sid in ids:
        ent = fol["shots"].get(sid)
        if not ent or not ent.get("ref"):
            own.append(sid)
            continue
        v, rs = refdata.parse_ref(ent["ref"])
        if not v:
            refused[sid] = f"ref {ent['ref']!r} needs the video: <video>:<shot> (v01:S028)"
            continue
        if v not in cams:
            try:
                cams[v] = refdata.camera(name, v)
            except refdata.RefError as e:
                raise FollowError(f"{e.message}; make it with: {e.command}") from None
        meas = cams[v].get(rs)
        ov = ovs.get(sid) or ent.get("override")
        if ov is not None:
            bad = [k for k in ov if k not in OVERRIDE_KEYS + ("why",)]
            if bad:
                refused[sid] = f"override keys {', '.join(bad)} unknown (allowed: {', '.join(OVERRIDE_KEYS)}, why)"
                continue
            if not str(ov.get("why") or "").strip():
                refused[sid] = "override without a reason: add \"why\" (what the picture shows)"
                continue
        if meas is None:
            if not ov or not {"move", "zoom_pct"} <= set(ov):
                refused[sid] = f"{ent['ref']} has no camera measurement (too short or a fade?)"
                continue
            meas = {}
        if meas and meas.get("reliable") is False and not ov:
            refused[sid] = (f"{ent['ref']} measurement unreliable ({meas.get('why_unreliable') or 'no reason'}): "
                            "look at the picture and add an override with why")
            continue
        try:
            cam = camera_of(meas, ov)
        except (ValueError, TypeError) as e:
            refused[sid] = str(e)
            continue
        row = {"ref": ent["ref"], "cam": cam, "meas": {k: meas.get(k) for k in ("move", "zoom_pct", "ease", "drift_px", "reliable")}}
        if ov:
            row["why"] = str(ov["why"]).strip()
            row["override"] = {k: ov[k] for k in ov if k != "why"}
        out[sid] = row
    return {"set": name, "shots": out, "own": own, "refused": refused}


def _num(x) -> str:
    return repr(round(float(x), 4))


def tsx(p: dict) -> str:
    rows = []
    for sid, r in p["shots"].items():
        c = r["cam"]
        e = f", e: [{', '.join(_num(x) for x in c['e'])}]" if c.get("e") else ""
        note = f"{r['ref']} {c['move']} {r['meas'].get('zoom_pct')} %"
        if r.get("why"):
            note += f" · override ({', '.join(r['override'])}): {r['why']}"
        rows.append(f"  {sid}: {{ z: [{_num(c['z'][0])}, {_num(c['z'][1])}], px: {_num(c['px'])}, py: {_num(c['py'])}, "
                    f"fl: 0, seed: 1, ref: true{e} }},  // {note.replace(chr(10), ' ')}")
    own = f"\n// own shots (still camera): {', '.join(p['own'])}" if p["own"] else ""
    ref = f"\n// refused (still camera until fixed): {', '.join(f'{k} {v}' for k, v in p['refused'].items())}" if p["refused"] else ""
    return f"""import React from 'react';
import {{ ShotProps }} from '../../engine';
import {{ FollowMove, Mv, FOLLOW_STILL }} from '../../engine/follow';

// The camera of each shot from the reference shot it follows (references/{p['set']}, learn camera): the push or pull
// exactly z0 -> z1 on the measured ease, the drift in px at 1080p. Generated by sh bin/studio remotion follow --write
// from episode.json → follow; do not edit by hand (change the follow block or its override, with why).{own}{ref}
export const FOLLOW: Record<string, Mv> = {{
{chr(10).join(rows)}
}};

/** A shot filmed by its reference's camera: draw(t, len) is the whole frame. */
export const followShot = (id: string, draw: (t: number, len: number) => React.ReactNode): React.FC<ShotProps> => ({{ t, len, f }}) => (
  <FollowMove t={{t}} len={{len}} f={{f}} m={{FOLLOW[id] ?? FOLLOW_STILL}}>{{draw(t, len)}}</FollowMove>
);
"""


def write(d: Path, p: dict, out: Path = None) -> Path:
    out = Path(out) if out else Path(d) / "episode" / "follow.tsx"
    out.write_text(tsx(p), encoding="utf-8")
    return out


def table(p: dict) -> list:
    lines = [f"{'shot':5} {'ref':10} {'move':5} {'z0':>7} {'z1':>7} {'px':>8} {'py':>8}  ease"]
    for sid, r in p["shots"].items():
        c = r["cam"]
        lines.append(f"{sid:5} {r['ref']:10} {c['move']:5} {c['z'][0]:7.4f} {c['z'][1]:7.4f} {c['px']:8.1f} {c['py']:8.1f}  "
                     f"{c.get('e') or 'smoothstep'}" + (f"  override: {r['why']}" if r.get("why") else ""))
    for sid in p["own"]:
        lines.append(f"{sid:5} own shot (follows no reference shot)")
    for sid, why in p["refused"].items():
        lines.append(f"{sid:5} ✗ refused: {why}")
    return lines
