"""specs/067 US5 (T026): the sound suggestion groups a followed shot's setting, keeps sure and likely apart, counts
density, quiet places and caption markers, matches the library by name/prompt, totals what to make, and never opens an
audio file."""
import json
import unittest

from test_follow import SET, Base

import soundsuggest as SS  # noqa: E402

EVENTS = [
    {"t": 1.0, "label": "coins dropping", "trust": "sure"},
    {"t": 1.1, "label": "coins dropping", "trust": None, "dup_of": 1.0},          # a repeat: dropped
    {"t": 2.0, "label": "Zipper (clothing)", "trust": "likely"},
    {"t": 11.0, "label": "dog barking", "trust": "sure"},                         # S011, same setting as S010
    {"t": 12.0, "label": "vehicle horn, car horn, honking", "trust": "sure"},
    {"t": 12.5, "label": "gasp", "trust": None},                                   # no agreement: not suggested
    {"t": 21.0, "label": "door slam", "trust": "sure"},                           # S020, another setting
]


class Suggest(Base):
    def setUp(self):
        super().setUp()
        prof = self.base / "references" / SET / "profile"
        (prof / "v01" / "shots.json").write_text(json.dumps({"shots": [
            {"id": "S010", "t0": 0.0, "t1": 5.0}, {"id": "S011", "t0": 10.0, "t1": 15.0}, {"id": "S020", "t0": 20.0, "t1": 23.0}]}))
        (prof / "sets.json").write_text(json.dumps({"street": {"ids": ["S010", "S011"]}, "hall": {"ids": ["S020"]}}))
        (prof / "v01" / "sfx.json").write_text(json.dumps({"events": EVENTS, "silences": [
            {"t": 3.0, "len": 0.8, "db": -55, "word": "so"}, {"t": 21.5, "len": 1.0, "db": -60, "word": "then"}]}))
        (prof / "v01" / "lines.json").write_text(json.dumps({"S011": {"markers": [{"kind": "music", "t": 11.0}]}}))
        self.lib = self.base / "sfx"
        self.lib.mkdir()
        for n in ("coin-0a1b2c3d.mp3", "dog_bark-deadbeef.mp3", "moto_horn-12345678.mp3"):
            (self.lib / n).write_bytes(b"ID3 not audio")
            (self.lib / n).chmod(0)                                          # FR-021: opening one would fail
        p = self.d / "episode" / "episode.json"
        ep = json.loads(p.read_text())
        ep["sound"] = {"clips": {"coin": ["a single coin dropping onto a table", 0.6]}}
        p.write_text(json.dumps(ep))
        self.follow({"S1": {"ref": "v01:S010"}, "S2": {"ref": "v01:S020"}})

    def tearDown(self):
        for f in self.lib.iterdir():
            f.chmod(0o644)
        super().tearDown()

    def run_suggest(self):
        return SS.suggest(self.d, self.lib)

    def test_setting_sure_likely_density_markers(self):
        res = self.run_suggest()
        s1 = res["shots"]["S1"]
        self.assertEqual(s1["setting"], "street")
        self.assertEqual(s1["seconds"], 10.0)
        self.assertEqual(s1["sure"], {"coins dropping": 1, "dog barking": 1, "vehicle horn, car horn, honking": 1})
        self.assertEqual(s1["likely"], {"zipper": 1})
        self.assertEqual(s1["per_min"], 18.0)                                 # 3 sure in 10 s
        self.assertEqual([q["t"] for q in s1["quiet"]], [3.0])
        self.assertEqual(s1["markers"], ["music"])
        s2 = res["shots"]["S2"]
        self.assertEqual((s2["setting"], s2["sure"], s2["markers"]), ("hall", {"door slam": 1}, []))
        self.assertEqual(res["own"], ["S3"])

    def test_library_match_and_to_make(self):
        res = self.run_suggest()
        lib = res["shots"]["S1"]["library"]
        self.assertEqual(lib["coins dropping"], "coin")
        self.assertEqual(lib["dog barking"], "dog_bark")
        self.assertEqual(lib["vehicle horn, car horn, honking"], "moto_horn")
        self.assertEqual(res["shots"]["S1"]["to_make"], ["zipper"])
        self.assertEqual(res["to_make"], ["door slam", "zipper"])
        self.assertEqual(res["to_make_sure"], ["door slam"])
        self.assertIn("to make: 2 kind(s) (1 sure)", SS.table(res)[-1])
        out = SS.write(self.d, res)
        self.assertEqual(json.loads(out.read_text())["to_make"], ["door slam", "zipper"])

    def test_no_learned_sound(self):
        (self.base / "references" / SET / "profile" / "v01" / "sfx.json").unlink()
        with self.assertRaises(SS.FW.FollowError) as e:
            SS.suggest(self.d, self.lib)
        self.assertEqual(e.exception.exit, 3)
        self.assertIn("learn sfx", e.exception.message)


if __name__ == "__main__":
    unittest.main()
