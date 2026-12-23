"""specs/081: Claude may send two reviews at once (Camera and Actions). The job goes on only when both are decided,
with both decisions in the message; a run that ends while one is still open waits for it instead of failing; a
review sent again later of the same kind replaces the earlier one (rained-upward job, 2026-12-23)."""
import unittest

from helpers import Studio, account_id


class TwoReviews(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        self.c = self.s.signup_verified("two@example.com")
        from studio import jobs, store
        j = jobs.build("film", "Rain film", {}, owner=account_id(self.c), status="queued", extra={"charged": True})
        j["input"] = {"kind": "film", "film": "f1"}
        j["status"], j["agent_session"] = "running", "sess-1"
        store.doc_put("job", j["id"], j)
        self.jid = j["id"]
        self.s.worker.work_dir(self.jid).mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        self.s.close()

    def ask(self, kind):
        from studio import reviews
        return reviews.create(self.jid, kind, "", "please look")["id"]

    def test_goes_on_when_both_are_decided(self):
        from studio import jobs, reviews
        a, b = self.ask("treatment"), self.ask("question")
        self.assertEqual([r["id"] for r in reviews.open_reviews(jobs.load(self.jid))], [b, a])
        reviews.decide(b, "approve", note="blue")
        self.s.worker.resume_answered()
        j = jobs.load(self.jid)
        self.assertEqual(j["status"], "waiting_review")                    # the treatment is still open
        self.assertIn("treatment", j["step"])
        reviews.decide(a, "approve")
        self.s.worker.resume_answered()
        self.assertEqual(jobs.load(self.jid)["status"], "queued")

    def test_sent_again_replaces_the_earlier_one(self):
        from studio import jobs, reviews
        self.ask("question")
        again = self.ask("question")
        self.assertEqual([r["id"] for r in reviews.open_reviews(jobs.load(self.jid))], [again])
        reviews.decide(again, "approve", note="yes")
        self.s.worker.resume_answered()
        self.assertEqual(jobs.load(self.jid)["status"], "queued")          # the earlier one is not waited for

    def test_a_run_that_ends_waiting_is_not_a_failure(self):
        from studio import jobs, store
        self.ask("question")
        j = jobs.load(self.jid)
        j["status"] = "running"                                            # resumed after another review, then ended
        store.doc_put("job", self.jid, j)
        self.s.worker.finished(self.jid, 0)
        j = jobs.load(self.jid)
        self.assertEqual(j["status"], "waiting_review", j.get("error"))
        self.assertIn("waiting for the question", j["log"][-1]["line"])


if __name__ == "__main__":
    unittest.main()
