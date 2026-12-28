"""specs/086 FR-014: a film without stage scenes, with or without Blender backgrounds of specs/085, is tracked as before: nothing
of kit/stage/ or of the drawing tools of a stage scene is in its hashes, and its pictures are not asked about scenes."""
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import platefake as PF
from rmfake import F, make_film

import plates
import stageshots


class OldFilmsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.plain, self.with_plates = make_film(self.tmp, "plain"), make_film(self.tmp, "plates")
        PF.film(self.with_plates)

    def test_nothing_of_the_stage_is_counted(self):
        for d in (self.plain, self.with_plates):
            doc = F.load(d)
            self.assertFalse(F.uses_stage(doc))
            self.assertFalse(stageshots.uses(doc))
            self.assertFalse([p for p in F.kit_files(doc) if F.STAGE_KIT in Path(p).parents or "stage" in Path(p).stem])
        self.assertEqual({F.PLATE}, {Path(p) for p in F.kit_files(F.load(self.with_plates))} - {Path(p) for p in F.kit_files(F.load(self.plain))})

    def test_a_new_stage_kit_changes_no_hash(self):
        kit = self.tmp / "kit"
        shutil.copytree(F.KIT, kit)
        names = {k: kit / v.relative_to(F.KIT) for k, v in vars(F).items() if isinstance(v, Path) and F.KIT in v.parents}
        with mock.patch.multiple(F, KIT=kit, **names):
            before = [(F.hashes(F.load(d)), F.shot_hashes(F.load(d))) for d in (self.plain, self.with_plates)]
            for p in (kit / "stage").iterdir():
                p.write_text(p.read_text() + "\nexport const more = 1;\n")
            self.assertEqual(before, [(F.hashes(F.load(d)), F.shot_hashes(F.load(d))) for d in (self.plain, self.with_plates)])

    def test_backgrounds_are_checked_as_before(self):
        with mock.patch.object(plates, "_check_stage", side_effect=AssertionError("asked about a scene")):
            plates.check(F.load(self.with_plates), [{"kind": "video", "from": 0, "to": 89}])


if __name__ == "__main__":
    unittest.main()
