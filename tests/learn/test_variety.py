"""learn variety (specs/064 T004): windows, shares, visits, skipped videos, too few videos, --write."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "style-learn"))
from sl import variety  # noqa: E402


def video(root, vid, sets, dur=2.0, words=None, label_only=False):
    p = root / "references" / "tiny" / "profile" / vid
    p.mkdir(parents=True)
    rows = []
    for i, s in enumerate(sets):
        r = {"id": f"S{i + 1:03d}", "t0": i * dur, "t1": (i + 1) * dur}
        if s is None:
            pass
        elif label_only:
            r["labels"] = {"a": {"place": s}}
        else:
            r["set"] = s
        rows.append(r)
    (p / "shots.json").write_text(json.dumps({"shots": rows}))
    if words is not None:
        (p / "words.json").write_text(json.dumps({"words": [{"word": w, "start": 0, "end": 0} for w in words]}))


class Variety(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="variety."))
        self._env = os.environ.get("STUDIO_ROOT")
        os.environ["STUDIO_ROOT"] = str(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        if self._env is None:
            os.environ.pop("STUDIO_ROOT", None)
        else:
            os.environ["STUDIO_ROOT"] = self._env

    def test_windows(self):
        self.assertEqual(variety.windows(100, 146), [(0.0, 100)])
        self.assertEqual(variety.windows(300, 146), [(0.0, 146), (146, 300)])       # 8 s tail joins
        self.assertEqual(variety.windows(400, 146), [(0.0, 146), (146, 292), (292, 400)])

    def test_window_stats(self):
        rows = [{"t0": 0, "t1": 5, "set": "a"}, {"t0": 5, "t1": 7, "set": "b"}, {"t0": 7, "t1": 10, "set": "a"},
                {"t0": 10, "t1": 11, "set": "c"}, {"t0": 11, "t1": 12, "set": "d"}]
        w = variety.window_stats(rows, 0, 12)
        self.assertEqual(w["sets"], 4)
        self.assertAlmostEqual(w["top"], 8 / 12, places=3)
        self.assertAlmostEqual(w["top3"], 11 / 12, places=3)
        self.assertEqual(w["max_visits"], 2)
        self.assertEqual(variety.window_stats(rows, 4, 6)["top"], 0.5)          # clipped to the window

    def test_learn_and_write(self):
        for v in ("v01", "v02", "v03"):
            video(self.root, v, ["a", "b", "a", "c"], words=["One.", "two", "three.", "four!"])
        video(self.root, "v04", ["a", None], words=[])
        video(self.root, "v05", ["k", "m", "k", "n"], label_only=True)        # labels.a.place stands in for set
        g = variety.learn("tiny")
        self.assertEqual(g["videos"], 4)
        self.assertTrue(any(s.startswith("v04") for s in g["skipped"]))
        self.assertEqual(g["stats"]["sets"]["median"], 3)
        self.assertEqual(g["stats"]["top"]["median"], 0.5)
        self.assertEqual(g["stats"]["sentences_per_change"]["median"], 1.0)
        self.assertEqual(g["stats"]["change_s"]["median"], 2.0)
        style = self.root / "my-styles" / "st"
        style.mkdir(parents=True)
        t = json.loads(variety.write(g, style).read_text())
        self.assertEqual(t["set_share_max"], 0.51)
        self.assertEqual(t["design_repeat_source"], "studio")
        self.assertEqual(t["evidence"]["videos"], 4)
        self.assertNotIn("words", json.dumps(t))
        self.assertTrue(any("most used set" in ln for ln in variety.lines(g)))

    def test_too_few(self):
        video(self.root, "v01", ["a", "b"])
        video(self.root, "v02", [None])
        with self.assertRaises(ValueError):
            variety.learn("tiny")


if __name__ == "__main__":
    unittest.main()
