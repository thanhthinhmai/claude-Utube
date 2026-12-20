"""specs/077: the reviewer agent approves, sends notes or asks, through the normal review path (fake verdicts, no Claude)."""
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

ITEMS = [{"id": "script-check", "group": "tech", "result": "pass", "why": "status passes"},
         {"id": "ux-readable", "group": "ux", "result": "pass", "why": "clear"},
         {"id": "script-hook", "group": "craft", "result": "pass", "why": "the first line promises"}]


class Reviewer(unittest.TestCase):
    def setUp(self):
        self.p = Project(ports="18890-18899")
        self.film = samples.review_film(self.p.dir, "night", kit=True)
        out = self.p.cli("job", "start", "--kind", "film", "--name", "night", "--film", "night")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.jid = out.stdout.splitlines()[0]
        self.c = client()
        self.tmp = tempfile.TemporaryDirectory()
        from filmcheck import reviewerset
        self.rs = reviewerset
        reviewerset.set_on(self.film, True)

    def tearDown(self):
        os.environ.pop("STUDIO_REVIEWER_FAKE", None)
        self.tmp.cleanup()
        self.p.close()

    def request(self) -> str:
        s = self.p.dir / "s.md"
        s.write_text("Script ready")
        out = self.p.cli("review", "request", self.jid, "--kind", "script", "--film", "night", "--summary", str(s))
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.splitlines()[0]

    def fake(self, verdict: dict) -> None:
        f = Path(self.tmp.name) / "v.json"
        f.write_text(json.dumps({"summary": "", "items": ITEMS, "notes": [], "questions": [], **verdict}))
        os.environ["STUDIO_REVIEWER_FAKE"] = str(f)

    def review(self):
        """One worker pass: pick the open review, run the (fake) reviewer, apply. Returns the review or None."""
        import worker
        from studio import jobs, reviews
        w = types.SimpleNamespace(runs={})
        j = jobs.load(self.jid)
        r = worker.Worker._reviewable(w, j)
        if r is None:
            return None
        worker.Worker.review_one(w, j, r)
        return reviews.load(r["id"])

    def test_approves_a_clean_step(self):                                       # US1
        rid = self.request()
        self.fake({"verdict": "approve"})
        r = self.review()
        self.assertEqual(r["decision"]["value"], "approve")
        self.assertEqual(r["decision"]["source"], "reviewer")
        self.assertEqual(r["reviewer"]["verdict"], "approve")
        a = json.loads((self.film / "checks.json").read_text())["reviews"]["approved"]["script"]
        self.assertEqual((a["by"], a["source"], a["review_id"]), ("reviewer", "reviewer", rid))
        self.assertIsNone(self.review())                                          # decided: nothing more to look at
        log = [x["line"] for x in self.c.get(f"/api/v1/jobs/{self.jid}").json()["log"]]
        self.assertTrue(any("via the reviewer" in x for x in log), log)
        # US4: the owner takes the approval back; the reviewer leaves this content to the owner
        r2 = self.c.post(f"/api/v1/reviews/{rid}/undo-reviewer", headers=W, json={})
        self.assertEqual(r2.status_code, 200, r2.text)
        self.assertEqual(r2.json()["removed"], ["script"])
        self.assertNotIn("script", json.loads((self.film / "checks.json").read_text())["reviews"]["approved"])
        self.request()
        self.assertIsNone(self.review())
        self.assertEqual(self.c.post(f"/api/v1/reviews/{rid}/undo-reviewer", headers=W, json={}).status_code, 200)

    def test_failed_item_is_never_approved(self):                               # FR-005
        self.request()
        self.fake({"verdict": "approve", "items": ITEMS[:2] + [{**ITEMS[2], "result": "unsure"}]})
        r = self.review()
        self.assertIsNone(r["decision"])
        self.assertEqual(r["reviewer"]["verdict"], "ask")
        self.assertIn("script-hook", r["reviewer"]["questions"][0]["text"])

    def test_notes_then_the_owner_after_two_rounds(self):                       # US2, FR-007
        note = {"target": "P03", "text": "The third paragraph says two things: keep one."}
        for n in (1, 2):
            self.request()
            self.fake({"verdict": "notes", "notes": [note], "items": [{**ITEMS[2], "result": "fail"}]})
            r = self.review()
            self.assertEqual((r["decision"]["value"], r["decision"]["source"]), ("revise", "reviewer"))
            self.assertIn("P03: The third paragraph", r["decision"]["note"])
            self.assertEqual(self.rs.rounds(self.film, "script"), n)
        rid = self.request()
        r = self.review()
        self.assertIsNone(r["decision"])                                          # the third time: the owner decides
        self.assertEqual(r["reviewer"]["verdict"], "ask")
        # the owner decides: the reviewer's rounds start again
        self.assertEqual(self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W,
                                     json={"value": "revise", "note": "Shorter please"}).status_code, 201)
        self.assertEqual(self.rs.rounds(self.film, "script"), 0)

    def test_asks_and_waits(self):                                              # US3
        self.request()
        self.fake({"verdict": "ask", "questions": [{"text": "Is the joke in P02 the tone you want?",
                                                     "options": ["Keep it", "Make it softer"], "recommend": "Keep it"}]})
        r = self.review()
        self.assertIsNone(r["decision"])
        self.assertEqual(r["reviewer"]["questions"][0]["recommend"], "Keep it")
        self.assertIsNone(self.review())                                          # same content: asked once
        v = self.c.get(f"/api/v1/jobs/{self.jid}").json()
        self.assertEqual(v["reviews"][-1]["reviewer"]["verdict"], "ask")

    def test_the_owner_wins(self):                                              # FR-010
        import reviewer
        from studio import reviews
        rid = self.request()
        fp = self.rs.fingerprint(self.film, "script")
        self.assertEqual(self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W,
                                     json={"value": "revise", "note": "Mine first"}).status_code, 201)
        v = reviewer.valid({"verdict": "approve", "summary": "", "items": ITEMS, "notes": [], "questions": []})
        self.assertEqual(reviewer.apply(rid, v, self.film, fp), "dropped")
        self.assertEqual(reviews.load(rid)["decision"]["source"], "ui")
        # the step changed while the reviewer looked: dropped too
        rid = self.request()
        p = self.film / "SCRIPT.md"
        p.write_text(p.read_text() + "\n")
        self.assertEqual(reviewer.apply(rid, v, self.film, fp), "dropped")

    def test_off_and_settings(self):                                            # US4
        r = self.c.put(f"/api/v1/jobs/{self.jid}/reviewer", headers=W, json={"on": False})
        self.assertEqual((r.status_code, r.json()["on"]), (200, False))
        self.request()
        self.assertIsNone(self.review())
        r = self.c.put(f"/api/v1/jobs/{self.jid}/reviewer", headers=W, json={"on": True, "steps": ["camera"]})
        self.assertEqual(r.json()["steps"], ["camera"])
        self.assertIsNone(self.review())                                          # script is not one of its steps
        self.assertEqual(self.c.put(f"/api/v1/jobs/{self.jid}/reviewer", headers=W,
                                    json={"on": True, "steps": ["question"]}).status_code, 422)
        self.assertEqual(self.c.get(f"/api/v1/jobs/{self.jid}/reviewer").json()["steps"], ["camera"])

    def test_error_leaves_it_to_the_owner(self):
        self.request()
        os.environ["STUDIO_REVIEWER_FAKE"] = str(Path(self.tmp.name) / "missing.json")
        r = self.review()
        self.assertIsNone(r["decision"])
        self.assertEqual(r["reviewer"]["state"], "error")
        self.assertIsNone(self.review())                                          # not again on the same content


