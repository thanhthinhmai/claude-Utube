"""specs/045 US3 (T040): the world rules of a Blender set on a made-up scene (kit/worldcheck.analyze), the still-camera
plate curves (kit/fxcurve), and the Board reading blender/check/S#.json."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "blender"))
from kit import fxcurve, worldcheck as wc  # noqa: E402
from filmcheck import boardcheck  # noqa: E402


def thing(name, standing=True, gap=0.0, shadow=True, layer="mid", group=None, loc=(0, 0, 0), emissive=False):
    return {"name": name, "group": group, "layer": layer, "standing": standing, "gap": gap, "shadow": shadow,
            "loc": loc, "emissive": emissive, "in_view": True}


def scene(n=22, size="wide", extra=(), lights=()):
    objs = [thing("floor", standing=False), thing("wall_back", standing=False)]
    objs += [thing(f"chair{i}") for i in range(n)] + list(extra)
    return {"shot": "S4", "size": size, "objects": objs, "lights": list(lights)}


class World(unittest.TestCase):
    def test_counts_things_not_the_room(self):
        r = wc.analyze(scene(22))
        self.assertEqual(r["objects"], 22)
        self.assertTrue(r["wide"])
        self.assertEqual(r["issues"], [])
        legs = [thing(f"tableleg{i}", group="table") for i in range(4)] + [thing("tabletop", group="table")]
        self.assertEqual(wc.analyze(scene(0, extra=legs))["objects"], 1)    # the parts of one thing count once

    def test_too_few_in_a_wide_shot_reminds(self):
        r = wc.analyze(scene(12))
        self.assertEqual([(i["rule"], i["level"]) for i in r["issues"]], [("enough_objects", "remind")])
        self.assertEqual(wc.analyze(scene(12, size="med"))["issues"], [])   # a medium shot is not counted

    def test_floating_or_shadowless_blocks(self):
        r = wc.analyze(scene(22, extra=[thing("cup", gap=0.05), thing("vase", shadow=False), thing("rug", gap=0.01)]))
        self.assertEqual(r["unshadowed"], ["cup", "vase"])
        self.assertEqual(r["issues"][0]["rule"], "float_or_shadow")
        self.assertEqual(r["issues"][0]["level"], "block")

    def test_every_light_has_a_source(self):
        extra = [thing("window_left", standing=False, loc=(2, 3, 1.5)), thing("lamp_desk", loc=(-2, 0, 1))]
        lights = [{"name": "key", "kind": "AREA", "loc": (2.5, 3, 1.8)},       # next to the window
                  {"name": "fill", "kind": "POINT", "loc": (8, 8, 3)},         # nothing near
                  {"name": "rim", "kind": "SPOT", "loc": (9, 9, 3), "source": "neon sign"},
                  {"name": "sun", "kind": "SUN", "loc": (0, 0, 10)}]
        r = wc.analyze(scene(22, extra=extra, lights=lights))
        got = {x["name"]: x["visible_source"] for x in r["lights"]}
        self.assertEqual(got, {"key": True, "fill": False, "rim": True, "sun": True})
        self.assertEqual(r["issues"][0]["rule"], "light_source")
        self.assertIn("fill", r["issues"][0]["note"])

    def test_foreground(self):
        self.assertFalse(wc.analyze(scene(22))["foreground_blur"])
        self.assertTrue(wc.analyze(scene(22, extra=[thing("fg_leaf", layer="fg", standing=False)]))["foreground_blur"])

    def test_the_board_reads_it(self):
        d = Path(tempfile.mkdtemp(prefix="world."))
        (d / "blender" / "check").mkdir(parents=True)
        r = wc.analyze(scene(12, extra=[thing("cup", gap=0.05)], lights=[{"name": "fill", "kind": "POINT", "loc": (9, 9, 9)}]))
        (d / "blender" / "check" / "S4.json").write_text(json.dumps(r))
        m = boardcheck.machine(d, {"shots": ["S4"], "shot_plan": {"S4": {"size": "wide"}}}, "S4", engine="blender")
        self.assertEqual(m["float_or_shadow"]["level"], "block")
        self.assertIn("enough_objects", m)
        self.assertIn("light_source", m)


class Curves(unittest.TestCase):
    def test_flicker(self):
        a = fxcurve.flicker(7, 300, 30)
        self.assertEqual(a, fxcurve.flicker(7, 300, 30))
        self.assertNotEqual(a, fxcurve.flicker(8, 300, 30))
        self.assertGreater(sum(1 for x in a if x < 1), 3)
        self.assertGreater(sum(1 for x in a if x == 1.0) / len(a), 0.6)        # mostly steady
        self.assertGreaterEqual(min(a), 1 - 0.35)

    def test_dust_stays_in_the_beam_and_moves(self):
        box = (-0.5, 0.5, -1, 0, 0.5, 2)
        p = fxcurve.dust(11, 50, 120, 30, box)
        self.assertEqual(p, fxcurve.dust(11, 50, 120, 30, box))
        for row in p:
            for x, y, z in row:
                self.assertTrue(box[0] <= x <= box[1] and box[2] <= y <= box[3] and box[4] <= z <= box[5])
        moved = max(abs(p[-1][i][2] - p[0][i][2]) for i in range(50))
        self.assertGreater(moved, 0.01)

    def test_weather_wraps(self):
        box = (0, 3, 4, 5, 0, 3)
        snow = fxcurve.weather(5, 40, 300, 30, box, "snow")
        rain = fxcurve.weather(5, 40, 30, 30, box, "rain")
        self.assertTrue(all(0 <= z <= 3 for row in snow for _, _, z in row))
        fall = lambda fr: fr[0][0][2] - fr[1][0][2]                            # noqa: E731
        self.assertGreater(fall(rain), fall(snow) * 4)                         # rain falls far faster


if __name__ == "__main__":
    unittest.main()
