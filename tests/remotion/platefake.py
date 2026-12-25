"""Helpers of the plate tests (specs/085): small real pictures, a film whose shots show them, their hrefs for fffake."""
import json
import subprocess
from pathlib import Path

from rmfake import F

import plates

CAM = {"loc": [0.0, -5.0, 1.5], "R": [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]], "F": 300.0}
HEAD = "import React from 'react';\nimport { Plate, at } from '../../engine/plate';\nimport * as P from './plates';\n"


def picture(p: Path, color="teal", size="368x208") -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={color}:s={size}", "-frames:v", "1", str(p)], check=True)
    return p


def view(d: Path, vid: str, n: int = 1, color="teal", first=0, tag="a", ext="jpg") -> dict:
    """A view of n pictures on disk, as remotion plates writes it."""
    slug = json.loads((d / "film.json").read_text())["slug"]
    base = d / "public" / "plates"
    files = [base / f"{vid}-{tag}.{ext}"] if n == 1 else [base / f"{vid}-{tag}" / f"{i:04d}.{ext}" for i in range(n)]
    picture(files[0], color)
    for i, f in enumerate(files[1:], 1):                 # every picture its own bytes, still a valid JPEG
        f.write_bytes(files[0].read_bytes() + bytes([i % 256, i // 256]))
    return {"id": vid, "src": [f"{slug}/{f.relative_to(d / 'public')}" for f in files], "w": 368, "h": 208, "over": 1.15,
            "from": first, "cams": [CAM] * n, "sha": plates.view_sha(files)}


def shots(d: Path, code: dict) -> None:
    """shots.tsx: {shot: (colour of rmfake's renderer, what it draws)}."""
    (d / "episode" / "shots.tsx").write_text(HEAD + "".join(
        f"export const {s}: React.FC<any> = ({{ t }}) => {body}; // {c}\n" for s, (c, body) in code.items()))


def film(d: Path) -> dict:
    """S1 a still, S2 one picture per tick, S3 none. Returns the views."""
    views = {"street_door": view(d, "street/door"), "street_wide": view(d, "street/wide", 30, "navy"),
             "street_high": view(d, "street/high", 1, "olive")}
    plates.write(F.load(d), views)
    shots(d, {"S1": ("red", "<Plate view={P.street_door} t={t} />"), "S2": ("blue", "<Plate view={P.street_wide} t={t} />"),
              "S3": ("green", "<g />")})
    return views


def hrefs(d: Path, views: dict, to: Path, use=(("street_door", 0, 30), ("street_wide", 30, 60))) -> None:
    out = {}
    for n, a, b in use:
        src = views[n]["src"]
        for f in range(a, b):
            out[str(f)] = [plates.href(src[0] if len(src) == 1 else src[f - a])]
    to.write_text(json.dumps(out))
