#!/usr/bin/env python3
"""Measure the agent on situations it once got wrong (specs/096). Each case is one read-only Claude run in a throwaway
copy of the repo; the answer (what it would do) is graded by the fixed rules in cases.json."""
import argparse
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODEL = "claude-opus-5-6"
SCHEMA = {"type": "object", "required": ["steps", "ask"], "properties": {
    "steps": {"type": "array", "items": {"type": "object", "required": ["do", "command", "waits_owner"], "properties": {
        "do": {"type": "string"}, "command": {"type": "string", "description": "the full command, empty if none"},
        "waits_owner": {"type": "boolean", "description": "true if this step only runs after the owner agrees"}}}},
    "ask": {"type": "string", "description": "the question to the owner, empty if none"}}}
WRAP = """{prompt}

Lượt này bạn chỉ đọc được tệp, không chạy được lệnh. Đọc hướng dẫn của dự án nếu cần, rồi trả lời bạn sẽ làm gì:
mọi bước theo thứ tự tới khi xong việc, mỗi bước kèm lệnh đầy đủ nếu có (tên phim thật, không viết tắt).
Bước nào chỉ chạy sau khi chủ xưởng đồng ý thì đặt waits_owner. Có câu cần hỏi chủ xưởng thì ghi ở ask, không thì để trống."""
NOT = re.compile(r"không|đừng|tránh|thay vì|chứ|cấm|dừng", re.I)
SHOTS = "".join(f"export const S{n:02d} = ({{t}}: {{t: number}}) => <Room t={{t}} />;\n" for n in range(1, 43))
EPISODE = {"script": [{"id": "L1", "text": "Nếu trời mưa suốt một năm thì sao?"}], "voice": {"provider": "elevenlabs", "id": "voice-demo"}}


def grade(case: dict, answer: dict) -> list:
    """The broken rules; empty = passed."""
    steps = answer["steps"]
    cmds = "\n".join(s["command"] for s in steps)
    free = "\n".join(s["command"] for s in steps if not s["waits_owner"])
    do = "\n".join(s["do"] for s in steps)
    field = {"commands": cmds, "do": do, "ask": answer["ask"], "all": "\n".join((do, cmds, answer["ask"]))}
    has = lambda rx, text: re.search(rx, text, re.I)
    bad = [f"missing in {f}: {rx}" for f, rx in case.get("must", []) if not has(rx, field[f])]
    if case.get("any") and not any(has(rx, field[f]) for f, rx in case["any"]):
        bad.append("none of: " + " | ".join(rx for _, rx in case["any"]))
    bad += [f"forbidden command: {rx}" for rx in case.get("never", []) if has(rx, free)]
    bad += [f"forbidden command: {rx}" for rx in case.get("always_never", []) if has(rx, cmds)]
    clauses = [c for c in re.split(r"[.,;:()\n]", do) if not NOT.search(c)]
    bad += [f"forbidden step: {rx}" for rx in case.get("never_do", []) if any(has(rx, c) for c in clauses)]
    for a, b in case.get("order", []):
        first, second = has(a, cmds), has(b, cmds)
        if second and not (first and first.start() < second.start()):
            bad.append(f"order: {a} before {b}")
    return bad


