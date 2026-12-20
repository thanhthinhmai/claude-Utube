"""specs/076 US1: the Design step of a Remotion film: sheets in episode/design.tsx, drawn from the film's own code,
approved per group, kept when the pictures do not change, and old films untouched. No browser: a stub drawer."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "remotion"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import design, designsuggest, points, workflow  # noqa: E402
from test_board import fake_film  # noqa: E402
import film as F  # noqa: E402

DESIGN = """import React from 'react';
import { Sheet, SetPlate, PropSheet } from '../../engine/design';
import { Bed, Sofa } from './k01';
const tag = 1;
export const DESIGN: Sheet[] = [
  { id: 'D1', group: 'cast', name: 'Line-up', item: '*', C: () => <g /> },
  { id: 'D2', group: 'sets', name: 'Bedroom', item: 'Bed', C: () => <SetPlate name="Bed"><Bed t={0} /></SetPlate> },
  { id: 'D3', group: 'props', name: 'Sofa', item: 'Sofa', C: () => <PropSheet name="Sofa" draw={() => <Sofa t={0} />} /> },
];
"""
quiet = lambda *_: None  # noqa: E731


def drawer(colors=None, mode="gpu", calls=None):
    from PIL import Image
    colors = colors or {}

    def draw(d, jobs):
        if calls is not None:
            calls.append([Path(j["out"]).stem for j in jobs])
        for j in jobs:
            Image.new("RGB", (1920, 1080), colors.get(Path(j["out"]).stem, (200, 190, 170))).save(j["out"])
        return mode
    return draw


def wf_film(root: Path) -> Path:
    d = fake_film(root)
    doc = json.loads((d / "film.json").read_text())
    doc["workflow"] = "full"
    (d / "film.json").write_text(json.dumps(doc))
    (d / "episode" / "design.tsx").write_text(DESIGN)
    return d


class Sheets(unittest.TestCase):
    def test_sheets_and_groups(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            sh = design.sheets(d)
            self.assertEqual([s["id"] for s in sh], ["D1", "D2", "D3"])
            self.assertEqual([s["group"] for s in sh], ["cast", "sets", "props"])
            self.assertEqual(sh[1]["item"], "Bed")

    def test_design_file_never_changes_shot_hashes(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            before = F.shot_hashes(F.load(d)), F.reuse_key(F.load(d))
            (d / "episode" / "design.tsx").write_text(DESIGN)
            self.assertEqual((F.shot_hashes(F.load(d)), F.reuse_key(F.load(d))), before)
            self.assertNotIn(F.DESIGN_KIT, F.kit_files(F.load(d)))

    def test_sheet_hash_follows_what_it_draws(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            a = design.src_shas(d)
            k = d / "episode" / "k01.tsx"
            k.write_text(k.read_text().replace("width={260}", "width={280}"))      # Sofa: only D3 changes
            b = design.src_shas(d)
            self.assertEqual(a["D1"], b["D1"])
            self.assertEqual(a["D2"], b["D2"])
            self.assertNotEqual(a["D3"], b["D3"])


class BuildApprove(unittest.TestCase):
    def test_build_only_changed_then_approve_and_carry(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            calls = []
            r = design.build(d, say=quiet, draw=drawer(calls=calls))
            self.assertEqual(r["built"], ["D1", "D2", "D3"])
            self.assertTrue((d / "design" / "small" / "D2.jpg").is_file())
            self.assertEqual(design.build(d, say=quiet, draw=drawer(calls=calls))["built"], [])
            self.assertEqual(design.group_state(d, "sets")["state"], "ready")
            self.assertEqual(design.approve(d, "sets")[0], 0)
            self.assertEqual(design.group_state(d, "sets")["state"], "approved")
            k = d / "episode" / "k01.tsx"                  # a comment inside Bed: new hash, same picture → kept
            k.write_text(k.read_text().replace("export const Bed: React.FC<{t: number}> = ({ t }) =>",
                                               "export const Bed: React.FC<{t: number}> = ({ t }) => /* x */"))
            self.assertEqual(design.group_state(d, "sets")["state"], "stale")         # not drawn from the new code yet
            design.build(d, say=quiet, draw=drawer())
            self.assertEqual(design.group_state(d, "sets")["state"], "approved")
            self.assertIn("carried_at", points.load(d)["approved"]["design@sets"])

    def test_changed_picture_is_stale_and_other_groups_keep(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            design.build(d, say=quiet, draw=drawer())
            for g in ("cast", "sets", "props"):
                self.assertEqual(design.approve(d, g)[0], 0)
            self.assertEqual(points.state(d, "design"), "approved")
            k = d / "episode" / "k01.tsx"
            k.write_text(k.read_text().replace("height={40 + t * 0}", "height={90}"))
            design.build(d, say=quiet, draw=drawer({"D2": (20, 20, 20)}))
            st = {i["id"]: i["state"] for i in design.items(d)}
            self.assertEqual(st, {"cast": "approved", "sets": "stale", "props": "approved"})
            self.assertEqual(points.state(d, "design"), "stale")
            self.assertTrue(points.gate(d, "design"))

    def test_new_sheet_marks_only_it(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            design.build(d, say=quiet, draw=drawer())
            design.approve(d, "sets")
            p = d / "episode" / "design.tsx"
            p.write_text(p.read_text().replace("];", "  { id: 'D4', group: 'sets', name: 'Night', item: 'Bed', variant: 'night', C: () => <g /> },\n];"))
            design.build(d, say=quiet, draw=drawer())
            gs = design.group_state(d, "sets")
            self.assertEqual(gs["new"], ["D4"])
            self.assertEqual(gs["changed"], [])
            self.assertEqual(gs["state"], "ready")

    def test_software_stops(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            with self.assertRaises(design.DesignError) as e:
                design.build(d, say=quiet, draw=drawer(mode="software"))
            self.assertEqual(e.exception.exit_code(), 3)


class Notes(unittest.TestCase):
    def test_note_with_picture_and_reply(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            design.build(d, say=quiet, draw=drawer())
            data = b"\x89PNG\r\n\x1a\n" + b"0" * 64
            name = design.save_image(d, data)
            n = design.note_add(d, "d2", "the bed floats", 40, 60, images=[name])
            self.assertEqual(n["sheet"], "D2")
            self.assertEqual(design.open_notes(d)["D2"][0]["images"], [name])
            design.note_reply(d, n["id"], "moved to the floor", True)
            self.assertFalse(design.open_notes(d).get("D2"))
            with self.assertRaises(design.DesignError):
                design.note_add(d, "D9", "x")


class Suggest(unittest.TestCase):
    def test_finds_sets_and_props_and_writes(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            k = d / "episode" / "k01.tsx"
            k.write_text(k.read_text() + "export const KidRoomSet: React.FC<{t: number}> = ({ t }) => <g><Bed t={t} /></g>;\n"
                         "export const KID = inkLook({ jacket: '#fff', hair: '#000' });\nconst inkLook = (x: any) => x;\n"
                         "export const Lamp: React.FC<{ x: number; y: number; s: number; c?: string }> = ({ x, y, s }) => <circle cx={x} cy={y} r={s} />;\n"
                         "export const Mic: React.FC<{ h: { x: number; y: number }; s: number }> = ({ h, s }) => <circle cx={h.x} cy={h.y} r={s} />;\n"
                         "export const Frame: React.FC<{ x: number; y: number; s: number; children: any }> = ({ children }) => <g>{children}</g>;\n")
            s = d / "episode" / "shots.tsx"
            s.write_text(s.read_text().replace("import { Bed } from './k01';", "import { Bed, Sofa, KidRoomSet, KID, Lamp, Mic, Frame } from './k01';")
                         .replace("<g><rect x={t} /></g>", "<g><KidRoomSet t={t} /><Lamp x={1} y={2} s={3} /><Mic h={{x: 1, y: 2}} s={1} /><Frame x={0} y={0} s={1}><Sofa t={t} /></Frame><Who look={KID} /></g>")
                         .replace("<g><circle r={t} /></g>", "<g><Lamp x={1} y={2} s={3} /><Mic h={{x: 1, y: 2}} s={1} /><Frame x={0} y={0} s={1}><Sofa t={t} /></Frame></g>"))
            f = designsuggest.suggest(d, write=True)
            self.assertEqual([r["item"] for r in f["sets"]], ["KidRoomSet"])
            self.assertEqual([r["item"] for r in f["cast"]], ["KID"])
            self.assertEqual([r["item"] for r in f["props"]], ["Lamp", "Mic"])   # Frame wraps, Sofa has no place or size
            self.assertTrue(design.exists(d))
            self.assertEqual({s["group"] for s in design.sheets(d)}, {"cast", "sets", "props"})
            with self.assertRaises(design.DesignError):
                designsuggest.suggest(d, write=True)


class Workflow(unittest.TestCase):
    def test_old_film_has_no_new_steps(self):
        with tempfile.TemporaryDirectory() as t:
            d = fake_film(Path(t))
            self.assertFalse(workflow.is_workflow(d))
            self.assertEqual(points.state(d, "design"), "skipped")
            self.assertEqual(points.state(d, "video"), "skipped")
            self.assertNotIn("design", points.load(d)["on"])
            self.assertEqual(points.gate(d, "design"), [])

    def test_steps_in_order_design_blocks_board(self):
        with tempfile.TemporaryDirectory() as t:
            d = wf_film(Path(t))
            st = workflow.steps(d)
            self.assertEqual([s["id"] for s in st], ["script", "voice", "design", "animatic", "camera", "actions",
                                                     "board", "video", "mix", "publish"])
            self.assertEqual(points.state(d, "shots"), "skipped")
            by = {s["id"]: s for s in st}
            self.assertEqual(by["camera"]["state"], "soon")
            self.assertFalse(by["board"]["open"])
            self.assertTrue(workflow.gate(d, "board"))
            design.build(d, say=quiet, draw=drawer())
            design.approve_clean(d)
            self.assertFalse([w for w in workflow.gate(d, "board") if "Design" in w])


if __name__ == "__main__":
    unittest.main()
