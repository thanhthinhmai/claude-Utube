#!/usr/bin/env python3
"""SessionStart: a few lines on where the work stands (specs/094), read from git, tasks.md and HANDOFF.md.
Nothing is stored. Skipped in the app's jobs and in `claude -p` runs."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def git(cwd, *args) -> str:
    try:
        return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def state(root: Path) -> str:
    branch = git(root, "branch", "--show-current") or "(detached)"
    dirty = len(git(root, "status", "--porcelain").splitlines())
    out = [f"Nhánh: {branch} · {dirty} tệp chưa commit (có thể là sửa đổi riêng của người dùng)"]
    feature = root / "specs" / branch
    if not feature.is_dir():
        try:
            feature = root / json.loads((root / ".specify/feature.json").read_text())["feature_directory"]
        except (OSError, ValueError, KeyError):
            feature = None
    if feature and feature.is_dir():
        tasks = feature / "tasks.md"
        todo = re.findall(r"^\s*- \[ \] (.+)$", tasks.read_text(), re.M) if tasks.is_file() else []
        out.append(f"Tính năng: {feature.relative_to(root)} · còn {len(todo)} việc" + (f" · kế tiếp: {todo[0][:160]}" if todo else ""))
    for h in (feature and feature / "HANDOFF.md", root / "HANDOFF.md"):
        if h and h.is_file():
            out.append(f"Bàn giao: đọc {h.relative_to(root)} trước khi làm tiếp việc này")
    trees = [x.split()[0] + " " + x.split("[")[-1].rstrip("]") for x in git(root, "worktree", "list").splitlines() if "[" in x and x.split()[0] != str(root)]
    if trees:
        out.append("Cây làm việc khác: " + ", ".join(Path(t.split()[0]).name for t in trees[-6:]))
    return "\n".join(out)


if __name__ == "__main__":
    if not os.environ.get("STUDIO_JOB") and os.environ.get("CLAUDE_CODE_ENTRYPOINT") != "sdk-cli":
        try:
            cwd = json.load(sys.stdin).get("cwd") or os.getcwd()
            print(state(Path(git(cwd, "rev-parse", "--show-toplevel") or cwd)))
        except Exception as e:     # noqa: BLE001
            print(f"session_start skipped: {e}", file=sys.stderr)
