"""specs/045 US2 (T030): the new camera block — run-in, follow, float, hits, source — is checked in film.json, a What If
film's options carry the user rule (run-in + float 0.25), `camera float|hit` change the chosen block, hits need a cue
of the sound plan, and a move that would show the picture's edge is caught in Python before any build."""
import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ae import film as filmdoc  # noqa: E402
from filmcheck import camsuggest  # noqa: E402
import test_camsuggest as ts  # noqa: E402
from test_board import whatif  # noqa: E402

BASE = {"size": "med", "move": "run-in", "start": {"scale": 1.2, "cx": 50.0, "cy": 50.0}, "zoom_pct": 6.0,
        "rate_pct_s": 2.0, "drift_px": [0.0, 0.0], "float": {"amp": 0.25}}


class Check(unittest.TestCase):
    def ok(self, **kw):
        filmdoc._check_camera("S1", dict(BASE, **kw))

    def bad(self, text, **kw):
        with self.assertRaises(filmdoc.FilmError) as c:
            filmdoc._check_camera("S1", dict(BASE, **kw))
        self.assertIn(text, c.exception.message)

    def test_fields(self):
        self.ok()
        self.ok(move="follow", lag=0.2, path=[{"t": 0, "cx": 40, "cy": 50, "scale": 1.2},
                                             {"t": 1, "cx": 50, "cy": 50, "scale": 1.25},
                                             {"t": 2, "cx": 60, "cy": 50, "scale": 1.3}])
        self.ok(float=False, hits=[{"cue": "c01", "kind": "shake", "amp": 0.5, "decay": 0.3}])
        self.bad("runin_p", runin_p=0.5)                         # frame 0 slower than 80 % of the mean
        self.bad("at least 3 points", move="follow", path=[{"t": 0, "cx": 40, "cy": 50, "scale": 1.2}])
        self.bad("lag", move="follow", lag=0.8, path=[{"t": i, "cx": 50, "cy": 50, "scale": 1.2} for i in range(3)])
        self.bad("rise from 0", move="follow", path=[{"t": t, "cx": 50, "cy": 50, "scale": 1.2} for t in (0, 2, 1)])
        self.bad("float", float={"amp": 1.5})
        self.bad("shake|flash", hits=[{"cue": "c01", "kind": "zoom"}])
        self.bad("evidence frames", source="evidence")
        self.ok(source="evidence", evidence=["v01_S003_a.jpg"])
        self.bad("move must be", move="orbit")


class Film(ts.Base):
    def setUp(self):
        super().setUp()
        self.d = ts.make_film(self.root, plan={k: dict(v) for k, v in ts.PLAN.items()})

    def sound(self, ids=("c01",)):
        (self.d / "sound").mkdir(exist_ok=True)
        (self.d / "sound" / "plan.json").write_text(json.dumps(
            {"cues": [{"id": i, "shot": "S1", "anchor": {"edge": "start"}} for i in ids], "silences": []}))

    def test_whatif_options_carry_the_user_rule(self):
        o = camsuggest.suggest(self.d)
        self.assertFalse(any(x.get("float") for r in o["shots"].values() for x in r["options"]))   # old film: as before
        whatif(self.d)
        o = camsuggest.suggest(self.d)
        opts = [x for r in o["shots"].values() for x in r["options"]]
        self.assertTrue(all(x["float"] == {"amp": 0.25} for x in opts))
        self.assertNotIn("push", [x["move"] for x in opts])
        self.assertIn("run-in", [x["move"] for x in opts])
        self.assertTrue(all(x["source"] in ("evidence", "user-rule") for x in opts))
        r = camsuggest.choose(self.d, "S1", 1)
        self.assertEqual(r["camera"]["float"], {"amp": 0.25})
        filmdoc.load(self.d)                                      # film.json still valid

    def test_old_block_unchanged(self):
        camsuggest.suggest(self.d)
        r = camsuggest.choose(self.d, "S1", 1)
        self.assertEqual(set(r["camera"]), set(camsuggest.CAM_KEYS))

    def test_float_and_hit_commands(self):
        whatif(self.d)
        camsuggest.suggest(self.d)
        camsuggest.choose(self.d, "S1", 1)
        r = camsuggest.set_float(self.d, "S1", 0.4)
        self.assertEqual(r["camera"]["float"], {"amp": 0.4})
        self.assertEqual(camsuggest.load(self.d)["shots"]["S1"]["options"][0]["float"], {"amp": 0.4})
        with self.assertRaises(camsuggest.CameraError):           # no sound plan: no such cue
            camsuggest.set_hit(self.d, "S1", "c01", "shake")
        self.sound()
        r = camsuggest.set_hit(self.d, "S1", "c01", "shake", amp=0.8)
        self.assertEqual(r["camera"]["hits"], [{"cue": "c01", "kind": "shake", "amp": 0.8, "decay": 0.25}])
        self.assertEqual(r["problems"], [])
        r = camsuggest.set_hit(self.d, "S1", "c01", None)
        self.assertNotIn("hits", r["camera"])
        r = camsuggest.set_float(self.d, "S1", None)
        self.assertIs(r["camera"]["float"], False)
        with self.assertRaises(camsuggest.CameraError):
            camsuggest.set_float(self.d, "S1", 3)                 # refused by the film.json check
        with self.assertRaises(camsuggest.CameraError):
            camsuggest.set_float(self.d, "S2", 0.2)               # no chosen camera yet

    def test_validate_hits_need_a_cue(self):
        self.sound(("c01",))
        why = camsuggest.validate(self.d, "S1", dict(BASE, hits=[{"cue": "c09", "kind": "flash"}]))
        self.assertIn("c09 is not in sound/plan.json", why[0])
        self.assertEqual(camsuggest.validate(self.d, "S1", dict(BASE, hits=[{"cue": "c01", "kind": "flash"}])), [])

    def test_exposed_before_the_build(self):
        tight = dict(BASE, start={"scale": 1.0, "cx": 50.0, "cy": 50.0}, move="static", zoom_pct=0.0)
        ex = camsuggest.exposed(tight, 3.0)
        self.assertGreater(ex["frames"], 0)
        self.assertIn("lower float.amp", ex["fix"])
        self.assertEqual(camsuggest.exposed(dict(tight, start={"scale": 1.02, "cx": 50.0, "cy": 50.0}), 3.0), {})

    def test_cli(self):
        whatif(self.d)
        camsuggest.suggest(self.d)
        camsuggest.choose(self.d, "S1", 1)
        r = self.cli("camera", "float", self.d.name, "S1", "0.3")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("float 0.3", r.stdout)
        r = self.cli("camera", "float", self.d.name, "S1", "lots")
        self.assertEqual(r.returncode, 2)
        self.sound()
        r = self.cli("camera", "hit", self.d.name, "S1", "c01", "flash", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["camera"]["hits"], [{"cue": "c01", "kind": "flash"}])


if __name__ == "__main__":
    unittest.main()
