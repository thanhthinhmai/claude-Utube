#!/usr/bin/env python3
"""Run the test suites of what changed against origin/main and record the proof (specs/094).

Counts files that are committed or staged; other edits in the tree are the owner's and are only listed.
.studio/check.json keeps, per suite, the result and the content hash of each file it was run for; the guard hook
asks before `gh pr create` when a committed file has no passing run with the same content."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ENGINES = "ae blender remotion filmcheck ui online"
ALL = "harness base render filmcheck learn ae blender remotion ui online license".split()
MAP = [     # first match wins; a path that matches nothing runs every suite
    (r"(.*/)?CLAUDE\.md$|\.claude/|docs/agent/|tests/changed\.", "harness"),
    (r"specs/|\.specify/|\.vscode/|\.gitignore$|[^/]*\.md$|CREDITS$|LICENSE$|.*/README\.md$", ""),
    (r"bin/|library\.lock$", "base online"),
    (r"tools/filmcheck/", "filmcheck ui online learn ae remotion blender"),
    (r"tools/(studio|runner)/", "ui online remotion"),
    (r"tools/(ae|blender|remotion|fframes)/", ENGINES),
    (r"tools/style-learn/", "learn filmcheck online"),
    (r"tools/render/", "render filmcheck online"),
    (r"tools/license/|deploy/", "license online"),
    (r"desktop/", "ui"),
    (r"my-styles/|people/|channels/|camera-book/|tests/sketchkit/", "render filmcheck"),
    (r"docs/guide/", "online"),
    (r"tests/run\.sh$", "base"),
]


def suites_for(path: str) -> list:
    for rx, names in MAP:
        if re.match(rx, path):
            return names.split()
    m = re.match(r"tests/([^/]+)/", path)
    return [m[1]] if m and m[1] in ALL else list(ALL)


def git(root, *args) -> str:
    return subprocess.run(["git", "-C", str(root), "-c", "core.quotePath=false", *args], capture_output=True, text=True, check=True).stdout


def base(root) -> str:
    for ref in ("origin/main", "main"):
        r = subprocess.run(["git", "-C", str(root), "merge-base", ref, "HEAD"], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip()
    raise SystemExit("✗ no main branch to compare with")


def committed(root) -> dict:
    """{path: content hash in HEAD} of the files this branch changed; a deleted file has hash '-'."""
    return _hashes(git(root, "diff", "--raw", "--no-renames", "--abbrev=40", base(root), "HEAD"))


def staged(root) -> dict:
    return _hashes(git(root, "diff", "--cached", "--raw", "--no-renames", "--abbrev=40", base(root)))


def _hashes(raw: str) -> dict:
    out = {}
    for line in raw.splitlines():
        meta, path = line.split("\t", 1)
        new = meta.split()[3]
        out[path] = "-" if set(new) == {"0"} else new
    return out


def load(root) -> dict:
    try:
        return json.loads((root / ".studio/check.json").read_text())
    except (OSError, ValueError):
        return {}


def unproven(root) -> list:
    """Suites still to pass for the committed files."""
    proof, left = load(root), set()
    for path, h in committed(root).items():
        for s in suites_for(path):
            p = proof.get(s) or {}
            if not p.get("ok") or p["files"].get(path) != h:
                left.add(s)
    return [s for s in ALL if s in left]


def run(root, suite) -> bool:
    script = root / "tests" / ("run.sh" if suite == "base" else f"{suite}/run.sh")
    print(f"\n=== {suite}", flush=True)
    p = subprocess.Popen(["sh", str(script)], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    skipped = []
    for line in p.stdout:
        print(line, end="", flush=True)
        if re.match(r"[!-] .*skipped", line):           # a suite that left out a part did not prove it
            skipped.append(line.strip())
    ok = p.wait() == 0 and not skipped
    for s in skipped:
        print(f"✗ {suite}: incomplete: {s}")
    return ok


def main(argv) -> int:
    root = Path(git(Path(__file__).parent, "rev-parse", "--show-toplevel").strip())
    files = staged(root)
    todo = [s for s in ALL if any(s in suites_for(p) for p in files)]
    loose = [x[3:] for x in git(root, "status", "--porcelain").splitlines() if x[1] != " "]
    mixed = sorted(set(loose) & set(files))
    print(f"{len(files)} changed files · suites: {' '.join(todo) or 'none'}")
    if loose:
        print(f"! {len(loose)} unstaged files do not pick suites (git add yours first): {', '.join(loose[:5])}")
    if "--list" in argv:
        return 0
    if mixed:
        print(f"✗ these files have edits after git add, so the run would not test what is committed: {', '.join(mixed)}")
        return 1
    result = {}
    for s in todo:
        t = time.time()
        ok = run(root, s)
        result[s] = ok
        proof = load(root)
        proof[s] = {"ok": ok, "at": time.strftime("%Y-%m-%d %H:%M"), "seconds": round(time.time() - t),
                    "files": {p: h for p, h in files.items() if s in suites_for(p)}}
        (root / ".studio").mkdir(exist_ok=True)
        (root / ".studio/check.json").write_text(json.dumps(proof, indent=1))
    print("\n" + " · ".join(f"{'✓' if ok else '✗'} {s}" for s, ok in result.items()))
    return 0 if all(result.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
