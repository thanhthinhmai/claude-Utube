"""specs/076 wave 2 (T040): the Actions step of a Remotion film on the workflow v2: suggestions from what shots use,
declared actions, flipbooks, approve per action, a changed helper asks again, the gate and the Board's waiting shots."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import points, rmactions, workflow  # noqa: E402
from test_rmcamera import v2_film  # noqa: E402

quiet = lambda *_: None  # noqa: E731
FLICK = """export const flick = (t: number) => Math.sin(t) * 10;
export const sitDown = (t: number) => t * 2;
"""
SHOTS = """import React from 'react';
import { flick, sitDown } from './acts';
export const S1: React.FC<{t: number}> = ({ t }) => <g transform={`rotate(${flick(t)})`} />;
export const S2: React.FC<{t: number}> = ({ t }) => <g x={sitDown(t)} />;
export const S3: React.FC<{t: number}> = ({ t }) => <g transform={`rotate(${flick(t)})`}><circle /></g>;
export const S4: React.FC<{t: number}> = ({ t }) => <circle r={t} />;
"""


def act_film(root: Path, declare: bool = True) -> Path:
    d = v2_film(root)
    (d / "episode" / "acts.ts").write_text(FLICK)
    (d / "episode" / "shots.tsx").write_text(SHOTS)
    if declare:
        (d / "episode" / "actions.json").write_text(json.dumps({"actions": {
            "coin-flip": {"label": "tung xu", "sample": "S3", "shots": ["S1", "S3"], "how": ["flick"]}}}))
    return d


def fake_draw(d, rows, tmp):
    from PIL import Image
    for k, _t in rows:
        Image.new("RGB", (64, 36), (90, 90, 90)).save(Path(tmp) / f"{k}.jpg")


class Actions(unittest.TestCase):
    def test_suggest_finds_shared_helper(self):
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t), declare=False)
            rows = {r["use"]: r["shots"] for r in rmactions.suggest(d)}
            self.assertEqual(rows.get("flick"), ["S1", "S3"])
            self.assertNotIn("sitDown", rows)            # one shot only: not an action

    def test_build_approve_and_change_asks_again(self):
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            self.assertEqual(rmactions.check(d), [])
            self.assertEqual(points.state(d, "actions"), "not_reached")
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            self.assertTrue((d / "actions" / "coin-flip.jpg").is_file())
            self.assertEqual(rmactions.state(d, "coin-flip"), "ready")
            self.assertTrue(rmactions.gate(d))
            self.assertEqual(rmactions.unapproved_shots(d, ["S1", "S2", "S3"]), {"S1": ["coin-flip"], "S3": ["coin-flip"]})
            code, why = rmactions.approve(d, "coin-flip")
            self.assertEqual((code, why), (0, []))
            self.assertEqual(points.state(d, "actions"), "approved")
            self.assertEqual(rmactions.gate(d), [])
            self.assertEqual(rmactions.unapproved_shots(d, ["S1", "S3"]), {})
            # an unrelated shot changes: still approved
            (d / "episode" / "shots.tsx").write_text(SHOTS.replace("<circle r={t} />", "<circle r={t * 2} />"))
            self.assertEqual(rmactions.state(d, "coin-flip"), "approved")
            # specs/081: a Board fix to the sample shot (S3 gets another prop) keeps the action approved
            (d / "episode" / "shots.tsx").write_text(SHOTS.replace("<circle /></g>", "<circle /><rect /></g>"))
            self.assertEqual(rmactions.state(d, "coin-flip"), "approved")
            # how the action is done changes: asked again (FR-021)
            (d / "episode" / "acts.ts").write_text(FLICK.replace("* 10", "* 12"))
            self.assertEqual(rmactions.state(d, "coin-flip"), "stale")

    def test_bad_declaration(self):
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            p = d / "episode" / "actions.json"
            ep = json.loads(p.read_text())
            ep["actions"]["Bad Name"] = {"label": "", "sample": "S9", "shots": ["S9"], "how": ["nothing"]}
            p.write_text(json.dumps(ep))
            why = " ".join(rmactions.check(d))
            for w in ("lowercase", "no label", "2 shots"):
                self.assertIn(w, why)

    def test_declaring_keeps_voice_and_shots(self):
        from filmcheck import tiers
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t), declare=False)
            before = tiers.fingerprint(d, "voice"), tiers.fingerprint(d)
            act_film_declare = json.dumps({"actions": {"x": {"label": "x", "sample": "S1", "shots": ["S1", "S3"], "how": ["flick"]}}})
            (d / "episode" / "actions.json").write_text(act_film_declare)
            tiers._FP_CACHE.clear()
            self.assertEqual((tiers.fingerprint(d, "voice"), tiers.fingerprint(d)), before)

    def test_notes_block_approve(self):
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.note_add(d, "coin-flip", "the coin spins too slow", 40, 50, frame=2)
            code, why = rmactions.approve(d, "coin-flip")
            self.assertEqual(code, 1)
            self.assertIn("open notes", " ".join(why))

    def test_round_approve_takes_the_others_sent(self):           # reviews._round: one approved, the rest follow
        sys.path.insert(0, str(ROOT / "tools" / "studio"))
        from studio import reviews
        from studio.store import StudioError
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            p = d / "episode" / "actions.json"
            doc = json.loads(p.read_text())
            doc["actions"]["sit"] = {"label": "ngồi", "sample": "S2", "shots": ["S2", "S4"], "how": ["sitDown"]}
            doc["actions"]["walk"] = {"label": "đi", "sample": "S4", "shots": ["S1", "S4"], "how": ["flick"]}
            p.write_text(json.dumps(doc))
            rmactions.build(d, ["coin-flip", "sit"], draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.send(d, ["coin-flip", "sit"])
            rmactions.approve(d, "coin-flip")
            rmactions.note_add(d, "sit", "slower", 10, 10, frame=1)
            with self.assertRaises(StudioError) as e:                  # an open note keeps the round open
                reviews._round(d, rmactions, "action")
            self.assertIn("sit", str(e.exception.message))
            for _, n in rmactions.NOTES.all_notes(rmactions.NOTES.load(d)):
                rmactions.note_remove(d, n["id"])
            self.assertEqual(reviews._round(d, rmactions, "action"), ["sit"])
            self.assertEqual(rmactions.state(d, "walk"), "not_reached")  # a later round is left alone

    def test_round_approve_all_at_once(self):                     # nothing approved one by one before
        sys.path.insert(0, str(ROOT / "tools" / "studio"))
        from studio import reviews
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.send(d)
            self.assertEqual(reviews._round(d, rmactions, "action"), ["coin-flip"])
            self.assertEqual(rmactions.state(d, "coin-flip"), "approved")

    def test_resent_after_a_change_can_be_approved(self):         # coin-flip 2026-12-20: stuck as "stale"
        sys.path.insert(0, str(ROOT / "tools" / "studio"))
        from studio import reviews
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.send(d)
            self.assertEqual(reviews._round(d, rmactions, "action"), ["coin-flip"])
            p = d / "episode" / "actions.json"                            # Claude changes how it is done
            a = json.loads(p.read_text())
            a["actions"]["coin-flip"]["label"] = "tung xu nhanh"
            p.write_text(json.dumps(a))
            self.assertEqual(rmactions.state(d, "coin-flip"), "stale")
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.send(d)
            self.assertEqual(rmactions.state(d, "coin-flip"), "waiting")
            self.assertEqual(reviews._round(d, rmactions, "action"), ["coin-flip"])
            self.assertEqual(rmactions.state(d, "coin-flip"), "approved")

    def test_approvals_and_rounds_from_before_081_hold(self):     # the fingerprint with the sample shot's code
        from filmcheck import report
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            old = rmactions.fingerprint(d, "coin-flip", legacy=True)
            self.assertNotEqual(old, rmactions.fingerprint(d, "coin-flip"))
            rmactions.send(d)
            rp = d / rmactions.ROUNDS
            r = json.loads(rp.read_text()); r["coin-flip"]["sent_fp"] = old; rp.write_text(json.dumps(r))
            self.assertEqual(rmactions.state(d, "coin-flip"), "waiting")          # a round sent before 081
            rmactions.approve(d, "coin-flip")
            report.update(d, lambda x: x["reviews"]["approved"][rmactions.KEY.format("coin-flip")]
                          .__setitem__("fingerprint", old))
            self.assertEqual(rmactions.state(d, "coin-flip"), "approved")         # an approval made before 081

    def test_reviewer_pins_and_approves_actions(self):            # specs/077
        sys.path.insert(0, str(ROOT / "tools" / "studio"))
        sys.path.insert(0, str(ROOT / "tools" / "runner"))
        import reviewer
        from filmcheck import reviewerset
        from studio import reviews
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            rmactions.build(d, draw=fake_draw, clip=lambda *_: False, say=quiet)
            rmactions.send(d)
            self.assertTrue(reviewer.pin(d, "actions", {"target": "coin-flip", "text": "The hand floats above the coin"}))
            self.assertFalse(reviewer.pin(d, "actions", {"target": "nope", "text": "x"}))
            n = [n for _, n in rmactions.NOTES.all_notes(rmactions.NOTES.load(d))]
            self.assertEqual([(x["by"], x["text"]) for x in n], [("reviewer", "Reviewer: The hand floats above the coin")])
            for _, x in rmactions.NOTES.all_notes(rmactions.NOTES.load(d)):
                rmactions.note_remove(d, x["id"])
            self.assertEqual(reviews._round(d, rmactions, "action", "reviewer", "reviewer"), ["coin-flip"])
            self.assertEqual(reviewerset.undo(d, "actions"), ["actions@coin-flip"])
            self.assertNotEqual(rmactions.state(d, "coin-flip"), "approved")

    def test_v2_step_is_built(self):
        with tempfile.TemporaryDirectory() as t:
            d = act_film(Path(t))
            self.assertIn("actions", points.load(d)["on"])
            st = {s["id"]: s["state"] for s in workflow.steps(d)}
            self.assertNotEqual(st["actions"], "soon")


if __name__ == "__main__":
    unittest.main()
