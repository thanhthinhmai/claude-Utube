#!/usr/bin/env python3
"""PreToolUse guard for chat sessions in this repo (specs/094): deny or ask before the few commands that break a rule
or lose work. It stops slips, it is not a security layer. Any error of its own lets the call through.
Jobs of the app have their own guard (tools/runner/agent.py) and are skipped here."""
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
KEEP = ("films", "my-styles", "channels", "people", "references")          # one folder each = one piece of the owner's work
SOURCES = {"episode", "public", "blender", "ae", "film.json", "narration.json", "voices", "sound", "cast", "kit", "STYLE.md"}
WRAPPERS = {"sudo", "nohup", "time", "env", "command", "setsid", "exec", "then", "do", "else", "!", "{"}
ADD_WHY = ("The owner keeps their own uncommitted edits in the tree: add the exact files you changed "
           "(`git status --short`, then `git add <file> …`).")
LIB_WHY = ("lib/ is the pinned library and is never edited (constitution VI). Put the change outside lib/, "
           "or change library.lock through spec-kit.")


def git(cwd, *args) -> str:
    r = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, timeout=5)
    return r.stdout.strip() if r.returncode == 0 else ""


def roots() -> list:
    """Every working tree of this project; the first one is the main tree."""
    return [Path(x[9:]) for x in git(REPO, "worktree", "list", "--porcelain").splitlines() if x.startswith("worktree ")]


def data_root() -> Path:
    return Path(os.environ.get("STUDIO_DATA") or Path.home() / ".local/share/claude-utube")


def absolute(cwd, p) -> Path:
    return Path(os.path.normpath(os.path.join(str(cwd), os.path.expanduser(p))))


def under(p: Path, base: Path):
    try:
        return p.relative_to(base).parts
    except ValueError:
        return None


def in_lib(cwd, p, trees) -> bool:
    a = absolute(cwd, p)
    for q in (a, Path(os.path.realpath(a))):
        if any(under(q, t / "lib") for t in trees):       # () is the lib folder or link itself
            return True
    return False


