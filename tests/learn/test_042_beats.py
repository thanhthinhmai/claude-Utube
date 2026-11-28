"""specs/042 US4 (T015): beats from the whole transcript, aligned to shots, structure only."""
import json
import os
import unittest

from helpers import REPO, Project
from sl import beats, refset, timesummary

FAKE = REPO / "tests/online/fake_claude"
SENT = "the secret banana ladder speaks"


def make(p: Project):
    d = p.dir / "references" / "demo"
    prof = d / "profile" / "v01"
    prof.mkdir(parents=True)
    (d / "videos").mkdir()
    data = refset.new_set("demo", "files", [])
    data["videos"] = [{"id": "v01", "file": "v01.mp4", "state": "measured", "fps": 30.0, "duration": 100.0}]
    refset.save("demo", data)
    words = [{"word": SENT.split()[k % 5], "start": t * 0.5, "end": t * 0.5 + 0.4} for k, t in enumerate(range(190))]
    (prof / "words.json").write_text(json.dumps({"language": "en", "words": words}))
    shots = [{"id": f"S{k + 1:03d}", "t0": k * 5.0, "t1": k * 5.0 + 5} for k in range(20)]
    (prof / "shots.json").write_text(json.dumps({"video": "v01", "shots": shots}))
    return d


class Beats(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        self.old = {k: os.environ.get(k) for k in ("STUDIO_CLAUDE_BIN", "FAKE_BEATS_MODE")}
        os.environ["STUDIO_CLAUDE_BIN"] = str(FAKE)

    def tearDown(self):
        for k, v in self.old.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.p.close()

    def test_beats_cover_and_align(self):
        d = make(self.p)
        items = beats.beats_set("demo", log=lambda *_: None)
        det = items[0]["detail"]
        self.assertEqual(det[0]["t0"], 0.0)
        self.assertEqual(det[-1]["t1"], 100.0)
        for a, b in zip(det, det[1:]):
            self.assertEqual(a["t1"], b["t0"])                                  # no gaps
        ids = [s for b in det for s in b["shots"]]
        self.assertEqual(ids, [f"S{k + 1:03d}" for k in range(20)])             # every shot in one beat
        self.assertEqual([b["kind"] for b in det].count("escalation"), 2)
        self.assertGreater(det[0]["wpm"], 0)
        self.assertEqual(timesummary.check_beats("demo"), [])
        text = (d / "profile" / "beats.json").read_text()
        self.assertNotIn("banana", text)                                        # structure only
        s = beats.beats_summary(items)
        self.assertEqual(s["escalation"]["beats"], 2)
        self.assertEqual(beats.beats_set("demo", log=lambda *_: None)[0]["model"], items[0]["model"])   # resume

    def test_bad_answer(self):
        make(self.p)
        os.environ["FAKE_BEATS_MODE"] = "bad"
        with self.assertRaises(beats.BeatError):
            beats.beats_set("demo", log=lambda *_: None)

    def test_valid(self):
        self.assertIsNone(beats.valid({"beats": [{"kind": "hook", "t0": 0}, {"kind": "hook", "t0": 5}]}, 10))
        self.assertEqual(beats.valid({"beats": [{"kind": "hook", "t0": 2}, {"kind": "turn", "t0": 5}]}, 10)[0],
                         ("hook", 0.0))


if __name__ == "__main__":
    unittest.main()
