"""specs/092 SC-002, SC-003, FR-009: the fingers of the stage2 kit go one after the other and never jump; the kit of old
films stays as it was."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from rmfake import F, RM, make_film

from filmcheck import designsuggest
import stageshots

HAVE_NODE = bool(shutil.which("node")) and (RM / "node_modules").exists()
NAMES = {"rest", "fist", "open", "point", "cap", "hold", "wrap", "pinch", "plate", "under", "sticks"}   # of the old kit


@unittest.skipUnless(HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class HandsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, tmp, True)
        nm = RM / "node_modules"
        subprocess.run([str(nm / ".bin" / "esbuild"), str(Path(__file__).with_name("stage2_harness.ts")), "--bundle", "--platform=node",
                        f"--outfile={tmp / 'k.cjs'}", "--log-level=error", "--jsx=automatic", f"--alias:react={nm / 'react'}", f"--alias:remotion={nm / 'remotion'}"], check=True)
        cls.got = json.loads(subprocess.run(["node", str(tmp / "k.cjs")], capture_output=True, text=True, check=True).stdout)

    def test_every_shape_of_the_old_kit_is_there_and_draws(self):
        self.assertLessEqual(NAMES, set(self.got["names"]))
        self.assertEqual([], self.got["bad"])

    def test_every_kind_of_person_draws_from_every_side_and_no_two_are_alike(self):
        c = self.got["crowd"]
        self.assertGreater(c["n"], 50)
        self.assertEqual([], c["bad"])
        self.assertEqual([], c["alike"])
        self.assertEqual([0, 1, 0], c["side"])                    # only a walker seen from the side has one arm behind it

    def test_a_change_takes_six_to_fourteen_frames(self):
        self.assertTrue(6 <= self.got["N"] <= 14, self.got["N"])

    def test_no_finger_jumps(self):
        for p in self.got["pairs"]:
            self.assertLess(p["step"], 12, p)
            self.assertLess(p["roll"], 45, p)                     # a hand turns over through its edge
            self.assertTrue(p["same"], p)

    def test_opening_the_thumb_leads_closing_it_comes_last(self):
        pairs = {(p["a"], p["b"]): p for p in self.got["pairs"]}
        for a in ("fist", "wrap", "hold"):
            first, middle, little, thumb = pairs[a, "open"]["start"]
            self.assertGreaterEqual(max(first, middle, little) - thumb, 2, (a, "open"))
            first, middle, little, thumb = pairs["open", a]["start"]
            self.assertGreaterEqual(thumb - min(first, middle, little), 2, ("open", a))


class OldFilmsTest(unittest.TestCase):
    def test_the_new_kit_changes_no_hash_of_a_film(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        d, kit = make_film(tmp, "plain"), tmp / "kit"
        shutil.copytree(F.KIT, kit)
        names = {k: kit / v.relative_to(F.KIT) for k, v in vars(F).items() if isinstance(v, Path) and F.KIT in v.parents}
        with mock.patch.multiple(F, KIT=kit, **names):
            before = F.hashes(F.load(d))
            for p in (kit / "stage2").iterdir():
                p.write_text(p.read_text() + "\nexport const more = 1;\n")
            self.assertEqual(before, F.hashes(F.load(d)))

    def test_scenes_count_the_new_kit_only_when_they_use_it(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        d = make_film(tmp, "plain")
        cast = d / "episode" / "stage" / "cast.ts"
        cast.parent.mkdir(parents=True)
        cast.write_text("import { who } from '../../../engine/stage';\n")
        old = stageshots.kit_key(F.load(d))
        self.assertEqual(stageshots.kit_key(), old)
        cast.write_text("import { who } from '../../../engine/stage2';\n")
        self.assertNotEqual(old, stageshots.kit_key(F.load(d)))

    def test_design_draws_the_people_with_the_kit_of_the_film(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        d = make_film(tmp, "plain")
        st = d / "episode" / "stage"
        st.mkdir(parents=True)
        (d / "episode" / F.DESIGN_FILE).write_text("import { CAST } from './stage/cast';\n")
        (st / "S1.tsx").write_text("export const S1 = stage({ place: 'hall', cast: { nam: {} } });\n")
        sheets = {}
        for kit in ("stage", "stage2"):
            (st / "cast.ts").write_text(f"import type {{ Who }} from '../../../engine/{kit}';\nexport const CAST: Record<string, Who> = {{\n  nam: {{ coat: '#fff' }},\n}};\n")
            found = designsuggest.find_stage(d, ["S1"])
            self.assertEqual((kit, ["nam"]), (found["kit"], [r["item"] for r in found["cast"]]))
            copy = tmp / f"kit-{kit}"
            shutil.copytree(F.KIT, copy)
            names = {k: copy / v.relative_to(F.KIT) for k, v in vars(F).items() if isinstance(v, Path) and F.KIT in v.parents}
            with mock.patch.multiple(F, KIT=copy, **names):
                before = F.stage_sheets(F.load(d))
                (copy / "stage2" / "hand.ts").write_text("// other\n")
                sheets[kit] = before == F.stage_sheets(F.load(d))
        self.assertEqual({"stage": True, "stage2": False}, sheets)        # the approved sheets of an old film stay approved


if __name__ == "__main__":
    unittest.main()
