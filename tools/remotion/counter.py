"""Monthly count of Remotion renders (specs/044 FR-024, SC-009, research R10). It only counts; it never blocks a job.
$STUDIO_DATA/remotion/renders-YYYY-MM.json = {"month": "2026-12", "rows": [{at, job, film, kind, frames, where}]}"""
import json
import os
import time
from pathlib import Path

from stage import data_dir


def path(month: str = None) -> Path:
    return data_dir() / "remotion" / f"renders-{month or time.strftime('%Y-%m')}.json"


def add(film: str, kind: str, frames: int) -> dict:
    p = path()
    p.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        doc = {"month": time.strftime("%Y-%m"), "rows": []}
    online = os.environ.get("STUDIO_ONLINE") == "1" or (os.environ.get("STUDIO_MODE") == "online" and os.environ.get("RUNNER") != "local")
    row = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "job": os.environ.get("STUDIO_JOB", ""), "film": film, "kind": kind,
           "frames": int(frames), "where": "online" if online else "local"}
    doc["rows"].append(row)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    tmp.replace(p)
    return row


def summary(month: str = None) -> dict:
    try:
        rows = json.loads(path(month).read_text(encoding="utf-8"))["rows"]
    except (OSError, ValueError, KeyError):
        rows = []
    return {"renders": len(rows), "online": sum(r["where"] == "online" for r in rows),
            "frames": sum(r["frames"] for r in rows)}