def segments(cmd: str) -> list:
    """The simple commands of a shell line, as word lists. Heredoc bodies and comment lines are dropped; quoted text stays
    inside one word, so a commit message never looks like a command."""
    out, end = [], None
    for line in cmd.replace("\\\n", " ").split("\n"):
        if end is not None:
            if line.strip() == end:
                end = None
            continue
        if line.lstrip().startswith("#"):
            continue
        out.append(line)
        m = re.search(r"(?<!<)<<-?\s*(['\"]?)([A-Za-z_]\w*)\1", line)
        if m:
            end = m.group(2)
    lex = shlex.shlex("\n".join(out), posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    segs, cur, var = [], [], {}
    for w in lex:
        if w and set(w) <= set(";&|()\n"):
            segs.append(cur)
            cur = []
            continue
        w = re.sub(r"\$\{?(\w+)\}?", lambda m: var.get(m[1], os.environ.get(m[1], m[0])), w)
        m = re.match(r"(\w+)=(.*)", w, re.S)
        if m and not cur:
            var[m[1]] = m[2]
            continue
        cur.append(w)
    segs.append(cur)
    return [s for s in segs if s]


def strip_wrappers(ws: list) -> list:
    while ws:
        if ws[0] in WRAPPERS or re.match(r"\w+=", ws[0]):
            ws = ws[1:]
        elif ws[0] == "timeout":
            ws = ws[1:]
            while ws and (ws[0].startswith("-") or re.fullmatch(r"[\d.]+[smhd]?", ws[0])):
                ws = ws[1:]
        else:
            break
    return ws


def flag(args, short, *long) -> bool:
    return any(a in long or (re.fullmatch(r"-[A-Za-z]+", a) and short and short in a) for a in args)


def check_git(ws, cwd, trees):
    while len(ws) > 1 and ws[1].startswith("-"):
        if ws[1] == "-C" and len(ws) > 2:
            cwd = absolute(cwd, ws[2])
        ws = [ws[0]] + ws[3 if ws[1] in ("-C", "-c") else 2:]
    top = git(cwd, "rev-parse", "--show-toplevel") if Path(cwd).is_dir() else ""
    if len(ws) < 2 or Path(top or "/") not in trees:
        return None
    sub, args = ws[1], ws[2:]
    paths = [a for a in args if not a.startswith("-")]
    if sub == "add" and not flag(args, "n", "--dry-run"):
        if not paths and (flag(args, "A", "--all") or flag(args, "u", "--update")):
            return "deny", ADD_WHY
        for p in paths:
            rel = under(absolute(cwd, p), Path(top))
            if absolute(cwd, p).is_dir() and not (rel and len(rel) >= 2 and rel[0] == "specs"):
                return "deny", ADD_WHY
    if sub == "commit":
        opts = args[:next((i for i, a in enumerate(args) if a == "--"), len(args))]
        if "--all" in opts or any(re.match(r"-[a-zA-Z]*a", a) and not re.match(r"-[a-zA-Z]*[mFCct].*a", a) for a in opts):
            return "deny", ADD_WHY
    if sub == "push":
        refs = paths[1:]
        to_main = any(r.lstrip("+").split(":")[-1] in ("main", "refs/heads/main") for r in refs)
        if to_main or (git(cwd, "branch", "--show-current") == "main" and not refs and "--tags" not in args):
            return "deny", "main only changes through a pull request the owner agrees to merge: push your branch."
        if flag(args, "f", "--force", "--force-with-lease") or any(r.startswith("+") for r in refs):
            return "ask", "This push rewrites a branch on GitHub."
    lose = "This drops uncommitted work, and the owner keeps their own edits in the tree."
    if sub == "reset" and "--hard" in args and git(cwd, "status", "--porcelain", "-uno"):
        return "ask", lose
    if sub == "clean" and flag(args, "f", "--force") and not flag(args, "n", "--dry-run"):
        return "ask", lose
    if sub in ("checkout", "restore") and any(p in (".", ":/", "*") for p in paths) \
            and not ("--staged" in args and "--worktree" not in args):
        return "ask", lose
    if sub == "stash" and args[:1] in (["drop"], ["clear"]):
        return "ask", "This deletes stashed work."
    if sub == "worktree" and args[:1] == ["remove"]:
        for p in paths[1:]:
            films = absolute(cwd, p) / "films"
            kept = [x.name for x in films.iterdir() if x.is_dir()] if films.is_dir() and not films.is_symlink() else []
            if kept:
                return "ask", f"This working tree still holds films that are not in git: {', '.join(sorted(kept)[:8])}."
    return None


def check_rm(args, cwd, trees):
    if not (flag(args, "r", "--recursive") or flag(args, "R")):
        return None
    data = data_root()
    for a in (x for x in args if not x.startswith("-")):
        p = absolute(cwd, a)
        if not re.search(r"[*?\[{$]", a) and not p.exists():
            continue
        why = "ask", f"This deletes {a}: the owner's work, and films have no copy in git."
        for base in (*trees, data):
            if under(base, p) is not None:                                  # the tree itself or a parent of it
                return why
            rel = under(p, base)
            if rel is None:
                continue
            i = next((n for n, x in enumerate(rel) if x in KEEP), None) if base == data else (0 if rel[0] in KEEP else None)
            if i is not None:
                rest = rel[i + 1:]
                if len(rest) <= 1 or rest[1] == "*" or (rest[1] in SOURCES and (len(rest) == 2 or rest[1] != "public")):
                    return why
            elif rel[0] == "camera-book" or (base == data and len(rel) <= 2 and rel[0] not in ("tmp", "logs", "locks")):
                return why
    return None


def check_pr(cwd, trees):
    top = git(cwd, "rev-parse", "--show-toplevel") if Path(cwd).is_dir() else ""
    if Path(top or "/") not in trees:
        return None
    sys.path.insert(0, str(REPO / "tests"))
    import changed
    left = changed.unproven(Path(top))
    if left:
        return "ask", (f"Not proven by tests for the committed files: {', '.join(left)}. "
                       "Run `sh tests/changed.sh` in that tree first, or agree to open the PR without it.")
    return None


def check_bash(cmd: str, cwd) -> tuple:
    if not re.search(r"\b(git|rm|gh|lib)\b", cmd):
        return None
    trees, asked = roots(), None
    for ws in segments(cmd):
        for i, w in enumerate(ws[:-1]):
            if set(w) == {">"} and in_lib(cwd, ws[i + 1], trees):
                return "deny", LIB_WHY
        ws = strip_wrappers(ws)
        if not ws:
            continue
        name, args = os.path.basename(ws[0]), ws[1:]
        files = [a for a in args if not a.startswith("-")]
        got = None
        if name == "cd" and files:
            cwd = absolute(cwd, files[0])
        elif name == "git":
            got = check_git(ws, cwd, trees)
        elif name == "gh" and files[:2] == ["pr", "create"]:
            got = check_pr(cwd, trees)
        elif (name in ("rm", "tee", "touch", "mv") and any(in_lib(cwd, f, trees) for f in files)) \
                or (name == "sed" and flag(args, "i", "--in-place") and any(in_lib(cwd, f, trees) for f in files)) \
                or (name in ("cp", "rsync", "ln") and files and in_lib(cwd, files[-1], trees)):
            got = "deny", LIB_WHY
        elif name == "rm":
            got = check_rm(args, cwd, trees)
        if got and got[0] == "deny":
            return got
        asked = asked or got
    return asked


def decide(data: dict):
    tool, inp = data.get("tool_name"), data.get("tool_input") or {}
    cwd = data.get("cwd") or os.getcwd()
    if tool == "Bash":
        return check_bash(inp.get("command") or "", cwd)
    p = inp.get("file_path") or inp.get("notebook_path")
    return ("deny", LIB_WHY) if p and in_lib(cwd, p, roots()) else None


def main():
    if os.environ.get("STUDIO_JOB"):
        return
    try:
        got = decide(json.load(sys.stdin))
    except Exception as e:     # noqa: BLE001 - a broken guard must not stop the session
        print(f"guard skipped: {type(e).__name__}: {e}", file=sys.stderr)
        return
    if got:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": got[0],
                                                 "permissionDecisionReason": got[1]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
