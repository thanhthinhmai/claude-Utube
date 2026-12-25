"""specs/052: a Remotion film saved as a template in my-styles/<name>/, and a new film opened from it."""
import hashlib
import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from rmfake import ROOT, F, make_film  # noqa: F401

import cli  # noqa: E402
import templates as TPL  # noqa: E402

PARTS = """import React from 'react';
import { LOOKS, Look } from '../../engine';

export const SILVER = '#D8E6FF';
export const HERO = LOOKS.pipHood;
export const headOf = (p: { x: number; y: number }) => ({ x: p.x, y: p.y });
export const Teddy: React.FC<{ x: number; y: number }> = ({ x, y }) => <circle cx={x} cy={y} r={9} />;
export const Hall: React.FC<{ t: number }> = ({ t }) => <rect width={t} height={9} />;
export const BigClock: React.FC<{ x: number }> = ({ x }) => <circle cx={x} r={9} />;
export const SELLER: Look = { ...LOOKS.mom, jacket: '#C96A4A' };
"""

SHOTS = """import React from 'react';
import { Teddy, Hall, BigClock, SELLER } from './parts';

export const S1: React.FC = () => <g><BigClock x={1} /></g>;
export const S2: React.FC = () => <g><Hall t={1} /><Teddy x={1} y={2} /></g>;
export const S3: React.FC = () => <g><Teddy x={1} y={2} /><Hero look={SELLER} /></g>;
"""

EPISODE = {"id": "NguHo", "slug": "demo", "topic": "Nếu bạn có thể ngủ hộ?", "title": ["NẾU", "NGỦ HỘ?"], "accent": "NGỦ HỘ",
           "voice": {"engine": "elevenlabs", "id": "abc", "model": "eleven_v3", "settings": {"stability": 0.5}},
           "gaps": {"sentence": 0.3}, "sound": {"moods": {"fun": ["pizzicato", 90], "dark": ["drone", 120]}},
           "chapters": [{"id": "C01", "beat": 1, "title": "Mở", "mood": "fun", "s": 0.0, "e": 1.0},
                        {"id": "C02", "beat": 2, "title": "Luật", "mood": "dark", "s": 1.6, "e": 3.0}],
           "script": [{"chapter": "C01", "text": "Ngày thứ mười một."}], "science": [{"claim": "264 giờ"}],
           "shots": [{"id": "S1"}], "edit": [{"shot": "S1"}], "fx": []}


