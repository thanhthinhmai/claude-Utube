"""Set variety of long What If films (specs/064): qc plan rules per window, exceptions, the script's anchors."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from filmcheck import rmfilm, tiers, variety  # noqa: E402

LIM = {"window_s": 146, "min_film_s": 60, "set_share_max": 0.21, "set_top3_max": 0.47, "sets_min": 12,
       "design_repeat_max": 3, "anchor_every": 2, "anchor_gap_max": 3}


def shots_of(sets, designs=None, dur=2.0):
    out = []
    for i, s in enumerate(sets):
        r = {"id": f"S{i + 1}", "t0": i * dur, "t1": (i + 1) * dur, "set": s, "set_named": True}
        if designs and designs[i]:
            r["design"] = designs[i]
        out.append(r)
    return out


class Variety(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "films" / "f"
        self.d.mkdir(parents=True)
        (self.d / "film.json").write_text(json.dumps({"engine": "remotion", "method": "whatif", "template": "st"}))
        self._env = os.environ.get("STUDIO_ROOT")
        os.environ["STUDIO_ROOT"] = self.tmp.name
        st = Path(self.tmp.name) / "my-styles" / "st"
        st.mkdir(parents=True)
        (st / "variety.json").write_text(json.dumps(LIM))

    def tearDown(self):
        self.tmp.cleanup()
        if self._env is None:
            os.environ.pop("STUDIO_ROOT", None)
        else:
            os.environ["STUDIO_ROOT"] = self._env

    def run_rules(self, shots, exc=()):
        iss, m = variety.rules(self.d, shots, shots[-1]["t1"], exc)
        return iss, m

    def test_thresholds_from_style_then_default(self):
        self.assertEqual(variety.thresholds(self.d)["source"], "my-styles/st/variety.json")
        (self.d / "film.json").write_text(json.dumps({"engine": "remotion", "method": "whatif"}))
        t = variety.thresholds(self.d)
        self.assertEqual(t["source"], "tools/remotion/variety.json")
        self.assertEqual(t["evidence"]["set"], "whatif-long")

    def test_windows(self):
        self.assertEqual(variety.windows(100, 146), [(0.0, 100)])
        self.assertEqual(variety.windows(300, 146), [(0.0, 146), (146, 300)])

    def test_varied_plan_passes(self):
        sets = [f"p{i % 16}" for i in range(40)]                          # 16 sets in turn, 80 s
        iss, m = self.run_rules(shots_of(sets, [f"d{i}" for i in range(40)]))
        self.assertEqual([i for i in iss if i["severity"] == "block"], [])
        self.assertEqual(m["variety"]["windows"][0]["sets"], 16)

    def test_repeated_sets_block(self):
        sets = ["lab"] * 10 + ["office"] * 10 + ["street"] * 10 + [f"p{i}" for i in range(12)]
        iss, _ = self.run_rules(shots_of(sets))
        rules = {i["rule"]: i for i in iss}
        self.assertIn("set_share", rules)
        self.assertIn("set_top3", rules)
        self.assertEqual(rules["set_share"]["ref"], "S1")
        self.assertIn("'lab'", rules["set_share"]["text"])
        self.assertNotIn("set_count", rules)
        iss, _ = self.run_rules(shots_of([f"p{i % 5}" for i in range(40)]))
        self.assertIn("set_count", {i["rule"] for i in iss})

    def test_design_repeat_and_exception(self):
        sets = [f"p{i % 16}" for i in range(40)]
        designs = [None] * 40
        for k in (2, 7, 12, 17, 22):
            designs[k] = "cu:phone"
        iss, _ = self.run_rules(shots_of(sets, designs))
        rep = [i for i in iss if i["rule"] == "design_repeat"]
        self.assertEqual(len(rep), 1)
        self.assertEqual(rep[0]["measure"], 5)
        self.assertEqual(rep[0]["ref"], "S18")                            # the first shot over the limit
        exc = [{"shot": "S3", "rule": "design_repeat", "reason": "x"}, {"shot": "S8", "rule": "design_repeat", "reason": "x"}]
        iss, _ = self.run_rules(shots_of(sets, designs), exc)
        self.assertNotIn("design_repeat", {i["rule"] for i in iss})
        self.assertIn("design_missing", {i["rule"] for i in iss})       # 35 of 40 shots have no design

    def test_short_film_skipped(self):
        iss, m = self.run_rules(shots_of(["lab"] * 20))                  # 40 s
        self.assertEqual((iss, m), ([], {}))

    def test_set_missing_warns(self):
        sh = shots_of([f"p{i % 16}" for i in range(40)], [f"d{i}" for i in range(40)])
        for s in sh[:3]:
            s.pop("set_named")
        iss, _ = self.run_rules(sh)
        miss = [i for i in iss if i["rule"] == "set_missing"]
        self.assertEqual((miss[0]["severity"], miss[0]["measure"]), ("warn", 3))

    def test_exception_is_the_users_only(self):
        self.assertIn("set_share", tiers.EXCEPTABLE)
        os.environ["STUDIO_JOB"] = "j1"
        try:
            with self.assertRaises(tiers.TierError):
                tiers.add_exception(self.d, "S1", "design_repeat", "because")
        finally:
            os.environ.pop("STUDIO_JOB", None)

    def test_rmfilm_reads_set_and_design_from_episode(self):
        ep = self.d / "episode"
        ep.mkdir()
        (ep / "timeline.json").write_text(json.dumps({"fps": 30, "total": 60, "shots": [{"id": "S1", "size": "wide"},
                                                      {"id": "S2", "size": "close-up"}],
                                                      "segments": [{"shot": "S1", "a": 0, "b": 30}, {"shot": "S2", "a": 30, "b": 60}]}))
        (ep / "episode.json").write_text(json.dumps({"shots": [{"id": "S1", "set": "kitchen", "design": "wide:kitchen"}]}))
        got = rmfilm.shots(self.d)
        self.assertEqual(got[0], {"id": "S1", "t0": 0.0, "t1": 1.0, "set": "kitchen", "set_named": True,
                                  "design": "wide:kitchen"})
        self.assertEqual(got[1], {"id": "S2", "t0": 1.0, "t1": 2.0, "set": "close-up"})


class Anchors(unittest.TestCase):
    TEXT = "One at the lab. Two. Three. Four. Five. Six in the kitchen."

    def test_none_listed(self):
        w = variety.anchors([{"beat": "1", "text": self.TEXT}])
        self.assertEqual([x["rule"] for x in w], ["script_anchors"])
        self.assertIn("no paragraph", w[0]["text"])

    def test_too_few_and_gap(self):
        w = variety.anchors([{"beat": "1", "text": self.TEXT, "at": ["the lab", "the kitchen"]}], LIM)
        texts = [x["text"] for x in w]
        self.assertTrue(any("2 new anchor(s) for 6 sentences" in t for t in texts))
        self.assertTrue(any("4 sentences in a row" in t for t in texts))

    def test_enough(self):
        w = variety.anchors([{"beat": "1", "text": self.TEXT, "at": ["the lab", "Three", "Five", "kitchen"]}], LIM)
        self.assertEqual(w, [])

    def test_missing_anchor(self):
        w = variety.anchors([{"beat": "1", "text": self.TEXT, "at": ["the lab", "the moon", "Three", "Five", "kitchen"]}], LIM)
        self.assertEqual([x["rule"] for x in w], ["script_anchor_missing"])

    def test_script_check_only_for_whatif(self):
        from filmcheck import script
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "episode").mkdir()
            (d / "episode" / "episode.json").write_text(json.dumps({"script": [{"beat": "1", "text": self.TEXT}]}))
            (d / "film.json").write_text(json.dumps({"engine": "remotion"}))
            self.assertEqual(script.anchor_warnings(d, 120), [])
            (d / "film.json").write_text(json.dumps({"engine": "remotion", "method": "whatif"}))
            self.assertEqual(len(script.anchor_warnings(d, 120)), 1)
            self.assertEqual(script.anchor_warnings(d, 30), [])


if __name__ == "__main__":
    unittest.main()
