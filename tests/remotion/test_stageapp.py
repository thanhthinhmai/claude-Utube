"""specs/086 T030, T038: the app's steps of a film of stage scenes: Design suggests sheets from episode/stage/cast.ts and they
go stale with the cast and the kit, Camera reads the scene's own camera, no template is made of such a film."""
import json
import shutil
import unittest
from unittest import mock

import test_stageshots as TS
from rmfake import F

import engine
import plates
import stagefaults as X
import templates
from filmcheck import board, design, designsuggest, rmcammeasure, rmcamplan


@unittest.skipUnless(TS.HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class StageAppTest(unittest.TestCase):
    setUp = TS.StageShotsTest.setUp
    blender, doc, make, edit = (vars(TS.StageShotsTest)[k] for k in ("blender", "doc", "make", "edit"))

    # ---- Design
    def test_sheets_from_the_cast(self):
        self.make("S4", draft=True)
        got = designsuggest.suggest(self.d, write=True)
        names = [r["item"] for r in got["stage"]["cast"]]
        self.assertTrue(names)
        text = design.tsx(self.d).read_text()
        for n in names:
            self.assertIn(f'<StageTurn name="{n}" who={{CAST["{n}"]}} />', text)
        self.assertIn("<Stage view={P.stage_S4} t={0} />", text)
        self.assertEqual({"room"}, {r["item"] for r in got["stage"]["sets"] if r["view"]})
        self.assertIn("StageLineup", text)
        self.assertEqual({"cast", "sets"}, {s["group"] for s in design.sheets(self.d)})

    def test_only_the_sheets_of_undrawn_scenes_wait(self):                        # specs/089 US4
        from test_design import drawer
        calls, quiet = [], lambda *_: None
        designsuggest.suggest(self.d, write=True)                    # nothing drawn at all: the cast needs no scene
        self.assertEqual({}, design.build(self.d, draw=drawer(calls=calls), say=quiet)["skipped"])
        text = design.tsx(self.d).read_text()
        i = text.rindex("];")
        design.tsx(self.d).write_text("import { Stage } from '../../engine/stage';\nimport * as P from './plates';\nimport { Two } from './more';\n" + text[:i] +
                                      "  { id: 'D90', group: 'sets', name: 'Room', item: 'room', C: () => <Stage view={P.stage_S4} t={0} /> },\n"
                                      "  { id: 'D91', group: 'sets', name: 'Room', item: 'room', C: () => <Two /> },\n" + text[i:])
        (self.d / "episode" / "more.tsx").write_text("import React from 'react';\nimport { Stage } from '../../engine/stage';\nimport * as P from './plates';\n"
                                                     "const One = () => <Stage view={P.stage_S9a} t={0} />;\nexport const Two = () => <One />;\n")
        self.make("S4", draft=True)
        r = design.build(self.d, draw=drawer(calls=calls), say=quiet)
        self.assertEqual({"D91": ["stage_S9a"]}, r["skipped"], "through a helper too")
        self.assertEqual({"cast": [], "sets": ["D91"]}, {i["id"]: i["undrawn"] for i in design.items(self.d) if i["id"] in ("cast", "sets")})
        with self.assertRaisesRegex(design.DesignError, "D91"):
            design.send(self.d)
        self.assertEqual(["cast"], list(design.send(self.d, ["cast"])))
        self.assertIn("D90", r["built"])
        self.assertNotIn("D91", calls[-1])
        ids = [x["id"] for x in design.sheets(self.d)]
        jobs = lambda *w: [{"kind": "still", "frame": ids.index(x), "out": "x.png"} for x in w]  # noqa: E731
        plates.check(self.doc(), jobs("D1", "D90"), "XDesign")
        with self.assertRaisesRegex(F.RmError, "S9a is not drawn yet"):
            plates.check(self.doc(), jobs("D91"), "XDesign")
        p = self.d / "episode" / "stage" / "S4.tsx"
        p.write_text(p.read_text() + "\n")
        self.assertEqual({"D90", "D91"}, set(plates.undrawn(self.doc())), "an old scene is not shown either")
        (self.d / "episode" / "plates.ts").unlink()
        plates.check(self.doc(), jobs("D1"), "XDesign")
        self.assertTrue((self.d / "episode" / "plates.ts").is_file(), "the shots import it")

    def test_sheets_follow_the_cast_and_the_kit(self):
        self.make("S4", draft=True)
        designsuggest.suggest(self.d, write=True)
        kinds = {s["id"]: s["group"] for s in design.sheets(self.d)}

        def now():
            doc = self.doc()
            return design.src_shas(self.d), engine.bundle_key(doc, F.hashes(doc))
        a, ka = now()
        cast = self.d / "episode" / "stage" / "cast.ts"
        cast.write_text(cast.read_text() + "\n// a new coat\nexport const more = 1;\n")
        b, kb = now()
        self.assertNotEqual(ka, kb, "the sheets are drawn by a new program")
        self.assertEqual({"cast"}, {kinds[i] for i in a if a[i] != b[i]})
        self.assertFalse([i for i in a if kinds[i] == "cast" and a[i] == b[i]])
        kit = self.tmp / "kit"
        shutil.copytree(F.KIT, kit)
        names = {k: kit / v.relative_to(F.KIT) for k, v in vars(F).items() if isinstance(v, TS.Path) and F.KIT in v.parents}
        with mock.patch.multiple(F, KIT=kit, **names):
            b, kb = now()
            (kit / "stage" / "face.ts").write_text((kit / "stage" / "face.ts").read_text() + "\nexport const more = 1;\n")
            c, kc = now()
        self.assertNotEqual(kb, kc)
        self.assertEqual({"cast"}, {kinds[i] for i in b if b[i] != c[i]})

    def test_a_film_without_scenes_suggests_as_before(self):
        shutil.rmtree(self.d / "episode" / "stage")
        got = designsuggest.suggest(self.d, write=True)
        self.assertEqual({"cast": [], "sets": []}, got["stage"])
        self.assertNotIn("stage", design.tsx(self.d).read_text().lower())
        self.assertEqual("", F.stage_sheets(self.doc()))

    # ---- Camera
    def test_the_camera_is_read_not_tracked(self):
        self.make("S4", "S9a", draft=True)
        p = self.d / "episode" / "stage" / "S4.tsx"
        first = rmcammeasure.measure_stage(self.d, ["S4", "S9a", "S999"])
        self.assertEqual({"S4", "S9a"}, set(first))
        cam = X.WIDE
        self.assertIn(cam, p.read_text())
        for code, move, way in (("still([0, -4, 1.4], [0, 0, 1.2])", "still", ""),
                                ("dolly(t, 2, { from: [0, -4.4, 1.5], to: [0, -3.4, 1.5], look: [0, 0, 1.1] })", "push", "in"),
                                ("dolly(t, 2, { from: [0, -3.4, 1.5], to: [0, -4.4, 1.5], look: [0, 0, 1.1] })", "pull", "out"),
                                ("dolly(t, 2, { from: [-0.4, -4, 1.5], to: [0.4, -4, 1.5], look: [-0.4, 0, 1.1], lookTo: [0.4, 0, 1.1] })", "rail", "right"),
                                ("dolly(t, 2, { from: [0, -4, 1.0], to: [0, -4, 1.9], look: [0, 0, 1.1] })", "crane", "up")):
            text = p.read_text()
            p.write_text(text.replace(cam, f"cam: (t) => {code}"))
            cam = f"cam: (t) => {code}"
            with self.assertRaisesRegex(rmcammeasure.MeasureError, "remotion stage st S4 --draft"):
                rmcammeasure.measure_stage(self.d, ["S4"])
            self.make("S4", draft=True)
            m = rmcammeasure.measure_stage(self.d, ["S4"])["S4"]
            self.assertEqual((move, way), (m["move"], m["dir"]), code)
            self.assertTrue(m["reliable"])

    def test_the_plan_beside_the_scene(self):
        self.make("S4", draft=True)
        m = rmcammeasure.measure_stage(self.d, ["S4"])["S4"]
        other = "pull" if m["move"] != "pull" else "push"
        rmcamplan.save(self.d, {"scenes": {"K01": {"shots": ["S4"], "shots_plan": {"S4": {"move": other}}}}})
        with mock.patch.object(rmcammeasure, "measure_2d", return_value={"S4": {"move": "pan", "a": "a.jpg", "reliable": False}}):
            row = rmcammeasure.run(self.d, say=lambda *_: None)["scenes"]["K01"]
        self.assertEqual([(other, m["move"])], [(x["plan"], x["measured"]) for x in row["mismatch"] if x["field"] == "move"])
        self.assertEqual("a.jpg", row["shots"]["S4"]["a"], "its pictures stay")
        self.assertTrue(rmcammeasure.fresh(self.d, "K01"))

    def test_the_cast_file_ends_what_is_remembered(self):
        k = board._rm_key(self.d)
        cast = self.d / "episode" / "stage" / "cast.ts"
        cast.write_text(cast.read_text() + "// x\n")
        self.assertNotEqual(k, board._rm_key(self.d))

    # ---- a note on one scene (specs/087 US2)
    def test_a_note_leaves_the_other_parts_approved(self):
        self.make()
        before = dict(board.rm_sigs(board.film(self.d)))
        self.edit("S9a", "gesture(t, 'R', .3, 1.4)", "gesture(t, 'R', .3, 1.2)")
        self.assertEqual({"S9a"}, {s for s, _ in self.make()})
        after = board.rm_sigs(board.film(self.d))
        self.assertEqual({"S9a"}, {s for s in before if before[s] != after[s]}, "only its own approval is asked again")

    # ---- templates
    def test_no_template(self):
        (self.d / "blender").rename(self.d / "elsewhere")
        (self.d / "episode" / "plates.ts").unlink()
        with mock.patch.object(F, "ROOT", self.tmp), self.assertRaises(F.RmError) as e:
            templates.save("st", "st-tpl")
        self.assertIn("cannot carry them", e.exception.message)


if __name__ == "__main__":
    unittest.main()
