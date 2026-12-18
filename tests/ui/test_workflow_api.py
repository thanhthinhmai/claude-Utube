"""specs/076 (T018, T028): a Remotion film on the full workflow on the app: the step bar, the Design and Video panels,
their notes and per-item approvals through actions, note pictures, "Send notes to Claude" (local mode, API)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import REPO, Project, W, client

sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "remotion"))
sys.path.insert(0, str(REPO / "tests" / "remotion"))
import test_design as td  # noqa: E402

FILM = "board-fake"


class WorkflowApi(unittest.TestCase):
    def setUp(self):
        from filmcheck import design
        self.env = {k: os.environ.get(k) for k in ("STUDIO_DATA", "STUDIO_EDIT_NO_RUN")}
        os.environ.update(STUDIO_DATA=tempfile.mkdtemp(prefix="wf data."), STUDIO_EDIT_NO_RUN="1")
        self.p = Project(ports="18880-18889")
        self.film = td.wf_film(self.p.dir)
        design.build(self.film, say=lambda *_: None, draw=td.drawer())
        self.c = client()
        out = self.p.cli("job", "start", "--kind", "film", "--name", FILM, "--film", FILM)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.jid = out.stdout.splitlines()[0]

    def tearDown(self):
        self.p.close()
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def steps(self):
        r = self.c.get(f"/api/v1/jobs/{self.jid}/steps")
        self.assertEqual(r.status_code, 200, r.text)
        return r.json()

    def act(self, point, op, args, base=None):
        from studio import actions
        r = self.c.post(f"/api/v1/jobs/{self.jid}/actions", headers=W,
                        json={"point": point, "op": op, "args": args, "base": base})
        self.assertEqual(r.status_code, 202, r.text)
        self.assertTrue(actions.wait_idle(self.jid, 60))
        return self.c.get(f"/api/v1/jobs/{self.jid}/actions/{r.json()['id']}").json()

    def test_blocks_and_files(self):
        v = self.steps()
        self.assertEqual([s["id"] for s in v["workflow"]["steps"]][:3], ["script", "voice", "design"])
        db = v["design"]
        self.assertEqual(set(db["groups"]), {"cast", "sets", "props"})
        sh = db["groups"]["sets"]["sheets"][0]
        r = self.c.get(f"/api/v1/jobs/{self.jid}/files/{sh['small']}")
        self.assertEqual((r.status_code, r.headers["content-type"]), (200, "image/jpeg"))
        self.assertEqual(self.c.get(f"/api/v1/jobs/{self.jid}/files/{sh['png']}").status_code, 200)
        self.assertEqual(self.c.get(f"/api/v1/jobs/{self.jid}/files/design/design.json").status_code, 404)
        self.assertEqual(v["video"]["parts"], [])          # no board.parts yet: no part to show
        done = self.c.get(f"/api/v1/jobs/{self.jid}/done").json()
        self.assertIn("design", done["sections"])
        self.assertIn("design", [s["key"] for s in done["steps"]])

    def test_old_film_has_no_blocks(self):
        p = self.film / "film.json"
        doc = json.loads(p.read_text())
        doc.pop("workflow")
        p.write_text(json.dumps(doc))
        v = self.steps()
        self.assertIsNone(v["workflow"])
        self.assertIsNone(v["design"])
        self.assertIsNone(v["video"])
        self.assertNotIn("design", self.c.get(f"/api/v1/jobs/{self.jid}/done").json()["sections"])

    def test_notes_pictures_and_group_approval(self):
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        r = self.c.post(f"/api/v1/jobs/{self.jid}/design/notes/images", headers={"X-Studio": "1"},
                        files={"file": ("s.png", png, "image/png")})
        self.assertEqual(r.status_code, 201, r.text)
        name = r.json()["file"]
        self.assertEqual(r.json()["path"], f"design/note-images/{name}")
        self.assertEqual(self.c.post(f"/api/v1/jobs/{self.jid}/shots/notes/images", headers={"X-Studio": "1"},
                                     files={"file": ("s.png", png, "image/png")}).status_code, 404)
        db = self.steps()["design"]
        a = self.act("design", "design-note-add", {"sheet": "D2", "x": 30, "y": 40, "text": "the bed floats", "images": [name]},
                     db["notes_base"])
        self.assertEqual(a["status"], "done", a)
        db = self.steps()["design"]
        self.assertEqual(db["summary"], "1 Design note on: D2")
        n = db["notes"]["sheets"]["D2"]["notes"][0]
        self.assertEqual((n["text"], n["images"]), ("the bed floats", [name]))
        a = self.act("design", "design-approve", {"group": "props", "group_base": db["groups"]["props"]["fingerprint"]},
                     db["notes_base"])
        self.assertEqual(a["status"], "done", a)
        self.assertEqual(self.steps()["design"]["groups"]["props"]["state"], "approved")
        a = self.act("design", "design-approve", {"group": "sets", "group_base": db["groups"]["sets"]["fingerprint"]},
                     self.steps()["design"]["notes_base"])
        self.assertFalse((a.get("result") or {}).get("ok", a["status"] != "done"), a)   # an open note on D2 keeps Sets back
        self.assertNotEqual(self.steps()["design"]["groups"]["sets"]["state"], "approved")

    def test_send_notes_to_claude(self):
        db = self.steps()["design"]
        self.assertEqual(self.act("design", "design-note-add", {"sheet": "D1", "x": 5, "y": 5, "text": "older"},
                                  db["notes_base"])["status"], "done")
        s = self.p.dir / "s.md"
        s.write_text("Design ready")
        out = self.p.cli("review", "request", self.jid, "--kind", "design", "--film", FILM, "--summary", str(s))
        self.assertEqual(out.returncode, 0, out.stderr)
        rid = out.stdout.splitlines()[0]
        r = self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W, json={"value": "revise", "note": ""})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["note"], "1 Design note on: D1")


if __name__ == "__main__":
    unittest.main()
