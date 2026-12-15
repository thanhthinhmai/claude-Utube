"""specs/067 US2 (T010): the camera generator (push/pull start, drift sign, ease passthrough, overrides need why,
unreliable refused, own shots skipped), the kit easeRef, and a generated follow.tsx that type-checks."""
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

import subprocess

import camjs
from rmfake import F, RM, make_film

import engine  # noqa: E402
import follow as FW  # noqa: E402

SET = "refset"


def meas(sid, move="push", zoom=10.0, ease=(0.15, 0.5, 0.85), drift=(20.0, -10.0), reliable=True, t0=0.0, t1=3.0):
    return {"id": f"v01:{sid}", "t0": t0, "t1": t1, "dur": t1 - t0, "move": move, "zoom_pct": zoom,
            "ease": list(ease) if ease else None, "drift_px": list(drift), "reliable": reliable,
            "why_unreliable": None if reliable else "too few corners fit the camera"}


def make_ref(base: Path, shots) -> None:
    p = base / "references" / SET / "profile" / "v01"
    p.mkdir(parents=True)
    (p / "camera.json").write_text(json.dumps({"version": 1, "video": "v01", "shots": shots}))
    (p / "shots.json").write_text(json.dumps({"shots": [{"id": s["id"].split(":")[1], "t0": s["t0"], "t1": s["t1"]} for s in shots]}))
    (base / "references" / SET / "set.json").write_text(json.dumps({"videos": [{"id": "v01", "file": "v01.mp4"}]}))


class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.mkdtemp()
        self.base = Path(self.td)
        self._root = os.environ.get("STUDIO_ROOT")
        os.environ["STUDIO_ROOT"] = self.td
        make_ref(self.base, [meas("S010"), meas("S020", move="pull", zoom=-14.61, ease=(0.38, 1.006, 1.007), drift=(87.0, 12.4)),
                             meas("S030", reliable=False), meas("S040", ease=(-0.3, -0.5, -0.35), drift=(-1177.3, -82.4))])
        self.d = make_film(self.base, "fol", shots=(("S1", 0, 30), ("S2", 30, 60), ("S3", 60, 90)))

    def tearDown(self):
        if self._root is None:
            os.environ.pop("STUDIO_ROOT", None)
        else:
            os.environ["STUDIO_ROOT"] = self._root
        shutil.rmtree(self.td, ignore_errors=True)

    def follow(self, shots, override=None):
        p = self.d / "episode" / "episode.json"
        ep = json.loads(p.read_text())
        ep["follow"] = {"set": SET, "shots": shots, **({"override": override} if override else {})}
        p.write_text(json.dumps(ep))


class Math(unittest.TestCase):
    def test_push_pull_drift_ease(self):
        c = FW.camera_of(meas("S1", zoom=10.39, drift=(22.9, -5.0), ease=(0.134, 0.506, 0.87)))
        self.assertEqual(c["z"], [1.0, 1.1039])
        self.assertEqual((c["px"], c["py"]), (-22.9, 5.0))              # the world moves against the camera window
        self.assertEqual(c["e"], [0.134, 0.506, 0.87])
        p = FW.camera_of(meas("S2", move="pull", zoom=-14.61))
        self.assertAlmostEqual(p["z"][0], round(1 / (1 - 0.1461), 4))    # a pull starts zoomed in: ratio reached
        self.assertEqual(p["z"][1], 1.0)
        self.assertAlmostEqual(p["z"][1] / p["z"][0], 1 - 0.1461, places=4)
        o = FW.camera_of(meas("S3", drift=(-1177.3, -82.4)), {"px": -1177.3, "py": -82.4, "why": "fish"})
        self.assertEqual((o["px"], o["py"]), (-1177.3, -82.4))         # an override is taken as written
        s = FW.camera_of(meas("S4", move="static", zoom=0.1, ease=None, drift=(1.0, 0.0)))
        self.assertEqual(s["z"], [1.0, 1.0])
        self.assertNotIn("e", s)


