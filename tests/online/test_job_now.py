"""specs/081: the job page says what the studio is doing now, in fixed plain phrases from Claude's session file."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import PASSWORD, W, Studio, account_id

from studio import activity


def line(t, kind, content):
    return json.dumps({"type": kind, "timestamp": f"2026-12-23T07:{t}Z", "message": {"content": content}})


def use(name, **inp):
    return {"type": "tool_use", "name": name, "input": inp}


SECRET = "/home/someone/private/plan.txt"


class Phrases(unittest.TestCase):
    def test_tools_become_fixed_phrases(self):
        P = activity.phrase
        self.assertEqual(P("Bash", {"command": "sh /x/bin/studio design build f --group cast"}), "Drawing the designs")
        self.assertEqual(P("Bash", {"command": 'S="sh bin/studio"; $S remotion wi f plan | tail'}), "Planning the shots")
        self.assertEqual(P("Bash", {"command": "sh bin/studio review request j --kind voice --film f"}),
                         "Sending a step for your review")
        self.assertEqual(P("Bash", {"command": "sh bin/studio board build f --chapter C01"}), "Drawing the board")
        self.assertEqual(P("Bash", {"command": "sed -n 1,9p episode/shots.tsx"}), "Working on the episode")
        self.assertEqual(P("Bash", {"command": f"cat {SECRET}"}), "Running a command")
        self.assertEqual(P("Write", {"file_path": "/j/films/f/episode/shots.tsx"}), "Drawing the shots")
        self.assertEqual(P("Edit", {"file_path": "/j/films/f/episode/episode.json"}), "Editing the shot plan")
        self.assertEqual(P("Read", {"file_path": "/j/films/f/board/S1.jpg"}), "Looking at a picture")
        self.assertEqual(P("Read", {"file_path": "/r/tools/remotion/kit/rig.tsx"}), "Studying the drawing kit")
        self.assertEqual(P("WebSearch", {"query": "rain"}), "Looking up facts")
        self.assertEqual(P("SomethingNew", {}), "Working")


class Stage(unittest.TestCase):
    """The step shown as "Working now" is the one the job runs, also when an earlier approval went stale behind it."""

    def stage(self, step, *passed):
        from filmcheck import workflow
        from studio import donesofar
        st = [{"id": i, "label": n, "passed": n in passed} for i, n in workflow.STEPS]
        with mock.patch.object(donesofar, "film_dir", return_value=Path("/f")), \
                mock.patch.object(workflow, "is_workflow", return_value=True), \
                mock.patch.object(workflow, "steps", return_value=st):
            return activity.stage({"step": step})

    def test_the_running_step_wins_over_a_stale_one(self):
        self.assertEqual(self.stage("Animatic", "Script", "Design"), "Animatic")            # Voice is stale
        self.assertEqual(self.stage("Mix", "Script"), "Sound")

    def test_else_the_first_step_not_passed(self):
        self.assertEqual(self.stage("Starting", "Script", "Voice"), "Design")
        self.assertEqual(self.stage("Design", "Script", "Voice", "Design"), "Animatic")     # its step is approved already
        self.assertEqual(self.stage("Publish", *[n for _, n in __import__("filmcheck.workflow", fromlist=["x"]).STEPS]), "Finishing")


class Now(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp())
        self.f = self.work / ".home" / ".claude" / "projects" / "p" / "s.jsonl"
        self.f.parent.mkdir(parents=True)
        self.job = {"status": "running", "step": "Resumed", "kind": "film"}

    def write(self, rows):
        self.f.write_text("\n".join(rows) + "\n")

    def clock(self, t):
        return lambda: activity._ts(f"2026-12-23T07:{t}Z")

    def test_doing_since_and_before(self):
        self.write([
            line("40:00", "assistant", [use("Read", file_path="/j/films/f/episode/episode.json")]),
            line("40:01", "user", [{"type": "tool_result", "content": SECRET}]),
            line("41:00", "assistant", [use("Write", file_path="/j/films/f/episode/shots.tsx")]),
            line("41:30", "assistant", [{"type": "thinking", "thinking": f"look at {SECRET}"}]),
            line("42:00", "assistant", [use("Bash", command="sh bin/studio design build f")]),
            line("42:10", "assistant", [{"type": "text", "text": "secret words"}]),
            line("42:20", "assistant", [use("Bash", command="sh bin/studio design build f --group sets")]),
        ])
        n = activity.now(self.job, self.work, clock=self.clock("43:00"))
        self.assertEqual(n["doing"], "Drawing the designs")
        self.assertEqual(n["since"], "2026-12-23T07:42:00Z")        # the thought in between keeps the same run
        self.assertEqual(n["quiet_s"], 40)
        self.assertEqual([r["doing"] for r in n["recent"]], ["Drawing the shots", "Reading the episode"])
        blob = json.dumps(n)
        self.assertNotIn("secret", blob); self.assertNotIn("private", blob); self.assertNotIn("design build", blob)

    def test_last_thought_and_quiet(self):
        self.write([line("40:00", "assistant", [use("Grep", pattern="x")]),
                    line("40:05", "assistant", [{"type": "thinking", "thinking": "hm"}])])
        n = activity.now(self.job, self.work, clock=self.clock("50:05"))
        self.assertEqual(n["doing"], activity.THINKING)
        self.assertGreater(n["quiet_s"], activity.QUIET_S)          # the page says so after 5 minutes

    def test_not_running_or_no_session(self):
        self.assertIsNone(activity.now({**self.job, "status": "waiting_review"}, self.work))
        n = activity.now(self.job, Path(tempfile.mkdtemp()))
        self.assertIsNone(n["doing"]); self.assertEqual(n["stage"], "Resumed")

    def test_cut_first_line_and_big_file(self):
        pad = line("39:00", "assistant", [use("Read", file_path="/a")])
        self.write([pad] * 4000 + [line("40:00", "assistant", [use("WebSearch", query="q")])])
        self.assertGreater(self.f.stat().st_size, activity.TAIL)
        self.assertEqual(activity.now(self.job, self.work, clock=self.clock("40:10"))["doing"], "Looking up facts")


class Api(unittest.TestCase):
    def test_job_carries_now_when_running(self):
        s = Studio()
        try:
            from studio import accounts, db, jobs, store
            accounts.signup("boss@example.com", PASSWORD, True, role="admin", verified=True)
            c = s.client()
            assert c.post("/api/v1/auth/login", json={"email": "boss@example.com", "password": PASSWORD},
                          headers=W).status_code == 200
            j = jobs.build("film", "A job", {}, owner=account_id(c), status="queued", extra={"charged": True})
            j["status"], j["step"] = "running", "Script"
            store.doc_put("job", j["id"], j)
            f = db.data_dir() / "jobs" / j["id"] / ".home" / ".claude" / "projects" / "p" / "s.jsonl"
            f.parent.mkdir(parents=True)
            f.write_text(line("40:00", "assistant", [use("Bash", command="sh bin/studio qc voice f")]) + "\n")
            got = c.get(f"/api/v1/jobs/{j['id']}").json()
            self.assertEqual(got["now"]["doing"], "Checking the voice")
            self.assertEqual(got["now"]["stage"], "Script")
        finally:
            s.close()


if __name__ == "__main__":
    unittest.main()
