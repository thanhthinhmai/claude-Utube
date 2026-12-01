"""remotion uses (FR-012) and the monthly render count (FR-024, SC-009)."""
import os
import tempfile
import unittest
from pathlib import Path

import counter
import uses as U
from rmfake import FakeEngine


class UsesTest(unittest.TestCase):
    def test_uses_through_helpers(self):
        src = """import React from 'react';
import { Hero, SchoolExt, Snowfall, camT } from '../../engine';
const push = (t: number) => camT(0, 0, 1);
const Bg: React.FC = () => <SchoolExt t={0} />;
export const S1: React.FC = () => <g transform={push(0)}><Bg /></g>;
export const S2: React.FC = () => <Snowfall t={0} />;
"""
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "shots.tsx"
            p.write_text(src)
            u = U.uses(p, ["camT", "SchoolExt", "Snowfall", "Hero"])
        self.assertEqual(u["S1"], ["SchoolExt", "camT"])
        self.assertEqual(u["S2"], ["Snowfall"])

    def test_kit_names(self):
        names = U.kit_names()
        self.assertEqual(names.get("camT"), "anim.ts")
        self.assertIn("Hero", names)


class CounterTest(unittest.TestCase):
    def test_count(self):
        with FakeEngine():
            os.environ["STUDIO_ONLINE"] = "1"
            os.environ["STUDIO_JOB"] = "j-1"
            try:
                counter.add("demo", "render", 3600)
                counter.add("demo", "fix", 120)
            finally:
                os.environ.pop("STUDIO_ONLINE")
                os.environ.pop("STUDIO_JOB")
            counter.add("demo", "fix", 60)
            s = counter.summary()
        self.assertEqual(s, {"renders": 3, "online": 2, "frames": 3780})


if __name__ == "__main__":
    unittest.main()
