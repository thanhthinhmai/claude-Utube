"""specs/042 US3 (T012–T013): learn depth on shot strips and the style's measured block."""
import json
import os
import unittest

from helpers import Project
from sl import depth, save, strips
from test_042_strips import make_set


class Depth(unittest.TestCase):
    def setUp(self):
        self.p = Project()
        self.old = os.environ.get("STUDIO_DEPTH_FAKE")
        os.environ["STUDIO_DEPTH_FAKE"] = "1"

    def tearDown(self):
        os.environ.pop("STUDIO_DEPTH_FAKE", None) if self.old is None else os.environ.__setitem__("STUDIO_DEPTH_FAKE", self.old)
        self.p.close()

    def test_depth_and_block(self):
        d, prof = make_set(self.p)
        strips.strips_set("demo", log=lambda *_: None)
        self.assertEqual(depth.depth_set("demo", log=lambda *_: None), 3)
        self.assertEqual(depth.depth_set("demo", log=lambda *_: None), 0)          # resume: nothing new
        rows = json.loads((prof / "shots.json").read_text())["shots"]
        self.assertEqual(rows[0]["depth_m"]["frames"], 3)
        self.assertNotIn("depth_m", rows[2])                                       # short shot
        f = prof / "shots.json"
        doc = json.loads(f.read_text())
        for r in doc["shots"]:
            r["scale"] = "wide"
        f.write_text(json.dumps(doc))
        blk = save.depth_refs("demo")["measured"]["by_size"]["wide"]
        self.assertEqual(blk["n"], 3)
        self.assertLessEqual(blk["spread"]["p25"], blk["spread"]["p75"])
        self.assertTrue(blk["evidence"][0].startswith("v01:"))

    def test_missing_model(self):
        os.environ.pop("STUDIO_DEPTH_FAKE")
        old = depth.dm.MODEL
        depth.dm.MODEL = self.p.dir / "none.onnx"
        try:
            make_set(self.p)
            with self.assertRaises(depth.dm.DepthMissing):
                depth.depth_set("demo", log=lambda *_: None)
        finally:
            depth.dm.MODEL = old


if __name__ == "__main__":
    unittest.main()