class Verdicts(unittest.TestCase):
    def test_schema_cleanup(self):
        import reviewer
        self.assertIsNone(reviewer.valid({"verdict": "maybe"}))
        v = reviewer.valid({"verdict": "notes", "summary": "x", "items": [], "notes": [], "questions": []})
        self.assertEqual(v["verdict"], "ask")                                     # notes without a note
        self.assertTrue(v["questions"])
        v = reviewer.valid({"verdict": "approve", "summary": "", "items": [], "notes": [], "questions": []})
        self.assertEqual(v["verdict"], "ask")                                     # nothing scored, nothing approved

    def test_prompt_has_no_audio_and_the_checklist(self):
        import reviewer
        p = reviewer.prompt({"summary_md": "Camera K02 ready"}, Path("/x/films/coin"), "camera")
        self.assertIn("[cam-measure]", p)
        self.assertIn("[ux-readable]", p)
        self.assertIn("K02", p)
        self.assertIn("no audio", reviewer.SYSTEM)
        for kind in ("script", "voice", "design", "animatic", "camera", "actions", "board", "video", "mix", "publish",
                     "cast", "shots"):
            self.assertTrue((reviewer.CHECKLISTS / f"{kind}.md").is_file(), kind)
        self.assertNotIn("qc except", " ".join(reviewer.READ_ONLY))


if __name__ == "__main__":
    unittest.main()
