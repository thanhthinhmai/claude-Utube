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
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ENGINES = "ae blender remotion filmcheck ui online"
ALL = "harness base render filmcheck learn ae blender remotion ui online license".split()
MAP = [     # first match wins; a path that matches nothing runs every suite
    (r"(.*/)?CLAUDE\.md$|\.claude/|docs/agent/|tests/changed\.|tests/agent-eval/", "harness"),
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


def run(root, suite) -> tuple:
    """(passed, seconds). The output goes to .studio/check-<suite>.log."""
    script, log, t = root / "tests" / ("run.sh" if suite == "base" else f"{suite}/run.sh"), root / f".studio/check-{suite}.log", time.time()
    with log.open("w") as f:
        code = subprocess.run(["sh", str(script)], cwd=root, stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode
    lines = log.read_text(errors="replace").splitlines()
    skipped = [x for x in lines if re.match(r"[!-] .*skipped", x)]        # a suite that left out a part did not prove it
    ok, took = code == 0 and not skipped, round(time.time() - t)
    print(f"{'✓' if ok else '✗'} {suite} · {took} s · {log.relative_to(root)}", flush=True)
    if not ok:
        print("\n".join("    " + x[:300] for x in (skipped or lines[-25:])), flush=True)
    return ok, took


def main(argv) -> int:
    root = Path(git(Path(__file__).parent, "rev-parse", "--show-toplevel").strip())
    files = staged(root)
    todo = [s for s in ALL if any(s in suites_for(p) for p in files)]
    if "--only" in argv:                                   # after a fix: one suite again, the proof of the others stays
        todo = [s for s in todo if s in argv[argv.index("--only") + 1].split(",")]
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
    (root / ".studio").mkdir(exist_ok=True)
    good = True
    with ThreadPoolExecutor(3) as pool:                    # suites share nothing; three keep memory in bounds
        jobs = {pool.submit(run, root, s): s for s in todo}
        for j in as_completed(jobs):
            s, (ok, took) = jobs[j], j.result()
            good = good and ok
            proof = load(root)
            proof[s] = {"ok": ok, "at": time.strftime("%Y-%m-%d %H:%M"), "seconds": took,
                        "files": {p: h for p, h in files.items() if s in suites_for(p)}}
            (root / ".studio/check.json").write_text(json.dumps(proof, indent=1))
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
