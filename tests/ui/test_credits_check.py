"""credits-check.py (specs/016 T008, SC-005): parts of a core compared with CREDITS, on a fake core tree."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("credits_check", REPO / "desktop" / "core-build" / "credits-check.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

NAMED = "\n".join(f"- {n} stuff" for n in cc.NAMED) + "\n- Debian packages of the core\n"


class CreditsCheck(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="core."))
        d = self.root / "tools/.venv/lib/python3.12/site-packages/Foo_Bar-1.0.dist-info"
        d.mkdir(parents=True)
        (d / "METADATA").write_text("Name: Foo_Bar\nLicense-Expression: MIT\n")
        n = self.root / "lib/lemo-opuscar/node_modules/@sc/pkg"
        n.mkdir(parents=True)
        (n / "package.json").write_text(json.dumps({"name": "@sc/pkg", "license": "ISC"}))
        s = self.root / "sys"
        (s / "var/lib/dpkg").mkdir(parents=True)
        (s / "var/lib/dpkg/status").write_text("Package: bash\n\nPackage: libfoo:amd64\n")
        (s / "usr/share/doc/bash").mkdir(parents=True)
        (s / "usr/share/doc/bash/copyright").write_text("GPL")

    def test_missing_then_complete(self):
        r = cc.check(self.root, self.root / "sys", "- Python only\n")
        self.assertIn("Node.js", r["named"])
        self.assertEqual(r["pip"], [("Foo_Bar", "MIT")])
        self.assertEqual(r["npm"], [("@sc/pkg", "ISC")])
        self.assertEqual(r["dpkg"], ["libfoo:amd64"])
        (self.root / "sys/usr/share/doc/libfoo").mkdir(parents=True)
        (self.root / "sys/usr/share/doc/libfoo/copyright").write_text("MIT")
        r = cc.check(self.root, self.root / "sys", NAMED + "- foo-bar (MIT)\n- @sc/pkg (ISC)\n")
        self.assertFalse(any(r.values()), r)

    def test_real_credits_names_every_part(self):
        text = (REPO / "CREDITS").read_text()
        self.assertEqual(cc.check(self.root, None, text)["named"], [])


class FastPathBundle(unittest.TestCase):
    """specs/083 T016: the Windows app's studio-ff bundle ships no GPL part and is named in CREDITS."""
    def manifest(self, **kw):
        m = Path(tempfile.mkdtemp(prefix="ffm.")) / "ff-manifest.json"
        lock = json.loads((REPO / "tools" / "fframes" / "bundle.lock").read_text())
        m.write_text(json.dumps({"ffmpeg": lock["name"], "files": {"studio-ff.exe": "a", "avcodec-63.dll": "b"},
                                 "licences": {"studio-ff.exe": "MIT", "avcodec-63.dll": "LGPL-3.0-or-later"}, **kw}))
        return m

    def test_real_credits_pass(self):
        self.assertEqual(cc.ff_bundle(self.manifest(), (REPO / "CREDITS").read_text()), [])

    def test_gpl_and_unnamed_fail(self):
        text = (REPO / "CREDITS").read_text()
        bad = cc.ff_bundle(self.manifest(licences={"studio-ff.exe": "MIT", "avcodec-63.dll": "GPL-3.0"}), text)
        self.assertTrue(any("GPL-3.0 may not be shipped" in b for b in bad))
        bad = cc.ff_bundle(self.manifest(licences={"studio-ff.exe": "MIT"}), text)
        self.assertIn("avcodec-63.dll: no licence named", bad)
        self.assertTrue(cc.ff_bundle(self.manifest(), "- nothing\n"))
