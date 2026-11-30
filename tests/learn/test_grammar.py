"""learn grammar (specs/043 T015): steps, direction, runs, angle, openers, last shot and pairs on a tiny set."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "style-learn"))
from sl import grammar  # noqa: E402


def row(i, t0, scale, place="kitchen", angle="eye", framing="two", scale_end=None, dur=2.0):
    return {"id": f"S{i:03d}", "t0": t0, "t1": t0 + dur, "scale": scale, "scale_end": scale_end or scale,
            "angle": angle, "cam_height": "high" if angle == "high" else "eye", "framing": framing, "place": place}


class Grammar(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="grammar."))
        self._env = os.environ.get("STUDIO_ROOT")
        os.environ["STUDIO_ROOT"] = str(self.root)
        p = self.root / "references" / "tiny" / "profile" / "v01"
        p.mkdir(parents=True)
        rows = [row(1, 0, "huge", angle="high", framing="crowd"), row(2, 2, "wide"), row(3, 4, "med"),
                row(4, 6, "med", angle="ots"), row(5, 8, "cu", framing="single"), row(6, 10, None),
                row(7, 12, "wide", place="hall"), row(8, 14, "med", place="hall", scale_end="wide", dur=6.0)]
        (p / "shots.json").write_text(json.dumps({"shots": rows}))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        if self._env is None:
            os.environ.pop("STUDIO_ROOT", None)
        else:
            os.environ["STUDIO_ROOT"] = self._env

    def test_measure(self):
        g = grammar.learn("tiny")
        # cuts with both labelled: huge>wide 1, wide>med 1, med>med 0, med>cu 1, wide>med 1 → 5 cuts
        self.assertEqual(g["cuts"], 5)
        self.assertEqual(g["step_share"], {"1": 0.8, "0": 0.2})
        self.assertEqual(g["direction_share"]["tighter"], 0.8)
        self.assertEqual(g["run_max"], 2)
        self.assertEqual(g["high_by_size"]["huge"], 1.0)
        self.assertEqual(g["open_share"], {"huge": 0.5, "wide": 0.5})
        self.assertEqual(g["end"]["pull_share"], 1.0)
        self.assertEqual(g["end"]["dur_over_median"], 3.0)
        e = g["pairs"]["med|eye|two>med|eye|ots"]
        self.assertEqual((e["n"], e["p"], e["evidence"]), (1, 1.0, ["v01:S003>v01:S004"]))
        self.assertEqual(g["step_evidence"]["0"], ["v01:S003>v01:S004"])

    def test_write_and_no_labels(self):
        st = self.root / "my-styles" / "sty"
        st.mkdir(parents=True)
        grammar.write(grammar.learn("tiny"), st)
        self.assertEqual(json.loads((st / "grammar.json").read_text())["source_set"], "tiny")
        (self.root / "references" / "empty" / "profile").mkdir(parents=True)
        with self.assertRaises(Exception):
            grammar.learn("empty")


if __name__ == "__main__":
    unittest.main()
