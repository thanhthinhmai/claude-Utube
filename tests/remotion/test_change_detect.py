"""specs/054: a Remotion film sees edits in its own helper files shot by shot, and sound or notes do not make the
picture stale. Fake film from rmfake (no Chrome)."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import rmfake  # noqa: F401  (paths)
from rmfake import F, make_film

import selfcheck as SC
from filmcheck import tiers

sys.path.insert(0, str(rmfake.RM))
import cli  # noqa: E402

HELPERS = """import React from 'react';
import { kf } from '../../engine';

// helpers of the fake film
const drawItem = (k: string) => <rect width={10} />;
export const macro = (k: string) => () => <g>{drawItem(k)}</g>;
export const wide = (s: string) => () => <g />;
export type Mv = { z: number };
"""


class Helpers(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="chg-"))
        self.d = make_film(self.tmp)
        (self.d / "episode" / "helpers.tsx").write_text(HELPERS)
        p = self.d / "episode" / "shots.tsx"
        p.write_text("import React from 'react';\nimport { macro, wide } from './helpers';\n"
                     "export const S1 = macro('a'); // red\nexport const S2 = wide('b'); // blue\n"
                     "export const S3 = macro('c'); // green\n")
        self.doc = lambda: F.load(self.d)
        tiers._FP_CACHE.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, a, b):
        p = self.d / "episode" / "helpers.tsx"
        s = p.read_text()
        self.assertIn(a, s)
        p.write_text(s.replace(a, b))
        tiers._FP_CACHE.clear()

    def changed(self, before):
        after = F.shot_hashes(self.doc())
        return sorted(s for s in after if after[s] != before[s])

    def test_declarations_and_shared(self):
        h = F.helpers(self.doc())
        self.assertEqual(sorted(h["decls"]), ["Mv", "drawItem", "macro", "wide"])
        self.assertEqual(h["deps"]["macro"], {"drawItem"})
        self.assertIn("import { kf }", h["shared"])

    def test_macro_edit_changes_only_its_shots(self):
        doc = self.doc()
        hs, rk, fh = F.shot_hashes(doc), F.reuse_key(doc), F.hashes(doc)["film_hash"]
        self.edit("<g>{drawItem(k)}</g>", "<g opacity={0.5}>{drawItem(k)}</g>")
        self.assertEqual(self.changed(hs), ["S1", "S3"])
        self.assertEqual(F.reuse_key(self.doc()), rk)                 # not a shared change
        self.assertNotEqual(F.hashes(self.doc())["film_hash"], fh)    # the bundle is rebuilt

    def test_private_helper_is_followed(self):
        hs = F.shot_hashes(self.doc())
        self.edit("width={10}", "width={12}")
        self.assertEqual(self.changed(hs), ["S1", "S3"])

    def test_shot_table_does_not_tie_shots_together(self):
        """coin-flip 2026-12-17: shots written in a helper file and a per-shot table (FOLLOW) that names every shot id:
        editing one shot must change that shot only, not every shot reaching the table."""
        (self.d / "episode" / "k01.tsx").write_text(
            "import React from 'react';\n"
            "export const FOLLOW = { S1: { z: 1 }, S2: { z: 2 }, S3: { z: 3 } };\n"
            "export const shot = (k: string, f: any) => () => <g data-z={(FOLLOW as any)[k]?.z}>{f()}</g>;\n"
            "export const K1 = shot('S1', () => <rect width={1} />);\n"
            "export const K2 = shot('S2', () => <rect width={2} />);\n"
            "export const S3 = shot('S3', () => <rect width={3} />);\n")
        p = self.d / "episode" / "shots.tsx"
        p.write_text("import React from 'react';\nimport { K1, K2, S3 as T3 } from './k01';\n"
                     "export const S1 = K1;\nexport const S2 = K2;\nexport const S3 = T3;\n")
        tiers._FP_CACHE.clear()
        hs = F.shot_hashes(self.doc())
        k = self.d / "episode" / "k01.tsx"
        k.write_text(k.read_text().replace("<rect width={3} />", "<rect width={30} />"))
        tiers._FP_CACHE.clear()
        self.assertEqual(self.changed(hs), ["S3"])
        k.write_text(k.read_text().replace("S2: { z: 2 }", "S2: { z: 5 }"))
        tiers._FP_CACHE.clear()
        self.assertEqual(self.changed(hs), ["S1", "S2", "S3"])     # the table itself changed: every shot using it

    def test_wide_edit(self):
        hs = F.shot_hashes(self.doc())
        self.edit("() => <g />;", "() => <g id=\"w\" />;")
        self.assertEqual(self.changed(hs), ["S2"])

    def test_import_line_is_shared(self):
        rk = F.reuse_key(self.doc())
        self.edit("import { kf } from", "import { kf, lerp } from")
        self.assertNotEqual(F.reuse_key(self.doc()), rk)

    def test_new_declaration_is_shared(self):
        rk = F.reuse_key(self.doc())
        self.edit("export type Mv", "export const extra = 1;\nexport type Mv")
        self.assertNotEqual(F.reuse_key(self.doc()), rk)

    def test_comment_is_not_a_use(self):
        # the header lines sit at the end of wide's block (before the next declaration)
        self.edit("export type Mv", "// ===== kind: macro drawItem inserts\n/* drawItem */\nexport type Mv")
        self.assertEqual(F.helpers(self.doc())["deps"]["wide"], set())
        hs = F.shot_hashes(self.doc())
        self.edit("width={10}", "width={13}")
        self.assertEqual(self.changed(hs), ["S1", "S3"])

    def test_selfcheck_stale_only_for_reaching_shots(self):
        doc = self.doc()
        s0 = SC.sigs(doc)
        self.edit("width={10}", "width={11}")
        s1 = SC.sigs(self.doc())
        self.assertEqual(sorted(s for s in s1 if s1[s] != s0[s]), ["S1", "S3"])


class PictureOnly(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="pic-"))
        self.d = make_film(self.tmp)
        ep = self.d / "episode" / "episode.json"
        ep.write_text(json.dumps({"id": "demo", "script": [{"text": "Hello there."}]}))
        tiers._FP_CACHE.clear()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fp(self):
        tiers._FP_CACHE.clear()
        return tiers.fingerprint(self.d)

    def jset(self, name, key, value):
        p = self.d / "episode" / name
        d = json.loads(p.read_text())
        d[key] = value
        p.write_text(json.dumps(d))

    def test_notes_and_sound_keep_the_fingerprint(self):
        fp = self.fp()
        (self.d / "HANDOFF.md").write_text("notes")
        (self.d / "selfcheck.json").write_text("{}")
        (self.d / "public" / "sfx.wav").write_bytes(b"RIFF")
        self.jset("episode.json", "sound", {"events": [["S1", "pop", 0.2]]})
        self.jset("timeline.json", "audio", {"sfx": "demo/sfx.wav", "sfxVol": 0.2})
        self.assertEqual(self.fp(), fp)

    def test_picture_changes_change_it(self):
        fp = self.fp()
        self.jset("episode.json", "script", [{"text": "Hello again."}])
        self.assertNotEqual(self.fp(), fp)
        fp = self.fp()
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("// red", "// blue"))
        self.assertNotEqual(self.fp(), fp)
        fp = self.fp()
        (self.d / "episode" / "words.json").write_text("[]")
        self.assertNotEqual(self.fp(), fp)

    def test_page_films_unchanged(self):
        (self.d / "film.json").write_text(json.dumps({"engine": "page"}))
        fp = self.fp()
        (self.d / "HANDOFF.md").write_text("notes")
        self.assertNotEqual(self.fp(), fp)

    def test_raw_current_ignores_sound(self):
        doc = F.load(self.d)
        raw = F.raw(doc)
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_bytes(b"x")
        rec = {"kind": "render", "scale": 1, "kit_hash": F.hashes(doc)["kit_hash"], "reuse_key": F.reuse_key(doc),
               "segments_key": F.segments_key(doc), "shot_hashes": F.shot_hashes(doc)}
        (raw.parent / "build.json").write_text(json.dumps(rec))
        self.assertTrue(cli._raw_current(F.load(self.d)))
        self.jset("timeline.json", "audio", {"sfx": "demo/sfx.wav", "sfxVol": 0.3})
        self.jset("episode.json", "sound", {"events": []})
        self.assertTrue(cli._raw_current(F.load(self.d)))
        p = self.d / "episode" / "shots.tsx"
        p.write_text(p.read_text().replace("// red", "// blue"))
        self.assertFalse(cli._raw_current(F.load(self.d)))


if __name__ == "__main__":
    unittest.main()
