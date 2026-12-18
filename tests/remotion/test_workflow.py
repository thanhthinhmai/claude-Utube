"""specs/076 (T008, T033): the steps of a film on the full workflow, and `remotion workflow on --from`: approvals of a
separate sheet film's Board parts carried into the film's own Design groups when the pictures match."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "remotion"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from filmcheck import board, boardparts, design, designmove, points, workflow  # noqa: E402
from test_board import drawer as board_drawer, fake_film  # noqa: E402
from test_board_parts import clean, set_parts  # noqa: E402
import test_design as td  # noqa: E402

quiet = lambda *_: None  # noqa: E731
SHEETS = """import React from 'react';
import { Sheet } from '../../engine/design';
export const DESIGN: Sheet[] = [
  { id: 'D1', group: 'cast', name: 'Hero', item: 'HERO', C: () => <g /> },
  { id: 'D2', group: 'cast', name: 'Mom', item: 'MOM', C: () => <g /> },
  { id: 'D3', group: 'sets', name: 'Bedroom', item: 'Bed', C: () => <g /> },
  { id: 'D4', group: 'sets', name: 'Kitchen', item: 'Sofa', C: () => <g /> },
];
"""


def sheet_film(root: Path) -> Path:
    """A sheet film whose Board parts Characters (S1, S2) and Sets (S3, S4) are approved."""
    d = fake_film(root / "sheet")
    set_parts(d, {"Characters": "S1-S2", "Sets": "S3-S4"})
    ep = d / "episode" / "episode.json"
    doc = json.loads(ep.read_text())
    doc["board"]["frames"] = 1                        # one picture per still, like coin-flip-sheet
    ep.write_text(json.dumps(doc))
    board.build(d, blender_build=board_drawer(), say=quiet)
    for pid, shots in (("Characters", ["S1", "S2"]), ("Sets", ["S3", "S4"])):
        clean(d, shots)
        assert boardparts.approve(d, pid)[0] == 0
    return d


def same_size_drawer(colors=None):
    from PIL import Image
    colors = colors or {}

    def draw(d, jobs):
        for j in jobs:
            Image.new("RGB", (480, 270), colors.get(Path(j["out"]).stem, (40, 90, 160))).save(j["out"])
        return "gpu"
    return draw


class Steps(unittest.TestCase):
    def test_wave2_steps_are_soon_and_passed(self):
        with tempfile.TemporaryDirectory() as t:
            d = td.wf_film(Path(t))
            st = {s["id"]: s for s in workflow.steps(d)}
            for k in ("animatic", "camera", "actions"):
                self.assertEqual(st[k]["state"], "soon")
            self.assertTrue(workflow.gate(d, "design") == [] or all("Design" not in w for w in workflow.gate(d, "design")))


    def test_workflow_rail_has_voice_before_design(self):
        from filmcheck import steps
        with tempfile.TemporaryDirectory() as t:
            names = [s["name"] for s in steps.status(td.wf_film(Path(t)))]
            self.assertLess(names.index("Voice"), names.index("Design"))
            self.assertLess(names.index("Design"), names.index("Board"))


class Cli(unittest.TestCase):
    def test_every_subcommand_reaches_its_handler(self):
        """A sub-option named like the dispatcher's own fields (group, cmd) must not hide the command (`--group`)."""
        import importlib.util
        sys.path.insert(0, str(ROOT / "tools" / "filmcheck"))
        spec = importlib.util.spec_from_file_location("filmcheck_cli", ROOT / "tools" / "filmcheck" / "cli.py")
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        for argv in (["design", "build", "f", "--group", "sets"], ["design", "send", "f", "--group", "cast"],
                     ["design", "status", "f"], ["design", "suggest", "f"], ["video", "status", "f"],
                     ["video", "send", "f", "C01"], ["workflow", "status", "f"]):
            a = cli.parser().parse_args(argv)
            self.assertIn((a.group, a.cmd), cli.COMMANDS, argv)


class Carry(unittest.TestCase):
    def test_matching_pictures_carry_and_different_ones_wait(self):
        with tempfile.TemporaryDirectory() as t:
            src = sheet_film(Path(t))
            d = td.wf_film(Path(t) / "film")
            (d / "episode" / "design.tsx").write_text(SHEETS)
            lines = designmove.carry_from(d, src, "Characters=cast,Sets=sets", say=quiet,
                                          draw=same_size_drawer({"D4": (250, 250, 250)}))
            self.assertTrue(lines[0].startswith("cast: approved (carried from board-fake Characters"), lines)
            self.assertIn("differ: D4", lines[1])
            ap = points.load(d)["approved"]
            self.assertIn("carried from", ap["design@cast"]["source"])
            self.assertNotIn("design@sets", ap)
            self.assertEqual(design.group_state(d, "cast")["state"], "approved")

    def test_bad_map_and_count(self):
        with tempfile.TemporaryDirectory() as t:
            src = sheet_film(Path(t))
            d = td.wf_film(Path(t) / "film")
            with self.assertRaises(design.DesignError):
                designmove.carry_from(d, src, "Characters=people", say=quiet, draw=same_size_drawer())
            lines = designmove.carry_from(d, src, "Characters=cast", say=quiet, draw=same_size_drawer())
            self.assertIn("1 sheets but Characters has 2 stills", lines[0])


if __name__ == "__main__":
    unittest.main()
