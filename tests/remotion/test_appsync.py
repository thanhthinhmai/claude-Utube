"""specs/067 US3: guarded `film push|pull` against a fake app store reached through a fake wsl.exe (SC-004)."""
import json
import os
import tempfile
import unittest
from pathlib import Path

from appstore import app_store, fake_wsl, notes, project_film, snapshot, studio, write_tree

from filmcheck import appsync  # noqa: E402  (path set by appstore)

NAME = "ifn-follow"
FIXED = ["S7", "S8", "S15", "S21", "S22"]


def old_code():
    return {f"episode/set_{s.lower()}.tsx": f"// {s} before the app fix\n" for s in FIXED} | {
        "episode/index.tsx": "export {};\n", "public/words.json": "[]"}


def app_code():
    return {f"episode/set_{s.lower()}.tsx": f"// {s} FIXED in the app\n" for s in FIXED} | {
        "episode/index.tsx": "export {};\n", "public/words.json": "[]"}


class AppSync(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.env = fake_wsl(self.base)
        self.home = Path(self.env["FAKE_WSL_HOME"])
        # the 2026-12-14 case: the app job fixed five shots and rendered; the project never saw it
        self.app = app_store(self.home, NAME, app_code() | {
            f"{NAME}.mp4": b"APP-VIDEO-WITH-FIXES", "shots.json": '{"shots": []}',
            "shot-notes.json": notes(*[(s, f"n-{s}", True, "2026-12-13T10:00:00+00:00") for s in FIXED]),
            ".job.json": "{}", ".rm/x": "stage"})
        self.film = project_film(self.base, NAME, old_code() | {
            f"out/{NAME}-final.mp4": b"PROJECT-MASTER-V1", "out/shots.json": '{"shots": [1]}'})

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        return studio(self.base, self.env, "film", *args)

    def test_sc004_first_push_refused_names_five_files(self):
        before = snapshot(self.app)
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        for s in FIXED:
            self.assertIn(f"episode/set_{s.lower()}.tsx", r.stderr)
        self.assertIn(f"sh bin/studio film pull {NAME}", r.stderr)
        self.assertIn("note S7 n-S7: fixed", r.stderr)
        self.assertIn("store: ClaudeUtube:", r.stdout)
        self.assertEqual(snapshot(self.app), before, "no app file may change on refusal")

    def test_pull_then_push(self):
        master = self.film / "out" / f"{NAME}-final.mp4"
        link = self.base / "linked-master.mp4"
        os.link(master, link)                                  # the app library holds a hard link of the master
        r = self.run_cli("pull", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for s in FIXED:
            rel = f"episode/set_{s.lower()}.tsx"
            self.assertEqual((self.film / rel).read_text(), f"// {s} FIXED in the app\n")
            bak = list((self.film / ".pulled").glob(f"*/{rel}"))
            self.assertEqual(len(bak), 1)
            self.assertIn("before the app fix", bak[0].read_text())
        self.assertEqual(master.read_bytes(), b"APP-VIDEO-WITH-FIXES")
        self.assertEqual(link.read_bytes(), b"PROJECT-MASTER-V1", "pull must not write through a hard link")
        rec = json.loads((self.app / ".sync.json").read_text())
        self.assertEqual(rec["by"], "pull")
        self.assertNotIn(".job.json", rec["files"])
        # a second pull is a no-op
        r = self.run_cli("pull", NAME)
        self.assertIn("already in sync", r.stdout)

        # a new render in the project, then push
        (self.film / "episode" / "set_s7.tsx").write_text("// S7 fixed again in chat\n")
        (self.film / "out" / f"{NAME}-final.mp4").unlink()
        (self.film / "out" / f"{NAME}-final.mp4").write_bytes(b"PROJECT-MASTER-V2")
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.app / f"{NAME}.mp4").read_bytes(), b"PROJECT-MASTER-V2")
        self.assertEqual((self.app / f"{NAME}.prev.mp4").read_bytes(), b"APP-VIDEO-WITH-FIXES")
        self.assertEqual((self.app / "shots.json").read_text(), '{"shots": [1]}')
        self.assertEqual((self.app / "shots.prev.json").read_text(), '{"shots": []}')
        self.assertEqual((self.app / "episode" / "set_s7.tsx").read_text(), "// S7 fixed again in chat\n")
        self.assertTrue((self.app / ".job.json").is_file())
        self.assertTrue((self.app / "shot-notes.json").is_file())
        self.assertFalse(list(self.app.glob(".sync-in.*")))
        self.assertEqual(json.loads((self.app / ".sync.json").read_text())["by"], "push")
        self.assertIn("checked (md5)", r.stdout)

        # pushing the same video again keeps the one previous video as it is
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("identical, not copied", r.stdout)
        self.assertEqual((self.app / f"{NAME}.prev.mp4").read_bytes(), b"APP-VIDEO-WITH-FIXES")

        # the owner writes a note on the app after the push: refused, the note is named
        (self.app / "shot-notes.json").write_text(notes(("S9", "n-new", False, "2099-01-01T00:00:00+00:00")))
        before = snapshot(self.app)
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("note S9 n-new: open", r.stderr)
        self.assertEqual(snapshot(self.app), before)

    def test_app_job_after_record_refused(self):
        self.assertEqual(self.run_cli("pull", NAME).returncode, 0)
        (self.app / "episode" / "set_s21.tsx").write_text("// a later app fix\n")
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("episode/set_s21.tsx  (changed in the app)", r.stderr)

    def test_pull_refuses_file_changed_on_both_sides(self):
        self.assertEqual(self.run_cli("pull", NAME).returncode, 0)
        (self.app / "episode" / "set_s21.tsx").write_text("// a later app fix\n")
        (self.film / "episode" / "set_s21.tsx").write_text("// my own edit in the project\n")
        r = self.run_cli("pull", NAME)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("episode/set_s21.tsx", r.stderr)
        self.assertIn("--force", r.stderr)
        self.assertEqual((self.film / "episode" / "set_s21.tsx").read_text(), "// my own edit in the project\n")
        r = self.run_cli("pull", NAME, "--force")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.film / "episode" / "set_s21.tsx").read_text(), "// a later app fix\n")
        self.assertIn("kept in .pulled/", r.stdout)

    def test_newer_project_master_is_not_pulled_over(self):
        self.assertEqual(self.run_cli("pull", NAME).returncode, 0)
        master = self.film / "out" / f"{NAME}-final.mp4"
        master.unlink()
        master.write_bytes(b"NEW-PROJECT-MASTER")              # rendered after the last sync (2026-12-15 case)
        r = self.run_cli("pull", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(master.read_bytes(), b"NEW-PROJECT-MASTER")
        r = self.run_cli("push", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.app / f"{NAME}.mp4").read_bytes(), b"NEW-PROJECT-MASTER")

    def test_project_only_change_is_not_pulled_over(self):
        self.assertEqual(self.run_cli("pull", NAME).returncode, 0)
        (self.film / "episode" / "set_s21.tsx").write_text("// project ahead\n")   # the 2026-12-15 episode.json case
        r = self.run_cli("pull", NAME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual((self.film / "episode" / "set_s21.tsx").read_text(), "// project ahead\n")

    def test_local_dir_store_and_md5_check(self):
        d = write_tree(self.base / "store" / NAME, app_code() | {f"{NAME}.mp4": b"APP"})
        st = appsync.find_store(NAME, str(d))
        self.assertEqual(st.where, "local")
        appsync.pull(self.film, st)
        r = appsync.push(self.film, st, video=str(self.film / "out" / f"{NAME}-final.mp4"))
        self.assertEqual(r["video"], "identical, not copied")
        (self.film / "episode" / "new.tsx").write_text("x")
        r = appsync.push(self.film, st)
        self.assertEqual(r["files"], ["episode/new.tsx"])
        self.assertEqual((d / "episode" / "new.tsx").read_text(), "x")

    def test_store_not_found(self):
        env = fake_wsl(self.base / "other", distros=("Ubuntu",))
        r = studio(self.base, env, "film", "push", NAME)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        r = self.run_cli("push", "no-such-film")
        self.assertEqual(r.returncode, 2)

    def test_excluded_paths(self):
        for rel in (".rm/a", ".job.json", "out/x.mp4", "episode/a.lock", "shot-notes/p.png", ".sync.json",
                    "episode/.cache/x", "x.prev.mp4"):
            self.assertFalse(appsync.synced(rel, "x"), rel)
        for rel in ("episode/set_a.tsx", "public/voice.wav", "shot-notes.json", "x.mp4", "shots.json"):
            self.assertTrue(appsync.synced(rel, "x"), rel)


if __name__ == "__main__":
    unittest.main()
