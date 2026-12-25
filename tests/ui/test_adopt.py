"""specs/076 FR-030 (T033): `job adopt` moves a chat film job to the app: the plan without --yes, the flip with it
(pull, push, the film copied into the job's folder, the open review moved), the refusal on unpulled app edits."""
import argparse
import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from helpers import REPO

sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "studio"))


class Adopt(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("STUDIO_DATA", "STUDIO_MODE")}
        self.data = Path(tempfile.mkdtemp(prefix="adopt data."))
        self.proj = Path(tempfile.mkdtemp(prefix="adopt proj."))
        os.environ.update(STUDIO_DATA=str(self.data), STUDIO_MODE="online")
        import studio_cli
        from studio import jobs, reviews
        self.cli, self.jobs, self.reviews = studio_cli, jobs, reviews
        film = self.proj / "films" / "coin"
        (film / "episode").mkdir(parents=True)
        (film / "episode" / "shots.tsx").write_text("export const S1 = 1;\n")
        (film / "checks.json").write_text('{"reviews": {"approved": {"design@cast": {"at": "x"}}}}\n')
        (film / ".rm").mkdir()
        (film / ".rm" / "big").write_text("stage")
        (film / "out").mkdir()
        (film / "out" / "coin-final.mp4").write_bytes(b"video")
        j = jobs.create("film", "coin", {"film": "coin"}, extra={"source": "chat", "film_dir": str(film)})
        s = self.proj / "s.md"
        s.write_text("Design ready")
        self.rv = reviews.create(j["id"], "design", None, s.read_text())
        self.jid = j["id"]
        self.patch = mock.patch.multiple(studio_cli, HOST={"data": str(self.data), "web": 0}, PROJECT=self.proj)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def run_adopt(self, yes, pull=None):
        from filmcheck import appsync
        st = appsync.Store(self.data / "lib", "coin")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(appsync, "find_store", return_value=st), \
                mock.patch.object(appsync, "pull", pull or (lambda f, s: {"files": [], "store": "x"})) as _p, \
                mock.patch.object(appsync, "push", return_value={}) as push, \
                mock.patch("studio.host.owner_id", return_value="owner"), redirect_stdout(out), redirect_stderr(err):
            code = self.cli.job_adopt(argparse.Namespace(id=self.jid, yes=yes))
        return code, out.getvalue() + err.getvalue(), push

    def test_plan_without_yes_changes_nothing(self):
        code, text, push = self.run_adopt(False)
        self.assertEqual(code, 1)
        self.assertIn("--yes", text)
        self.assertFalse(push.called)
        self.assertEqual(self.jobs.load(self.jid)["source"], "chat")

    def test_flip(self):
        code, text, push = self.run_adopt(True)
        self.assertEqual(code, 0, text)
        self.assertTrue(push.called)
        j = self.jobs.load(self.jid)
        self.assertEqual(j["source"], "app")
        self.assertTrue(j["adopted_at"])
        self.assertIn("charged", j)
        dst = Path(j["film_dir"])
        self.assertTrue((dst / "episode" / "shots.tsx").is_file())
        self.assertIn("design@cast", (dst / "checks.json").read_text())        # approvals kept
        self.assertFalse((dst / ".rm").exists())                               # the render stage is not copied
        self.assertTrue(self.reviews.load(self.rv["id"])["moved_to_app"])
        self.assertEqual(self.run_adopt(True)[0], 2)                           # twice: already the app's

    def test_film_with_no_video_yet(self):
        """2026-12-25 (vay-gio): a film at the Voice step moves too; the app has no copy, there is no video to push."""
        (self.proj / "films" / "coin" / "out" / "coin-final.mp4").unlink()
        code, text, push = self.run_adopt(True, mock.Mock(side_effect=AssertionError("nothing to pull")))
        self.assertEqual(code, 0, text)
        self.assertFalse(push.called)
        j = self.jobs.load(self.jid)
        self.assertEqual(j["source"], "app")
        self.assertTrue((Path(j["film_dir"]) / "episode" / "shots.tsx").is_file())

    def test_no_video_but_in_the_app_still_syncs(self):
        (self.proj / "films" / "coin" / "out" / "coin-final.mp4").unlink()
        (self.data / "accounts" / "owner" / "films" / "coin").mkdir(parents=True)
        code, text, push = self.run_adopt(True)
        self.assertEqual(code, 0, text)
        self.assertTrue(push.called)

    def test_unpulled_edits_refused(self):
        from filmcheck import appsync

        def pull(f, s):
            raise appsync.SyncError(1, "changed in both the app and the project since the last sync: episode/shots.tsx")
        code, text, push = self.run_adopt(True, pull)
        self.assertEqual(code, 4)
        self.assertFalse(push.called)
        self.assertEqual(self.jobs.load(self.jid)["source"], "chat")


if __name__ == "__main__":
    unittest.main()
