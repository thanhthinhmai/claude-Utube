"""specs/086 SC-004: the machine finds at least 14 of the 15 measurable faults of the trial films, and says at most one
wrong thing in ten clean scenes. Needs node (sh bin/studio deps remotion)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from rmfake import RM, F

import stagefaults as X
import stagecheck
import stageledger
import stageshots

HAVE_NODE = bool(shutil.which("node")) and (RM / "node_modules").exists()


def run(side: str, tmp: Path, kit: str = "stage") -> dict:
    """{fault number: [issue]} of one side, every fault by itself."""
    d = tmp / "films" / f"faults-{side}"
    names = X.film(d, side, kit)
    doc = F.load(d)
    rs = stageshots._scenes(doc, [])
    stageshots.solve(doc, rs, d / "out")
    got = {r["shot"]: stageshots.scene(d / "out", r["shot"]) for r in rs}
    at, out = {r["shot"]: r["at"] for r in rs}, {}
    sc = X.scenes(side)
    for s in names:
        k = sc[s][0] if s in sc else int(s[1:])
        out.setdefault(k, []).extend(stagecheck.scene(got[s], at[s]))
        if s.endswith("b"):
            a = s[:-1] + "a"
            out[k] += [{"rule": r, "what": w, "severity": "block"} for r, w, _, _ in stageledger.cut(stageledger.state(got[a], 0, -1), stageledger.state(got[s], 0, 0), {}, {
                x: p["state"] for x, p in stageledger.state(got[a], 0, -1)["props"].items() if p["state"]})]
    return out


@unittest.skipUnless(HAVE_NODE, "node or tools/remotion/node_modules is missing (sh bin/studio deps remotion)")
class FaultsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.wrong, cls.right = run("wrong", cls.tmp), run("right", cls.tmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_finds_every_fault(self):
        for k, (rule, *_) in X.FAULTS.items():
            with self.subTest(fault=k, rule=rule):
                self.assertIn(rule, {i["rule"] for i in self.wrong[k] if i["severity"] == "block"}, [i["what"] for i in self.wrong[k]])

    def test_clean_scenes_are_clean(self):
        for k in X.FAULTS:
            with self.subTest(scene=k):
                self.assertEqual([], [f"{i['rule']}: {i['what']}" for i in self.right[k] if i["severity"] == "block"])

    def test_stopping_is_a_step(self):
        """A foot that moves over the floor while somebody stops is lifted; it does not glide back beside the other."""
        rows = stageshots.scene(self.tmp / "films" / "faults-right" / "out", "S32")["rows"]
        glides = 0
        for a, b in zip(rows, rows[1:]):
            e, f = a["figs"]["lead"], b["figs"]["lead"]
            for k in (0, 1):
                gone = abs((f["pos"][0] - e["pos"][0]) / stagecheck.U + f["feet"][k][0] - e["feet"][k][0])
                glides += gone > 4 and max(abs(e["feet"][k][1]), abs(f["feet"][k][1])) < 2.5
        self.assertEqual(0, glides)

    def test_a_fault_says_what_when_and_how(self):
        for k in X.FAULTS:
            for i in self.wrong[k]:
                if "fix" in i:
                    self.assertTrue(i["what"] and i["fix"] and i["frames"][0] <= i["frames"][1], i)
                    self.assertNotIn("{", i["what"])


if __name__ == "__main__":
    unittest.main()