class Plan(Base):
    def test_shots_own_and_refusals(self):
        self.follow({"S1": {"ref": "v01:S010"}, "S2": {"ref": "v01:S020"}})
        p = FW.plan(self.d)
        self.assertEqual(list(p["shots"]), ["S1", "S2"])
        self.assertEqual(p["own"], ["S3"])                              # an own shot is skipped and listed
        self.assertEqual(p["refused"], {})

    def test_unreliable_refused_unless_override_with_why(self):
        self.follow({"S1": {"ref": "v01:S030"}})
        self.assertIn("unreliable", FW.plan(self.d)["refused"]["S1"])
        self.follow({"S1": {"ref": "v01:S030"}}, {"S1": {"px": 10, "py": 0}})
        self.assertIn("why", FW.plan(self.d)["refused"]["S1"])          # FR-008: no reason, no override
        self.follow({"S1": {"ref": "v01:S030"}}, {"S1": {"px": 10, "py": 0, "why": "  "}})
        self.assertIn("S1", FW.plan(self.d)["refused"])
        self.follow({"S1": {"ref": "v01:S030"}}, {"S1": {"px": 10, "py": 0, "why": "the picture pans left"}})
        p = FW.plan(self.d)
        self.assertEqual(p["refused"], {})
        self.assertEqual(p["shots"]["S1"]["why"], "the picture pans left")
        self.assertEqual(p["shots"]["S1"]["cam"]["px"], 10.0)

    def test_missing_measurement_refused_others_written(self):
        self.follow({"S1": {"ref": "v01:S999"}, "S2": {"ref": "v01:S010"}, "S3": {"ref": "S010"}})
        p = FW.plan(self.d)
        self.assertIn("no camera measurement", p["refused"]["S1"])
        self.assertIn("video", p["refused"]["S3"])
        out = FW.write(self.d, p)
        src = out.read_text()
        self.assertIn("S2: { z: [1.0, 1.1]", src)
        self.assertNotIn("  S1: {", src)

    def test_no_follow_block(self):
        with self.assertRaises(FW.FollowError) as e:
            FW.plan(self.d)
        self.assertEqual(e.exception.exit, 2)


def run_ts(code: str):
    """Bundle code (react and remotion bundled in, from tools/remotion/node_modules) and run it in Node."""
    with tempfile.TemporaryDirectory() as td:
        entry, out = Path(td) / "entry.tsx", Path(td) / "out.mjs"
        entry.write_text(code)
        b = subprocess.run([str(camjs.ESBUILD), str(entry), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}",
                            "--log-level=error"], capture_output=True, text=True, cwd=RM, timeout=120)
        if b.returncode:
            raise RuntimeError(b.stderr)
        r = subprocess.run(["node", str(out)], capture_output=True, text=True, cwd=RM, timeout=120)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout.strip().splitlines()[-1])


@unittest.skipUnless(camjs.available(), "node or esbuild missing (sh bin/studio deps remotion)")
class KitEase(unittest.TestCase):
    def test_ease_ref_through_quarters_and_fallback(self):
        out = run_ts("import { easeRef } from 'KIT/follow';\n"
                        "const e: [number, number, number] = [0.121, 0.164, 0.676];\n"
                        "console.log(JSON.stringify({q: [0, .25, .5, .75, 1].map((v) => easeRef(v, e)),"
                        " bad: easeRef(0.5, [-0.3, -0.5, -0.35]), none: easeRef(0.25)}));".replace("KIT", str(RM / "kit")))
        for got, want in zip(out["q"], [0, 0.121, 0.164, 0.676, 1]):
            self.assertAlmostEqual(got, want, places=9)
        self.assertAlmostEqual(out["bad"], 0.5)                         # unreliable ease: smoothstep
        self.assertAlmostEqual(out["none"], 0.15625)


@unittest.skipUnless((RM / "node_modules" / "typescript").is_dir() and shutil.which("node"), "needs deps remotion")
class Compiles(Base):
    def test_generated_follow_tsx_typechecks(self):
        self.follow({"S1": {"ref": "v01:S010"}, "S2": {"ref": "v01:S020"}})
        FW.write(self.d, FW.plan(self.d))
        (self.d / "episode" / "shots.tsx").write_text(
            "import React from 'react';\nimport { followShot } from './follow';\n"
            "export const S1 = followShot('S1', (t) => <rect width={1920} height={1080} fill='red' opacity={t / 30} />);\n"
            "export const S2 = followShot('S2', () => <rect width={1920} height={1080} fill='blue' />);\n"
            "export const S3 = followShot('S3', () => <g />);\n")
        engine.typecheck(F.load(self.d))


if __name__ == "__main__":
    unittest.main()
