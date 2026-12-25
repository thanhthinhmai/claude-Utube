"""specs/085 T019, SC-008: a point of a Blender set is in the drawn picture where at() of kit/plate.tsx says, to 2 px.
Real Blender and GPU (about 20 s); skipped on a machine without them, or with STUDIO_TEST_NO_BLENDER=1."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools" / "remotion")]

import film as F  # noqa: E402
import plates  # noqa: E402
from blender import config, views  # noqa: E402

MARKS = [(-2.2, 1.0, 0.4), (-0.7, 0.2, 1.9), (0.0, 1.5, 0.1), (1.1, -0.4, 1.2), (2.6, 2.0, 2.4)]
COLOURS = ["#ff0000", "#00ff00", "#0000ff", "#ffff00", "#ff00ff"]
SET = f'''
MARKS, COLOURS = {MARKS!r}, {COLOURS!r}


def views(v):
    cam = dict(loc=(0.6, -5.5, 1.5), look=(0.1, 1.0, 1.2), lens=30, samples=4)
    v.view("still", **cam)
    v.view("exact", **cam, over=1.0)
    v.view("move", **cam, over=1.0, move=dict(loc=(-0.8, -4.6, 1.9), look=(0.3, 1.0, 1.1), ease="inout"), shots=["S1"])
    v.view("wide", **cam, over=1.15, move=dict(loc=(-0.8, -4.6, 1.9), ease="linear"), shots=["S1"])


def build(k, variant=None):
    for p, c in zip(MARKS, COLOURS):
        k.ball(p, 0.05, k.mat(c, emit=1.0))
'''
AT = """import {{ at }} from {plate};
const job = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(job.map(([v, t, p]: any) => at(v, t, p[0], p[1], p[2]))));"""


def blender() -> bool:
    if os.environ.get("STUDIO_TEST_NO_BLENDER") or os.environ.get("STUDIO_BLENDER_FAKE"):
        return False
    try:
        s = config.settings()
        config.check(s)
        return s["kind"] != "fake"
    except Exception:  # noqa: BLE001
        return False


def centre(pic: Path, colour: str):
    """The middle of the marker of that colour, in pixels of the picture."""
    import numpy as np
    from PIL import Image
    a = np.asarray(Image.open(pic).convert("RGB")).astype(float)
    want = np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) > 127
    w = np.where(((a > 110) == want).all(axis=2), 1.0, 0.0)
    ys, xs = np.nonzero(w)
    if len(xs):                                            # the edge of another mark can have a few pixels of this colour
        near = np.hypot(xs - np.median(xs), ys - np.median(ys)) < 60
        xs, ys = xs[near], ys[near]
    return (xs.mean() + 0.5, ys.mean() + 0.5, len(xs)) if len(xs) else None


@unittest.skipUnless(blender() and (ROOT / "tools" / "remotion" / "node_modules" / "esbuild").exists(), "needs a real Blender and the Remotion packages")
class Projection(unittest.TestCase):
    def test_marks_are_where_at_says(self):
        tmp = Path(tempfile.mkdtemp(prefix="projection-"))
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        d = tmp / "films" / f"projection-test-{os.getpid()}"
        shutil.copytree(ROOT / "tools" / "remotion" / "template" / "episode", d / "episode")
        (d / "film.json").write_text(json.dumps({"engine": "remotion", "slug": d.name, "fps": 30}))
        (d / "episode" / "timeline.json").write_text(json.dumps({"slug": d.name, "title": "T", "fps": 30, "total": 6, "fx": [], "audio": {},
            "segments": [{"shot": "S1", "a": 0, "b": 6, "t0": 3, "t1": 9}], "shots": [{"id": "S1", "size": "wide", "key": 0, "len": 6, "first": 0}]}))
        (d / "blender" / "sets").mkdir(parents=True)
        (d / "blender" / "sets" / "marks.py").write_text(SET)
        doc = F.load(d)
        self.addCleanup(lambda: shutil.rmtree(views.local.work_root(config.settings(), d) / d.name, ignore_errors=True))
        views.make(doc, say=lambda m: None)
        have = plates.read(doc)
        jobs = [(v, v["from"] + i, p, c, plates.file_of(doc, s)) for v in have.values() for i, s in enumerate(v["src"]) for p, c in zip(MARKS, COLOURS)]
        self.assertEqual(len(jobs), (1 + 1 + 6 + 6) * 5)
        ts = tmp / "at.ts"
        ts.write_text(AT.format(plate=json.dumps(str(ROOT / "tools" / "remotion" / "kit" / "plate.tsx"))))
        nm = ROOT / "tools" / "remotion" / "node_modules"
        subprocess.run([str(nm / ".bin" / "esbuild"), str(ts), "--bundle", "--platform=node", f"--outfile={tmp / 'at.js'}", "--log-level=error"],
                       check=True, env={**os.environ, "NODE_PATH": str(nm)})
        r = subprocess.run(["node", str(tmp / "at.js")], input=json.dumps([j[:3] for j in jobs]), capture_output=True, text=True, check=True)
        worst = 0.0
        for (v, t, p, c, pic), at in zip(jobs, json.loads(r.stdout)):
            m = centre(pic, c)
            self.assertIsNotNone(m, f"{v['id']} t={t}: the {c} mark is not in the picture")
            x, y = m[0] - (v["w"] - v["w"] / v["over"]) / 2, m[1] - (v["h"] - v["h"] / v["over"]) / 2
            worst = max(worst, ((x - at["x"]) ** 2 + (y - at["y"]) ** 2) ** 0.5)
            self.assertAlmostEqual((4 * m[2] / 3.14159) ** 0.5 / at["s"], 0.1, delta=0.012, msg=f"{v['id']} {c}: size")
        print(f"\nat() against Blender: {len(jobs)} marks, worst {worst:.2f} px", file=sys.stderr)
        self.assertLessEqual(worst, 2.0)


if __name__ == "__main__":
    unittest.main()
