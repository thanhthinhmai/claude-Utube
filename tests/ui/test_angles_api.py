"""specs/043 US4: the storyboard of the shot angles in the app (GET /jobs/{id}/angles and /angles-file/{path})."""
import os
import sys
import tempfile
import unittest

from helpers import REPO, Project, client

sys.path.insert(0, str(REPO / "tests" / "filmcheck"))
sys.path.insert(0, str(REPO / "tools"))
import anglesynth as syn  # noqa: E402

TWO = ["mom", "kid"]


class AnglesApi(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("STUDIO_DATA",)}
        os.environ.update(STUDIO_DATA=tempfile.mkdtemp(prefix="angles data."))
        self.p = Project(ports="18870-18879")
        self.c = client()

    def tearDown(self):
        self.p.close()
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def job(self, name):
        out = self.p.cli("job", "start", "--kind", "film", "--name", name, "--film", name)
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.splitlines()[0]

    def test_scenes_shots_and_cut_marks(self):
        syn.make(self.p.dir, "angfilm", [("S1", "wide", TWO), ("S2", "ots_kid", TWO), ("S3", "reverse", TWO),
                                         ("S4", "two", TWO)], style="sty")
        jid = self.job("angfilm")
        r = self.c.get(f"/api/v1/jobs/{jid}/angles")
        self.assertEqual(r.status_code, 200, r.text)
        v = r.json()
        self.assertFalse(v["map_missing"])
        self.assertEqual(len(v["scenes"]), 1)
        sc = v["scenes"][0]
        self.assertEqual([s["shot"] for s in sc["shots"]], ["S1", "S2", "S3", "S4"])
        self.assertTrue(any(s["bad_cut"] for s in sc["shots"]))       # the reverse crosses the line
        for rel in (sc["map"], sc["board"]):
            f = self.c.get(f"/api/v1/jobs/{jid}/angles-file/{rel}")
            self.assertEqual(f.status_code, 200, rel)
            self.assertGreater(len(f.content), 1000)

    def test_refuses_paths_outside(self):
        d = syn.make(self.p.dir, "angout", [("S1", "wide", TWO), ("S2", "two", TWO)], style="sty")
        (d / "secret.txt").write_text("no")
        jid = self.job("angout")
        for bad in ("film.json", "blocking.json", "angles/../film.json", "camera/options.json", "secret.txt",
                    "angles/none.png"):
            self.assertEqual(self.c.get(f"/api/v1/jobs/{jid}/angles-file/{bad}").status_code, 404, bad)

    def test_film_without_blocking(self):
        d = syn.make(self.p.dir, "angold", [("S1", "wide", TWO), ("S2", "two", TWO)], style="sty")
        (d / "blocking.json").unlink()
        jid = self.job("angold")
        r = self.c.get(f"/api/v1/jobs/{jid}/angles")
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json(), {"scenes": [], "map_missing": True})


if __name__ == "__main__":
    unittest.main()
