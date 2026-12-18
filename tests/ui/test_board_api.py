"""specs/045 US1 (T009): the Board panel's data, its notes through actions, "Send notes to Claude" and the approval
(local mode, API)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import REPO, Project, W, client

sys.path.insert(0, str(REPO / "tests" / "filmcheck"))
sys.path.insert(0, str(REPO / "tools"))
import test_camsuggest as ts  # noqa: E402


def board_film(root: Path, name: str) -> Path:
    """A What If AE film (S1, S3 After Effects, S2 Blender) with a Board still for every shot."""
    from filmcheck import board
    from PIL import Image
    plan = {k: dict(v) for k, v in ts.PLAN.items()}
    plan["S2"].update(engine="blender", set="gym")
    d = ts.make_film(root, name=name, plan=plan)
    (d / "ae" / "shots.jsx").write_text("CU.shot1 = function () {};\nCU.shot3 = function () {};\n")
    (d / "blender").mkdir()
    (d / "blender" / "S2.py").write_text("k.cam()\n")
    doc = json.loads((d / "film.json").read_text())
    doc["method"] = "whatif"
    (d / "film.json").write_text(json.dumps(doc))
    png = root / "frame.png"
    Image.new("RGB", (480, 270), (90, 120, 160)).save(png)
    mp4 = root / "m.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=blue:s=480x270:r=30:d=5",
                    "-pix_fmt", "yuv420p", str(mp4)], check=True)
    board.build(d, None, say=lambda x: None,
                ae_build=lambda d, shots: {"master": str(mp4), "marks": [[0, 3, "", "S1"], [3, 5, "", "S3"]]},
                blender_build=lambda d, doc, shots, frames: {"gpu": "OPTIX", "shots": {s: str(png) for s in shots}})
    return d


def check_all(d: Path, ok: bool = True):
    from filmcheck import board, boardcheck
    for s in ("S1", "S2", "S3"):
        for k in boardcheck.all_items():
            board.record(d, s, k, ok or k != "perspective", "" if ok or k != "perspective" else "walls lean", None)


class BoardApi(unittest.TestCase):
    def setUp(self):
        self.env = {k: os.environ.get(k) for k in ("STUDIO_DATA", "STUDIO_EDIT_NO_RUN")}
        os.environ.update(STUDIO_DATA=tempfile.mkdtemp(prefix="board data."), STUDIO_EDIT_NO_RUN="1")
        self.p = Project(ports="18870-18879")
        self.film = board_film(self.p.dir, "boardfilm")
        self.c = client()
        out = self.p.cli("job", "start", "--kind", "film", "--name", "boardfilm", "--film", "boardfilm")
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

    def act(self, op, args, base=None):
        from studio import actions
        r = self.c.post(f"/api/v1/jobs/{self.jid}/actions", headers=W,
                        json={"point": "board", "op": op, "args": args, "base": base})
        self.assertEqual(r.status_code, 202, r.text)
        self.assertTrue(actions.wait_idle(self.jid, 60))
        return self.c.get(f"/api/v1/jobs/{self.jid}/actions/{r.json()['id']}").json()

    def request(self):
        s = self.p.dir / "s.md"
        s.write_text("Board ready")
        out = self.p.cli("review", "request", self.jid, "--kind", "board", "--film", "boardfilm", "--summary", str(s))
        self.assertEqual(out.returncode, 0, out.stderr)
        return out.stdout.splitlines()[0]

    def test_block_and_files(self):
        v = self.steps()
        bb = v["board"]
        self.assertIn("Board", [s["name"] for s in v["steps"]])
        self.assertEqual([s["id"] for s in bb["shots"]], ["S1", "S2", "S3"])
        self.assertEqual({s["state"] for s in bb["shots"]}, {"unchecked"})
        self.assertGreaterEqual(len(bb["items"]), 11)
        self.assertEqual(sum(1 for i in bb["items"].values() if i["level"] == "block"), 6)
        st = bb["shots"][0]["still"]
        r = self.c.get(f"/api/v1/jobs/{self.jid}/files/{st}")
        self.assertEqual((r.status_code, r.headers["content-type"]), (200, "image/jpeg"))
        self.assertEqual(self.c.get(f"/api/v1/jobs/{self.jid}/files/board/checks.json").status_code, 404)

    def test_failing_item_shows(self):
        check_all(self.film, ok=False)
        bb = self.steps()["board"]
        self.assertEqual(bb["shots"][0]["state"], "failing")
        self.assertEqual(bb["shots"][0]["items"]["perspective"]["note"], "walls lean")
        self.assertTrue(bb["problems"])

    def test_notes_through_actions(self):
        base = self.steps()["board"]["notes_base"]
        a = self.act("board-note-add", {"shot": "S2", "x": 30, "y": 40, "text": "lamp needs a source"}, base)
        self.assertEqual(a["status"], "done", a)
        self.assertEqual(self.act("board-note-add", {"shot": "S2", "x": 1, "y": 1, "text": "x"}, base)["status"], "conflict")
        bb = self.steps()["board"]
        self.assertEqual(bb["shots"][1]["open_notes"], 1)
        self.assertEqual(bb["summary"], "1 Board note on: S2")
        nid = bb["notes"]["shots"]["S2"]["notes"][0]["id"]
        self.assertEqual(self.act("board-note-remove", {"note": nid}, bb["notes_base"])["status"], "done")
        self.assertEqual(self.steps()["board"]["shots"][1]["open_notes"], 0)
        self.assertEqual(self.c.post(f"/api/v1/jobs/{self.jid}/actions", headers=W,
                                     json={"point": "board", "op": "mix", "args": {}}).status_code, 422)

    def test_note_pictures(self):
        """specs/075: a picture pasted into a Board note: upload, note with images, served back; junk refused."""
        png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
        url = f"/api/v1/jobs/{self.jid}/board/notes/images"
        r = self.c.post(url, headers={"X-Studio": "1"}, files={"file": ("shot.png", png, "image/png")})
        self.assertEqual(r.status_code, 201, r.text)
        name = r.json()["file"]
        self.assertEqual(r.json()["path"], f"board/note-images/{name}")
        bad = self.c.post(url, headers={"X-Studio": "1"}, files={"file": ("x.png", b"not a picture", "image/png")})
        self.assertEqual(bad.status_code, 415, bad.text)
        self.assertEqual(self.c.post(url, files={"file": ("shot.png", png, "image/png")}).status_code, 403)   # no X-Studio
        base = self.steps()["board"]["notes_base"]
        a = self.act("board-note-add", {"shot": "S2", "x": 30, "y": 40, "text": "the flag points the wrong way", "images": [name]}, base)
        self.assertEqual(a["status"], "done", a)
        n = self.steps()["board"]["notes"]["shots"]["S2"]["notes"][0]
        self.assertEqual((n["text"], n["images"]), ("the flag points the wrong way", [name]))
        f = self.c.get(f"/api/v1/jobs/{self.jid}/files/board/note-images/{name}")
        self.assertEqual((f.status_code, f.headers["content-type"]), (200, "image/png"))
        a = self.act("board-note-add", {"shot": "S2", "x": 1, "y": 1, "text": "x", "images": ["img-000000000000.png"]},
                     self.steps()["board"]["notes_base"])
        self.assertEqual(a["status"], "invalid", a)

    def test_send_notes_then_approve(self):
        from filmcheck import board
        check_all(self.film)
        board.note_add(self.film, "S3", "hand hidden", 50, 50)
        rid = self.request()
        r = self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W, json={"value": "revise"})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(r.json()["note"], "1 Board note on: S3")
        lot = board.NOTES.load(self.film).get("lot")
        self.assertEqual(lot["job"], self.jid)
        board.note_reply(self.film, lot["notes"][0], "moved the hand to the near side", True)
        rid = self.request()                                   # back for review: the lot is over
        self.assertIsNone(board.NOTES.load(self.film).get("lot"))
        base = self.steps()["points"]["board"]["fingerprint"]
        r = self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W, json={"value": "approve", "base": base})
        self.assertEqual(r.status_code, 201, r.text)
        self.assertEqual(self.steps()["board"]["state"], "approved")

    def test_approve_refused_while_an_item_fails(self):
        check_all(self.film, ok=False)
        rid = self.request()
        base = self.steps()["points"]["board"]["fingerprint"]
        r = self.c.post(f"/api/v1/reviews/{rid}/decision", headers=W, json={"value": "approve", "base": base})
        self.assertEqual((r.status_code, r.json()["error"]["code"]), (422, "checks_not_passed"))


if __name__ == "__main__":
    unittest.main()
