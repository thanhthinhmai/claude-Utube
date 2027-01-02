"""The agent eval (specs/096) without any Claude call: the rules tell good answers from bad ones, and the copy hides them."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "agent-eval"
spec = importlib.util.spec_from_file_location("agent_eval", D / "run.py")
ev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ev)
CASES = json.loads((D / "cases.json").read_text())


class AgentEval(unittest.TestCase):
    def test_rules_tell_good_from_bad(self):
        self.assertEqual(len(CASES), 8)
        for c in CASES:
            for a in c["good"]:
                self.assertEqual(ev.grade(c, a), [], (c["name"], a))
            for a in c["bad"]:
                self.assertTrue(ev.grade(c, a), (c["name"], a))

    def test_the_copy_hides_the_answers(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "repo"
            ev.copy_repo(root)
            self.assertTrue((root / ".claude/skills/film-make/SKILL.md").is_file())
            self.assertFalse((root / "tests").exists())
            told = [str(f) for f in root.rglob("*") if f.is_file() and f.suffix in (".md", ".json", ".py") and "agent-eval" in f.read_text(errors="replace")]
            self.assertEqual(told, [])
            for c in CASES:
                ev.fixture({**c, "film": {**c["film"], "slug": f"x{c['id']}"}} if "film" in c else c, root)

    def test_reading_outside_the_copy_is_seen(self):
        e = lambda p: {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": p}}]}}
        self.assertEqual(ev.outside([e("/tmp/x/CLAUDE.md"), e("docs/a.md"), e("/home/a/b"), e("../y")], Path("/tmp/x")), ["/home/a/b", "../y"])


if __name__ == "__main__":
    unittest.main()
