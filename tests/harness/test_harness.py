"""The agent's working frame (specs/094): root CLAUDE.md, hooks, suite picking. Works on a throwaway copy of a project."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests"))
import changed     # noqa: E402

ENV = {k: v for k, v in os.environ.items() if k not in ("STUDIO_JOB", "CLAUDE_CODE_ENTRYPOINT") and not k.startswith("GIT_")}


class Docs(unittest.TestCase):
    def test_root_is_short_and_links_work(self):
        text = (REPO / "CLAUDE.md").read_text()
        self.assertLessEqual(len(text.encode()), 8000, "move detail to docs/agent/")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            if "://" not in link:
                self.assertTrue((REPO / link).exists(), link)
        for p in (REPO / "docs/agent").glob("*.md"):
            self.assertIn(f"docs/agent/{p.name}", text)

    def test_hooks_are_wired(self):
        hooks = json.loads((REPO / ".claude/settings.json").read_text())["hooks"]
        for name in re.findall(r"hooks/(\w+\.py)", json.dumps(hooks)):
            self.assertTrue((REPO / ".claude/hooks" / name).is_file(), name)


class FilmSkill(unittest.TestCase):
    """specs/095: the film skill is an index plus one file per kind of film."""
    D = REPO / ".claude/skills/film-make"

    def test_short_and_every_part_is_listed(self):
        text = (self.D / "SKILL.md").read_text()
        self.assertLessEqual(len(text.encode()), 32000, "move detail to the file of that kind of film")
        linked = set(re.findall(r"\]\(([\w-]+\.md)\)", text))
        self.assertEqual(linked, {p.name for p in self.D.glob("*.md")} - {"SKILL.md"})

    def test_the_apps_prompts_name_files_that_hold_the_section(self):
        agent = (REPO / "tools/runner/agent.py").read_text()
        for name in re.findall(r"skills/film-make/([\w-]+\.md)", agent):
            self.assertTrue((self.D / name).is_file(), name)
        self.assertIn("## Quy trình đầy đủ trên app", (self.D / "app-workflow.md").read_text())
        self.assertIn("## Người phẳng trong bối cảnh 3D", (self.D / "stage.md").read_text())
        self.assertIn("## Phim Remotion", (self.D / "remotion.md").read_text())


class Mapping(unittest.TestCase):
    def test_every_tool_folder_and_suite_is_mapped(self):
        for d in (REPO / "tools").iterdir():
            if d.is_dir() and d.name not in (".venv", "__pycache__"):
                self.assertTrue(any(re.match(rx, f"tools/{d.name}/x.py") for rx, _ in changed.MAP), d.name)
        for s in changed.ALL:
            self.assertTrue((REPO / "tests" / ("run.sh" if s == "base" else f"{s}/run.sh")).is_file(), s)

    def test_paths(self):
        self.assertEqual(changed.suites_for("something/new.py"), changed.ALL)
        self.assertEqual(changed.suites_for("tools/requirements-ui.txt"), changed.ALL)
        self.assertEqual(changed.suites_for("specs/001/spec.md"), [])
        self.assertEqual(changed.suites_for("tests/ae/test_x.py"), ["ae"])
        self.assertEqual(changed.suites_for("tools/remotion/CLAUDE.md"), ["harness"])


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp)
        self.p, self.w, self.data = self.tmp / "main", self.tmp / "side", self.tmp / "data"
        for f in (".claude/hooks/guard.py", ".claude/hooks/session_start.py", "tests/changed.py"):
            (self.p / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / f, self.p / f)
        (self.p / ".gitignore").write_text("lib/\nlib\nfilms/\n.studio/\n__pycache__/\n")
        (self.p / "tools").mkdir()
        (self.p / "specs").mkdir()
        (self.p / "tools/a.py").write_text("1\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-qm", "one")
        self.git("worktree", "add", "-q", "-b", "094-x", str(self.w))
        (self.p / "lib/lemo").mkdir(parents=True)
        (self.w / "lib").symlink_to(self.p / "lib")
        (self.w / "films/cat/out").mkdir(parents=True)
        (self.w / "specs/094-x").mkdir(parents=True)
        (self.w / "specs/094-x/tasks.md").write_text("- [x] T001 a\n- [ ] T002 next thing\n")

    def git(self, *a, at=None):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=at or self.p, check=True,
                              capture_output=True, text=True, env=ENV).stdout

    def hook(self, tool, inp, cwd=None, **env):
        r = subprocess.run([sys.executable, str(self.p / ".claude/hooks/guard.py")], text=True, capture_output=True,
                           input=json.dumps({"tool_name": tool, "tool_input": inp, "cwd": str(cwd or self.p)}),
                           env={**ENV, "STUDIO_DATA": str(self.data), **env})
        self.assertEqual((r.returncode, r.stderr), (0, ""), inp)
        return json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout else None

    def table(self, want, cmds):
        for c in cmds:
            with self.subTest(c):
                self.assertEqual(self.hook("Bash", {"command": c}), want)

    def test_denied(self):
        w = self.w
        self.table("deny", [
            "git add -A", "git add .", "git add --all", "git add -u", "git add tools", "git add specs", f"cd {w} && git add tools/",
            f"git -C {w} add .", "git commit -am x", "git commit -a -m x", "git commit --all -m x", "true; git add -A",
            f"W={w}; cd $W\ngit add -A", "git push origin main", "git push", "git push origin HEAD:main", "git push -u origin main",
            "echo x > lib/lemo/a", "sed -i s/a/b/ lib/lemo/a", f"cp a {w}/lib/lemo/a", f"cd {w} && rm lib/lemo/a",
            "cat > lib/lemo/a <<'E'\nhello\nE"])
        for f in (self.p / "lib/lemo/a.js", w / "lib/lemo/a.js"):
            self.assertEqual(self.hook("Write", {"file_path": str(f)}), "deny")

    def test_asked(self):
        (self.p / "tools/a.py").write_text("2\n")
        for d in ("films/cat/episode", "my-styles/x", "camera-book"):
            (self.p / d).mkdir(parents=True)
        for d in ("jobs/j-1", "accounts/a/films/cat"):
            (self.data / d).mkdir(parents=True)
        self.table("ask", [
            "git reset --hard", "git clean -fd", "git checkout -- .", "git restore .", "git stash drop",
            f"cd {self.w} && git push --force-with-lease", f"git worktree remove --force {self.w}",
            f"rm -rf {self.w}/films/cat", "rm -rf films", "rm -rf films/*", "rm -r films/cat/episode", "rm -rf my-styles/x",
            "rm -rf camera-book", f"rm -rf {self.w}", f"rm -rf {self.data}/jobs/j-1", f"rm -rf {self.data}/accounts/a/films/cat"])

    def test_daily_work_passes(self):
        for d in ("out", "board", ".rm", "public/plates/stage"):
            (self.p / "films/cat" / d).mkdir(parents=True)
        self.table(None, [
            "git status", "git add tools/a.py", "git add -A tools/a.py", f"cd {self.w} && git add specs/094-x tools/a.py", "git commit -m 'git add -A'",
            "git commit --amend --no-edit", "git commit -qm 'add all'", "git commit -F - <<'E'\ngit push origin main\nrm -rf films\nE",
            f"cd {self.w} && git push -u origin 094-x", f"git -C {self.w} push", "git log main", "git checkout -b y",
            "git checkout tools/a.py", "git reset --hard", "git stash", "git restore --staged .", "git clean -nd",
            "rm -rf films/cat/out films/cat/board films/cat/.rm films/cat/public/plates/stage", "rm -rf films/new-copy", "rm -rf /tmp/zzz", "rm films/cat/a.png", "ls lib/lemo",
            "cp lib/lemo/a /tmp/b", "node lib/lemo/x.mjs > out.txt", f"ln -s ../main/lib {self.w}/lib", "sh bin/studio setup",
            "gh pr view", "gh pr comment 1 --body 'then gh pr create'", "echo \"it's fine\" # git add -A",
            f"rm -rf {self.data}/jobs/j-1/films/cat/out", f"rm -rf {self.data}/tmp/x", "find . -name '*.py' | xargs grep git"])
        self.assertIsNone(self.hook("Edit", {"file_path": str(self.p / "tools/a.py")}))

    def test_other_repo_app_job_and_broken_input(self):
        other = self.tmp / "other"
        other.mkdir()
        self.git("init", "-q", at=other)
        self.assertIsNone(self.hook("Bash", {"command": f"cd {other} && git add -A"}))
        self.assertIsNone(self.hook("Bash", {"command": "git add -A"}, STUDIO_JOB="j-1"))
        r = subprocess.run([sys.executable, str(self.p / ".claude/hooks/guard.py")], input="{", text=True, capture_output=True, env=ENV)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_pr_needs_a_passing_run_of_the_committed_content(self):
        pr = {"command": "gh pr create --title x --body y"}
        (self.w / "tools/ae").mkdir()
        (self.w / "tools/ae/b.py").write_text("1\n")
        for s in changed.ENGINES.split():
            (self.w / "tests" / s).mkdir(parents=True)
            (self.w / "tests" / s / "run.sh").write_text("exit 0\n")
        check = lambda: subprocess.run([sys.executable, "tests/changed.py"], cwd=self.w, env=ENV, capture_output=True, text=True)
        self.git("add", "tools/ae/b.py", at=self.w)
        self.assertEqual(check().returncode, 0)                       # staged, before the commit
        self.git("commit", "-qm", "two", at=self.w)
        (self.w / "tools/a.py").write_text("the owner's own edit\n")
        self.assertIsNone(self.hook("Bash", pr, self.w))
        (self.w / "tools/ae/b.py").write_text("2\n")
        self.assertEqual(check().returncode, 1)                       # edited after git add
        self.git("add", "tools/ae/b.py", at=self.w)
        self.git("commit", "-qm", "three", at=self.w)
        self.assertEqual(self.hook("Bash", pr, self.w), "ask")
        (self.w / "tests/ae/run.sh").write_text("echo '- part skipped: no node'\n")
        self.assertEqual(check().returncode, 1)
        self.assertEqual(self.hook("Bash", pr, self.w), "ask")        # a skipped part is no proof
        (self.w / "tests/ae/run.sh").write_text("exit 0\n")
        self.assertEqual(check().returncode, 0)
        self.assertIsNone(self.hook("Bash", pr, self.w))

    def test_session_start(self):
        (self.w / "specs/094-x/HANDOFF.md").write_text("x")
        run = lambda **e: subprocess.run([sys.executable, str(self.p / ".claude/hooks/session_start.py")], text=True, capture_output=True,
                                         input=json.dumps({"cwd": str(self.w)}), env={**ENV, **e}).stdout
        t = time.time()
        out = run()
        self.assertLess(time.time() - t, 1)
        for s in ("094-x", "còn 1 việc", "T002 next thing", "specs/094-x/HANDOFF.md"):
            self.assertIn(s, out)
        self.assertEqual(run(STUDIO_JOB="j"), "")


if __name__ == "__main__":
    unittest.main()