def md5_tree(d: Path) -> dict:
    return {str(p.relative_to(d)): hashlib.md5(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old, F.ROOT = F.ROOT, self.tmp
        self.film = make_film(self.tmp, "demo")
        ep = self.film / "episode"
        (ep / "parts.tsx").write_text(PARTS)
        (ep / "shots.tsx").write_text(SHOTS)
        (ep / "episode.json").write_text(json.dumps(EPISODE, ensure_ascii=False))
        (ep / "words.json").write_text("[]")
        (ep / "index.tsx").write_text("import { SILVER } from './parts';\nexport const x = SILVER;\n")
        (self.film / "film.json").write_text(json.dumps({"engine": "remotion", "slug": "demo", "fps": 30, "method": "whatif"}))
        (self.film / "selfcheck.json").write_text("{}")
        (self.film / "public" / "voice.wav").write_bytes(b"RIFF0000")
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x180:r=30:d=3", "-pix_fmt", "yuv420p",
                        str(self.film / "demo.mp4")], check=True)

    def tearDown(self):
        F.ROOT = self.old

    def run_cli(self, *argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli.main(list(argv))
        return code, buf.getvalue()


class SaveTest(Base):
    def test_save_keeps_the_frame_of_the_film_only(self):
        m = TPL.save("demo", "night")
        t = self.tmp / "my-styles" / "night"
        style = json.loads((t / "style.json").read_text())
        self.assertEqual(style["source"], "remotion-template")
        self.assertEqual(style["film"], "demo")
        for f in ("STYLE.md", "styleframe.jpg", "remotion/template.json", "remotion/film.json",
                  "remotion/episode/index.tsx", "remotion/episode/parts.tsx", "remotion/episode/episode.json"):
            self.assertTrue((t / f).is_file(), f)
        self.assertEqual(json.loads((t / "remotion" / "film.json").read_text()), {"engine": "remotion", "fps": 30, "method": "whatif"})
        ep = json.loads((t / "remotion" / "episode" / "episode.json").read_text())
        self.assertEqual(set(ep), {"id", "accent", "voice", "gaps", "sound", "fx", "chapters"})
        self.assertEqual(ep["chapters"][0], {"id": "C01", "beat": 1, "title": "Mở", "mood": "fun"})
        files = [p.name for p in t.rglob("*") if p.is_file()]
        for bad in (".wav", ".mp4"):
            self.assertFalse([f for f in files if f.endswith(bad)], bad)
        for bad in ("shots.tsx", "timeline.json", "words.json", "selfcheck.json"):
            self.assertNotIn(bad, files)                                                     # SC-003
        self.assertEqual(len(m["parts"]), 7)                                                 # SC-001: every export
        kinds = {p["name"]: p["kind"] for p in m["parts"]}
        self.assertEqual(kinds["Teddy"], "component")
        self.assertEqual(kinds["SELLER"], "look")
        self.assertEqual(kinds["headOf"], "helper")
        self.assertEqual(kinds["SILVER"], "value")
        self.assertEqual(kinds["HERO"], "look")
        rows = {r["shot"]: r["names"] for r in m["preview"]}
        self.assertEqual(rows, {"S1": ["BigClock"], "S2": ["Teddy", "Hall"], "S3": ["SELLER"]})
        for r in m["preview"]:
            self.assertTrue((t / r["file"]).is_file())
        self.assertEqual(m["moods"], ["dark", "fun"])
        self.assertEqual(m["chapters"], 2)
        self.assertIn("`Teddy`", (t / "STYLE.md").read_text())

    def test_refusals_and_force(self):
        before = md5_tree(self.film)
        TPL.save("demo", "night")
        self.assertEqual(md5_tree(self.film), before)                                        # FR-007
        with self.assertRaises(F.RmError):
            TPL.save("demo", "night")
        TPL.save("demo", "night", force=True)
        learned = self.tmp / "my-styles" / "dusk"
        learned.mkdir()
        (learned / "style.json").write_text(json.dumps({"slug": "dusk", "source": "learned"}))
        (learned / "STYLE.md").write_text("mine")
        for force in (False, True):
            with self.assertRaises(F.RmError):                                               # FR-010
                TPL.save("demo", "dusk", force=force)
        self.assertEqual((learned / "STYLE.md").read_text(), "mine")
        self.assertEqual(sorted(p.name for p in learned.iterdir()), ["STYLE.md", "style.json"])
        (self.film / "film.json").write_text(json.dumps({"engine": "page"}))
        with self.assertRaises(F.RmError):
            TPL.save("demo", "other")
        self.assertFalse([p for p in (self.tmp / "my-styles").iterdir() if p.name.startswith(".")])

    def test_a_film_with_blender_backgrounds_is_not_saved(self):
        (self.film / "episode" / "plates.ts").write_text("")                                 # specs/085 FR-012
        with self.assertRaises(F.RmError) as e:
            TPL.save("demo", "night")
        self.assertIn("Blender backgrounds", e.exception.message)
        self.assertFalse((self.tmp / "my-styles" / "night").exists())

    def test_no_parts_no_master_and_static_files(self):
        (self.film / "episode" / "parts.tsx").unlink()
        (self.film / "demo.mp4").unlink()
        (self.film / "episode" / "index.tsx").write_text("const a = staticFile('bg.png');\n")
        m = TPL.save("demo", "plain")
        self.assertEqual(m["parts"], [])
        self.assertEqual(m["preview"], [])
        self.assertTrue(any("no master and no build stills" in w for w in m["warnings"]))
        self.assertTrue(any("bg.png" in w for w in m["warnings"]))
        t = self.tmp / "my-styles" / "plain"
        self.assertFalse((t / "styleframe.jpg").exists())
        self.assertFalse((t / "remotion" / "episode" / "parts.tsx").exists())


class PackTest(Base):
    def test_pack_without_master_uses_build_stills(self):
        (self.film / "demo.mp4").unlink()
        st = self.film / "out" / ".stills"
        st.mkdir(parents=True)
        for s in ("S1", "S2"):                       # S3 has no still: a warning, the others still make the preview
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=red:s=480x270", "-frames:v", "1",
                            str(st / f"{s}.png")], check=True)
        m = TPL.save("demo", "pack")
        self.assertEqual([r["shot"] for r in m["preview"]], ["S1", "S2"])
        self.assertTrue(any("S3" in w for w in m["warnings"]))
        self.assertTrue((self.tmp / "my-styles" / "pack" / "styleframe.jpg").is_file())


