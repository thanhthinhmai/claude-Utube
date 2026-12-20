"""specs/078: the autopilot decides the reviewer's asks for the owner (fake reviewer verdicts, no Claude)."""
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

from helpers import REPO, Project, W, client

sys.path.insert(0, str(REPO / "tests" / "filmcheck"))
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "runner"))
import samples  # noqa: E402

PASS = [{"id": "script-check", "group": "tech", "result": "pass", "why": "ok"},
        {"id": "script-hook", "group": "craft", "result": "pass", "why": "ok"}]


class Autopilot(unittest.TestCase):
    def setUp(self):
        self.p = Project(ports="18900-18909")
        self.film = samples.review_film(self.p.dir, "night", kit=True)
        out = self.p.cli("job", "start", "--kind", "film", "--name", "night", "--film", "night")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.jid = out.stdout.splitlines()[0]
        self.c = client()
        self.tmp = tempfile.TemporaryDirectory()
        from filmcheck import reviewerset
        self.rs = reviewerset
        reviewerset.set_on(self.film, True, None, True)

    def tearDown(self):
        os.environ.pop("STUDIO_REVIEWER_FAKE", None)
        self.tmp.cleanup()
        self.p.close()

    def request(self, kind="script") -> str:
        s = self.p.dir / "s.md"
        s.write_text("ready")
        out = self.p.cli("review", "request", self.jid, "--kind", kind, "--film", "night", "--summary", str(s))
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.splitlines()[0]

    def ask(self, items=PASS, recommend="Approve it", text="Is the tone right?"):
        f = Path(self.tmp.name) / "v.json"
        f.write_text(json.dumps({"verdict": "ask", "summary": "s", "items": items, "notes": [],
                                 "questions": [{"text": text, "options": ["Approve", "Change"], "recommend": recommend}]}))
        os.environ["STUDIO_REVIEWER_FAKE"] = str(f)

    def tick(self):
        """One worker pass: reviewer, then autopilot."""
        import worker
        from studio import jobs
        w = types.SimpleNamespace(runs={})
        j = jobs.load(self.jid)
        r = worker.Worker._reviewable(w, j)
        if r is not None:
            worker.Worker.review_one(w, j, r)
        worker.Worker.run_autopilot(w)

    def last(self):
        from studio import jobs, reviews
        return reviews.load(jobs.load(self.jid)["review_ids"][-1])

    def test_approves_when_clean_and_recommended(self):
        self.request()
        self.ask()
        self.tick()
        r = self.last()
        self.assertEqual((r["decision"]["value"], r["decision"]["source"]), ("approve", "autopilot"))
        a = json.loads((self.film / "checks.json").read_text())["reviews"]["approved"]["script"]
        self.assertEqual(a["by"], "autopilot")
        # the owner can take it back like the reviewer's
        self.assertEqual(self.c.post(f"/api/v1/reviews/{r['id']}/undo-reviewer", headers=W, json={}).status_code, 200)

    def test_sends_back_with_the_recommendation(self):
        self.request()
        self.ask(items=PASS + [{"id": "tech-order", "group": "tech", "result": "fail", "why": "Design is stale"}],
                 recommend="Rebuild Design first, then approve")
        self.tick()
        d = self.last()["decision"]
        self.assertEqual((d["value"], d["source"]), ("revise", "autopilot"))
        self.assertIn("Design is stale", d["note"])
        self.assertIn("workflow status", d["note"])
        self.assertIn("Rebuild Design first", d["note"])

    def test_cap_then_the_owner(self):
        self.ask(recommend="Make it shorter")
        for n in range(self.rs.MAX_AUTOPILOT):
            self.request()
            self.tick()
            self.assertEqual(self.last()["decision"]["source"], "autopilot", n)
        self.request()
        self.tick()
        r = self.last()
        self.assertIsNone(r["decision"])
        self.assertTrue(r["reviewer"]["autopilot_gave_up"])
        # an approval starts the count again
        self.ask()
        self.c.post(f"/api/v1/reviews/{r['id']}/decision", headers=W, json={
            "value": "approve", "base": self.c.get(f"/api/v1/jobs/{self.jid}/steps").json()["points"]["script"]["fingerprint"]})
        self.assertEqual(self.rs.autopilot_count(self.film, "script"), 0)

    def test_never_answers_a_question(self):
        s = self.p.dir / "q.md"
        s.write_text("Spend 2000 ElevenLabs characters?")
        self.p.cli("review", "request", self.jid, "--kind", "question", "--summary", str(s))
        self.ask()
        self.tick()
        self.assertIsNone(self.last()["decision"])

    def test_off_leaves_the_ask(self):
        self.rs.set_on(self.film, True, None, False)
        self.request()
        self.ask()
        self.tick()
        self.assertIsNone(self.last()["decision"])
        r = self.c.put(f"/api/v1/jobs/{self.jid}/reviewer", headers=W, json={"on": True, "autopilot": True})
        self.assertTrue(r.json()["autopilot"])

    def test_error_is_retried_once(self):
        self.request()
        os.environ["STUDIO_REVIEWER_FAKE"] = str(Path(self.tmp.name) / "missing.json")
        self.tick()
        self.assertEqual(self.last()["reviewer"]["state"], "retry")
        self.tick()                                    # the reviewer fails again: now it waits for the owner
        self.tick()
        r = self.last()
        self.assertEqual(r["reviewer"]["state"], "error")
        self.assertIsNone(r["decision"])

    def test_stuck_reviewer_runs_again(self):
        from studio import store
        rid = self.request()
        store.doc_update("review", rid, lambda x: x.update(reviewer={"state": "running", "fingerprint": "x",
                                                                     "at": "2020-01-01T00:00:00+00:00"}))
        self.ask()
        self.tick()                                    # freed, then reviewed and decided in the next pass
        self.tick()
        self.assertEqual(self.last()["decision"]["source"], "autopilot")


class Rules(unittest.TestCase):
    def test_recommendation_words(self):
        import autopilot
        ok = {"items": PASS, "questions": [{"text": "q", "recommend": "Approve as it is"}]}
        self.assertEqual(autopilot.decide(ok)[0], "approve")
        for rec in ("Look at D9 first, then approve", "Do not approve yet", "Send notes to Claude"):
            self.assertEqual(autopilot.decide({"items": PASS, "questions": [{"text": "q", "recommend": rec}]})[0],
                             "revise", rec)
        self.assertEqual(autopilot.decide({"items": PASS, "questions": []})[0], "revise")


if __name__ == "__main__":
    unittest.main()