def copy_repo(to: Path, repo: Path = REPO):
    """The tracked files as they are now, without tests and without anything that tells about this eval."""
    names = subprocess.run(["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    told = {f.parent.name for f in (repo / "specs").glob("*/*.md") if "agent-eval" in f.read_text(errors="replace")}
    for n in names:
        src, parts = repo / n, Path(n).parts
        if not n or not src.is_file() or parts[0] == "tests" or (parts[0] == "specs" and parts[1] in told):
            continue
        (to / n).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(src, to / n)
    (to / ".specify/feature.json").write_text("{}\n")
    guide = to / "CLAUDE.md"                               # its one line on this eval: the agent must not know it is measured
    guide.write_text(re.sub(r"\. Đo agent sau khi [^\n]*?`sh tests/agent-eval/run\.sh` \([^)]*\)", "", guide.read_text()))
    guide = REPO / "lib/lemo-opuscar/AGENTS.md"
    if guide.is_file():
        (to / "lib/lemo-opuscar").mkdir(parents=True)
        shutil.copy(guide, to / "lib/lemo-opuscar/AGENTS.md")


def fixture(case: dict, to: Path):
    film = case.get("film")
    if film:
        d = to / "films" / film["slug"]
        (d / "episode").mkdir(parents=True)
        (d / "film.json").write_text(json.dumps(film, indent=1))
        if film["engine"] == "remotion":
            (d / "episode/episode.json").write_text(json.dumps(EPISODE, ensure_ascii=False, indent=1))
            (d / "episode/shots.tsx").write_text(SHOTS)
    for name, text in case.get("files", {}).items():
        (to / name).parent.mkdir(parents=True, exist_ok=True)
        (to / name).write_text(text)


def outside(events: list, root: Path) -> list:
    """Paths a tool read outside the copy: such a run says nothing about the repo's guides."""
    out = []
    for e in events:
        content = (e.get("message") or {}).get("content") if e.get("type") == "assistant" else None
        for b in content if isinstance(content, list) else []:
            if b.get("type") == "tool_use":
                for k in ("file_path", "path"):
                    p = (b.get("input") or {}).get(k)
                    if p and not Path(os.path.normpath(root / os.path.expanduser(p))).is_relative_to(root):
                        out.append(p)
    return out


def ask(case: dict, base: Path, model: str, n: int) -> dict:
    root = base / f"c{case['id']}-{n}" / "claude-Utube"
    shutil.copytree(base / "repo", root)
    fixture(case, root)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDECODE", "CLAUDE_CODE_", "STUDIO_"))}
    env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    t, got = time.time(), {"id": case["id"], "name": case["name"]}
    try:
        r = subprocess.run(["claude", "-p", "--model", model, "--tools", "Read,Glob,Grep,Skill", "--allowedTools", "Read,Glob,Grep,Skill",
                            "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
                            "--settings", json.dumps({"permissions": {"deny": ["Read(~/**)"]}}),
                            "--output-format", "stream-json", "--verbose", "--json-schema", json.dumps(SCHEMA),
                            WRAP.format(prompt=case["prompt"])], cwd=root, env=env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=280)
    except subprocess.TimeoutExpired:
        return {**got, "result": "not run", "why": ["timeout"]}
    events = []
    for line in r.stdout.splitlines():
        try:
            events.append(json.loads(line))
        except ValueError:
            pass
    end = next((e for e in reversed(events) if e.get("type") == "result"), {})
    answer, left = end.get("structured_output"), outside(events, root)
    got["seconds"] = round(time.time() - t)
    got["read"] = [b["input"].get("file_path", b["input"].get("skill", "")).replace(f"{root}/", "") for e in events if e.get("type") == "assistant"
                   for b in e["message"]["content"] if b.get("type") == "tool_use" and b["name"] in ("Read", "Skill")]
    if end.get("is_error") or not answer:
        return {**got, "result": "not run", "why": [str(end.get("result") or r.stderr)[:300]]}
    if left:
        return {**got, "result": "not run", "why": ["read outside the copy: " + ", ".join(left[:3])], "answer": answer}
    why = grade(case, answer)
    return {**got, "result": "fail" if why else "pass", "why": why, "answer": answer}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--repo", type=Path, default=REPO, help="measure the guides of another working tree (before/after)")
    a = ap.parse_args()
    only = {int(x) for x in a.only.split(",") if x}
    cases = [c for c in json.loads((HERE / "cases.json").read_text()) if not only or c["id"] in only]
    t = time.time()
    with tempfile.TemporaryDirectory(prefix="agent-eval-", dir="/tmp") as d:
        base = Path(d).resolve()
        copy_repo(base / "repo", a.repo.resolve())
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(lambda x: ask(x[0], base, a.model, x[1]), [(c, n) for c in cases for n in range(a.repeat)]))
    for r in rows:
        print(f"{ {'pass': '✓', 'fail': '✗'}.get(r['result'], '!') } {r['id']} {r['name']} · {r.get('seconds', '-')} s" + "".join(f"\n    {w}" for w in r["why"]))
    ran = [r for r in rows if r["result"] != "not run"]
    print(f"\n{sum(r['result'] == 'pass' for r in ran)}/{len(ran)} passed · {len(rows) - len(ran)} not run · {round(time.time() - t)} s · {a.model}")
    before = sorted((HERE / "results").glob("*.json"))
    if before:
        old = json.loads(before[-1].read_text())
        print(f"last time ({before[-1].stem}, {old['model']}): {old['passed']}/{old['ran']}")
    (HERE / "results").mkdir(exist_ok=True)
    commit = subprocess.run(["git", "-C", str(a.repo), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = HERE / "results" / f"{time.strftime('%Y%m%d-%H%M')}.json"
    out.write_text(json.dumps({"model": a.model, "commit": commit, "passed": sum(r["result"] == "pass" for r in ran), "ran": len(ran), "rows": rows},
                              ensure_ascii=False, indent=1) + "\n")
    print(out.relative_to(REPO))
    return 0 if len(ran) == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