class NewTest(Base):
    def test_new_from_template(self):
        TPL.save("demo", "night")
        t = self.tmp / "my-styles" / "night"
        before = md5_tree(t)
        d = TPL.new_from("fresh", "night")
        self.assertEqual(md5_tree(t), before)                                                # FR-007
        fj = json.loads((d / "film.json").read_text())
        self.assertEqual((fj["slug"], fj["method"], fj["engine"], fj["template"]), ("fresh", "whatif", "remotion", "night"))
        self.assertEqual((d / "episode" / "parts.tsx").read_text(), PARTS)
        self.assertEqual((d / "episode" / "index.tsx").read_text(), (self.film / "episode" / "index.tsx").read_text())
        ep = json.loads((d / "episode" / "episode.json").read_text())
        self.assertEqual((ep["slug"], ep["id"], ep["voice"]["id"]), ("fresh", "NguHo", "abc"))
        self.assertNotIn("script", ep)
        self.assertEqual(json.loads((d / "episode" / "timeline.json").read_text())["slug"], "fresh")
        self.assertEqual((d / "episode" / "shots.tsx").read_text(), (ROOT / "tools" / "remotion" / "template" / "episode" / "shots.tsx").read_text())
        with self.assertRaises(F.RmError):
            TPL.new_from("fresh", "night")
        with self.assertRaises(F.RmError) as e:
            TPL.new_from("other", "nope")
        self.assertIn("night", e.exception.message)

    def test_list_and_cli(self):
        code, out = self.run_cli("template", "save", "demo", "night")
        self.assertEqual(code, 0, out)
        self.assertIn("my-styles/night/", out)
        learned = self.tmp / "my-styles" / "dusk"
        learned.mkdir()
        (learned / "style.json").write_text(json.dumps({"slug": "dusk", "source": "learned"}))
        rows = TPL.list_()
        self.assertEqual([(r["name"], r["source"], r["parts"], r["chapters"]) for r in rows], [("night", "demo", 7, 2)])
        code, out = self.run_cli("template", "list")
        self.assertIn("night  from demo", out)
        code, out = self.run_cli("new", "fresh", "--template", "night")
        self.assertEqual(code, 0, out)
        self.assertTrue((self.tmp / "films" / "fresh" / "episode" / "parts.tsx").is_file())
        self.assertEqual(self.run_cli("new", "fresh2", "--template", "night", "--whatif")[0], 2)



KINDS = """import React from 'react';
import { BD } from './parts';
// the calm camera
export const Move = () => null;
export type Mv = { z?: [number, number] };
const inner = 1;
export function cu() { return inner; }
export { inner as hidden };
"""
INSERTS = "import { staticFile } from 'remotion';\nexport const macro = () => staticFile('demo/tick.png');\n"


