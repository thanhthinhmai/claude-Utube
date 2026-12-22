"""specs/079: a film job keeps its work folder until the owner deletes it; the owner resumes a failed or stopped film
job (same session, no new charge); the reviewer's tokens are recorded apart and never trip the job's token limit."""
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from helpers import PASSWORD, W, Studio, account_id

CAP = "The job used more than its token limit and was stopped. Your credit was refunded."


class KeepFilmJobs(unittest.TestCase):
    def setUp(self):
        self.s = Studio()
        from studio import accounts
        accounts.signup("boss@example.com", PASSWORD, True, role="admin", verified=True)
        self.admin = self.s.client()
        assert self.admin.post("/api/v1/auth/login", json={"email": "boss@example.com", "password": PASSWORD},
                               headers=W).status_code == 200
        self.c = self.s.signup_verified("member@example.com")

    def tearDown(self):
        self.s.close()

    def job(self, kind="film", status="failed", error=CAP, tokens=0, hours=3):
        from studio import jobs, store
        j = jobs.build(kind, "A job", {}, owner=account_id(self.c), status="queued", extra={"charged": True})
        j["input"] = {"kind": kind, "film": "f1"}
        j["status"], j["agent_session"], j["tokens"] = "running", "sess-1", tokens
        store.doc_put("job", j["id"], j)
        work = self.s.worker.work_dir(j["id"])
        (work / "films" / "f1").mkdir(parents=True)
        (work / "films" / "f1" / "film.json").write_text("{}")
        jobs.finish(j["id"], status, error, refund=status == "failed")
        old = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat(timespec="seconds")
        with mock.patch.object(store, "now_iso", lambda: old):
            jobs.update(j["id"], lambda x: None)
        return j["id"], work

    # ----- US1 -----
    def test_cleanup_keeps_film_folders_and_removes_others(self):
        failed, wf = self.job()
        stopped, ws = self.job(status="stopped", error="No answer for 7 days")
        learn, wl = self.job(kind="learn", status="failed", error="boom")
        self.s.worker.clean()
        self.assertTrue((wf / "films" / "f1" / "film.json").is_file())
        self.assertTrue((ws / "films" / "f1" / "film.json").is_file())
        self.assertFalse(wl.exists())

    # ----- US2 -----
    def test_resume_after_raising_the_limit(self):
        from studio import jobs
        jid, _ = self.job(tokens=50_000_000)
        url = f"/api/v1/jobs/{jid}/resume"
        self.assertEqual(self.c.post(url, headers=W, json={}).status_code, 403)          # not the owner
        r = self.admin.post(url, headers=W, json={})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (409, "token_limit"))
        r = self.admin.put("/api/v1/admin/settings", json={"job_token_cap": 100_000_000}, headers=W)
        self.assertEqual(r.status_code, 200, r.text)
        r = self.admin.post(url, headers=W, json={})
        self.assertEqual(r.status_code, 200, r.text)
        j = jobs.load(jid)
        self.assertEqual((j["status"], j["error"], j["agent_session"]), ("queued", None, "sess-1"))
        self.assertFalse(j["charged"])                                                  # no new charge
        self.assertIn("workflow status f1", j["resume"])
        self.assertIn("Resumed by the owner", j["log"][-1]["line"])
        self.assertEqual(self.admin.post(url, headers=W, json={}).status_code, 409)     # queued now

    def test_resume_refused_without_folder_or_for_other_jobs(self):
        import shutil
        jid, work = self.job(status="stopped", error="Stopped by the customer")
        shutil.rmtree(work)
        r = self.admin.post(f"/api/v1/jobs/{jid}/resume", headers=W, json={})
        self.assertEqual(r.status_code, 409)
        self.assertIn("folder", r.json()["error"]["message"])
        learn, _ = self.job(kind="learn", status="failed", error="boom")
        self.assertEqual(self.admin.post(f"/api/v1/jobs/{learn}/resume", headers=W, json={}).status_code, 409)

    # ----- US3 -----
    def test_reviewer_tokens_apart_and_never_over_the_limit(self):
        import proxy
        from studio import jobs, quotas, store
        from studio.api_online import job_usage
        j = jobs.build("film", "A job", {}, owner=account_id(self.c), status="queued", extra={"charged": True})
        j["status"], j["tokens"] = "running", 0
        store.doc_put("job", j["id"], j)
        cap = quotas.settings()["job_token_cap"]
        usage = {"input_tokens": cap, "output_tokens": 10}
        self.assertTrue(proxy.issue(j["id"], reviewer=True).startswith(proxy.REVIEWER_PREFIX))
        proxy.charge({**jobs.load(j["id"]), "_reviewer": True}, "plan:1", "claude-opus-5-5", usage)
        got = jobs.load(j["id"])
        self.assertEqual((got["status"], got["tokens"], got["reviewer_tokens"]), ("running", 0, cap + 10))
        u = job_usage(j["id"])
        self.assertEqual((u["tokens"], u["reviewer_tokens"], u["reviewer_calls"]), (0, cap + 10, 1))
        proxy.charge(jobs.load(j["id"]), "plan:1", "claude-opus-5-5", usage)            # the job's own call counts
        self.assertEqual(jobs.load(j["id"])["status"], "failed")


if __name__ == "__main__":
    unittest.main()
