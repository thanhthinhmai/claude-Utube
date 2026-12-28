"""specs/087 T006: what a set script of a job may not say (tools/blender/safeset.py), and that the sets we have still pass."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests" / "remotion"), str(ROOT / "tools" / "remotion")]

import stagefaults  # noqa: E402
from blender import safeset  # noqa: E402
from blender.config import BlenderError  # noqa: E402

BAD = {
    "import": "import os",
    "import inside": "def build(k, variant):\n    from os import system",
    "open": "x = open('/etc/passwd')",
    "exec": "exec('1')",
    "eval": "eval('1')",
    "dunder import": "__import__('os')",
    "builtins": "__builtins__",
    "another name for it": "f = open\nf('x')",
    "in a list": "[open][0]('x')",
    "as a default": "def g(f=open):\n    f('x')",
    "class of a number": "(1).__class__.__mro__",
    "class of the kit": "def build(k, v):\n    k.__class__",
    "globals of a function": "def g():\n    pass\ng.__globals__",
    "module behind the kit": "def build(k, v):\n    k.bpy.ops",
    "operators": "def build(k, v):\n    k.box.ops",
    "getattr": "def build(k, v):\n    getattr(k, '__class__')",
    "getattr with a made word": "def build(k, v):\n    getattr(k, 'bp' + 'y')",
    "getattr passed on": "g = getattr\ng(1, 'x')",
    "getattr in a map": "def build(k, v):\n    list(map(getattr, [k], ['bpy']))",
    "vars": "vars()",
    "globals": "globals()['x']",
    "type": "type('x', (), {})",
    "format of a string": "'{0.__class__}'.format(1)",
    "in an f-string": "f'{(1).__class__}'",
    "a class": "class A:\n    pass",
    "with": "with x:\n    pass",
    "match": "match 1:\n    case int(real=x):\n        pass",
    "a file of Blender": "def build(k, v):\n    k.box().data.filepath = 'x'",
    "a driver": "def build(k, v):\n    k.box().driver_add('location')",
    "a builtin given a value": "open = open\nopen('x')",
    "a builtin as an argument": "def g(open=1):\n    open('x')",
    "getattr renamed": "getattr = 1",
    "generator frames": "(x for x in [1]).gi_frame",
    "input": "input()",
    "breakpoint": "breakpoint()",
    "not Python": "def build(:",
    "null bytes": "x = 1\0",
}


class SafeSet(unittest.TestCase):
    def test_refused(self):
        for name, src in BAD.items():
            with self.subTest(name):
                self.assertTrue(safeset.problems(src))

    def test_the_line_is_named(self):
        with self.assertRaises(BlenderError) as e:
            safeset.check("def build(k, variant):\n    pass\n\nimport os\n", "yard")
        self.assertEqual("unsafe_set", e.exception.code)
        self.assertIn("blender/sets/yard", e.exception.message)
        self.assertIn("line 4: import", e.exception.message)

    def test_our_sets_pass(self):
        sets = {"room of the tests": stagefaults.SET}
        for d in ("tools/remotion/template", "tools/remotion/template-stage", "tests"):
            sets.update({str(p): p.read_text() for p in (ROOT / d).rglob("blender/sets/*.py")})
        for name, src in sets.items():
            with self.subTest(name):
                self.assertEqual([], safeset.problems(src))


class Trust(unittest.TestCase):
    """In a chat a set runs with the owner's rights: an unsafe one only after they said so, and only that text."""

    def test_only_what_the_owner_trusts(self):
        import os
        import tempfile
        from unittest import mock
        from blender import cli
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "films" / "st" / "blender" / "sets" / "room.py"
            p.parent.mkdir(parents=True)
            text = "class A:\n    pass\n\ndef build(k, variant):\n    pass\n"
            p.write_text(text)
            env = {"STUDIO_TRUSTED_SETS": d + "/t.json", "STUDIO_ROOT": d}
            with mock.patch.dict(os.environ, env):
                os.environ.pop("STUDIO_JOB", None)
                with self.assertRaisesRegex(BlenderError, "blender trust st room"):
                    safeset.guard(text, "room", "st")
                with mock.patch.dict(os.environ, {"STUDIO_JOB": "j-1"}):
                    self.assertNotEqual(0, cli.main(["trust", "st", "room"]))
                self.assertFalse(safeset.trusted(text))
                self.assertEqual(0, cli.main(["trust", "st", "room"]))
                safeset.guard(text, "room", "st")
                with self.assertRaises(BlenderError):
                    safeset.guard(text + "import os\n", "room", "st")
                with self.assertRaises(BlenderError):
                    safeset.check(text, "room")                          # the app's core never asks that list

if __name__ == "__main__":
    unittest.main()