class HelpersTest(Base):
    """specs/055: helper files and the sound kit travel; per-shot sound events do not."""

    def setUp(self):
        super().setUp()
        ep = self.film / "episode"
        (ep / "kinds.tsx").write_text(KINDS)
        (ep / "inserts.tsx").write_text(INSERTS)
        doc = json.loads((ep / "episode.json").read_text())
        doc["sound"] = {**doc["sound"], "clips": {"door": "sfx/door.wav"}, "levels": {"sfx": 0.3},
                        "music": {"clip": "bed_demo"}, "events": [["S1", "door", 0.2]]}
        (ep / "episode.json").write_text(json.dumps(doc, ensure_ascii=False))

    def test_save_and_new(self):
        m = TPL.save("demo", "night")
        t = self.tmp / "my-styles" / "night" / "remotion" / "episode"
        self.assertEqual((t / "kinds.tsx").read_text(), KINDS)
        self.assertEqual((t / "inserts.tsx").read_text(), INSERTS)
        self.assertFalse((t / "shots.tsx").exists())
        self.assertEqual(m["helpers"], [{"file": "inserts.tsx", "exports": ["macro"]},
                                        {"file": "kinds.tsx", "exports": ["Move", "Mv", "cu", "hidden"]}])
        self.assertTrue(any("inserts.tsx" in w and "demo/tick.png" in w for w in m["warnings"]))
        snd = json.loads((t / "episode.json").read_text())["sound"]
        self.assertNotIn("events", snd)
        self.assertEqual(set(snd), {"moods", "clips", "levels", "music"})
        md = (self.tmp / "my-styles" / "night" / "STYLE.md").read_text()
        self.assertIn("`kinds.tsx`", md)
        self.assertIn("`Move`", md)
        d = TPL.new_from("fresh", "night")
        self.assertEqual((d / "episode" / "kinds.tsx").read_text(), KINDS)
        self.assertEqual((d / "episode" / "inserts.tsx").read_text(), INSERTS)
        self.assertNotIn("events", json.loads((d / "episode" / "episode.json").read_text())["sound"])

    def test_preview_follows_helpers(self):
        ep = self.film / "episode"
        (ep / "inserts.tsx").write_text("import { Hall } from './parts';\nconst room = () => <Hall t={1} />;\n"
                                        "export const macro = () => () => room();\n")
        (ep / "shots.tsx").write_text(SHOTS.replace("export const S1: React.FC = () => <g><BigClock x={1} /></g>;",
                                                    "import { macro } from './inserts';\nexport const S1 = macro();"))
        m = TPL.save("demo", "night")
        rows = {r["shot"]: r["names"] for r in m["preview"]}
        self.assertEqual(rows["S1"], ["Hall", "macro"])              # Hall reached through macro → room; the kind macro

    def test_force_resave_drops_old_helpers(self):
        TPL.save("demo", "night")
        (self.film / "episode" / "inserts.tsx").unlink()
        m = TPL.save("demo", "night", force=True)
        t = self.tmp / "my-styles" / "night" / "remotion" / "episode"
        self.assertFalse((t / "inserts.tsx").exists())
        self.assertEqual([h["file"] for h in m["helpers"]], ["kinds.tsx"])


class CameraNoteTest(Base):
    """specs/065: a template whose index.tsx switches the 3D camera on says so in STYLE.md (and rewrite_md redoes it)."""
    def test_camera_section(self):
        line = "withCam(film, ep, { auto: true, volume: true, light: { az: 300, el: 40 } });"
        idx = self.film / "episode" / "index.tsx"
        TPL.save("demo", "flatcam")
        md = self.tmp / "my-styles" / "flatcam" / "STYLE.md"
        self.assertNotIn("Máy quay 3D", md.read_text())
        idx.write_text(idx.read_text() + "import { withCam } from '../../engine/cam';\n" + line + "\n")
        TPL.save("demo", "flatcam", force=True)
        self.assertIn("## Máy quay 3D", md.read_text())
        self.assertIn(line, md.read_text())
        md.write_text("x")
        TPL.rewrite_md("flatcam")
        self.assertIn(line, md.read_text())


import os  # noqa: E402
import shutil  # noqa: E402


@unittest.skipUnless((ROOT / "tools" / "remotion" / "node_modules" / "@remotion" / "renderer").is_dir() and shutil.which("node"),
                     "Remotion not installed (sh bin/studio deps remotion)")
class CameraTemplateReal(unittest.TestCase):
    """SC-010: a film opened from the bright-life template has the 3D camera on and builds (types and stills)."""
    NAME = "rmtest-cam"

    def setUp(self):
        self.d = ROOT / "films" / self.NAME
        shutil.rmtree(self.d, ignore_errors=True)
        self.env = {**os.environ, "STUDIO_RM_BROWSER": "", "STUDIO_RM_GL": "swangle"}

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_new_from_bright_life_has_the_camera_and_builds(self):
        st = lambda *a: subprocess.run(["sh", str(ROOT / "bin" / "studio"), "remotion", *a], capture_output=True, text=True, env=self.env)
        r = st("new", self.NAME, "--template", "bright-life")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex((self.d / "episode" / "index.tsx").read_text(), r"(?m)^withCam\(.*auto: true.*volume: true")
        r = st("build", self.NAME, "--cpu")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("types: ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
