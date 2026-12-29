"""Tier results, fingerprints, exceptions and the render gate (specs/020 T011, T013 part; FR-009, FR-015, FR-021)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools"))
from filmcheck import report, tiers  # noqa: E402

TMP = Path(__file__).resolve().parent / ".tmp"


def issue(rule, ref, severity="block"):
    return {"tier": None, "ref": ref, "at": 1.0, "rule": rule, "severity": severity, "measure": 1, "limit": 0,
            "text": "", "fix": "", "excepted": None}


class Tiers(unittest.TestCase):
    def setUp(self):
        TMP.mkdir(exist_ok=True)
        self.d = Path(tempfile.mkdtemp(dir=TMP)) / "films" / "f"
        (self.d / "voices").mkdir(parents=True)
        (self.d / "index.html").write_text("<p>a</p>")
        (self.d / "lines.json").write_text("[]")
        (self.d / "voices" / "l01.wav").write_bytes(b"RIFF")
        (self.d / ".check").mkdir()
        (self.d / ".check" / "plan-input.json").write_text(json.dumps({"shots": [{"id": "P01.0", "t0": 0, "t1": 2}]}))

    def test_fingerprint(self):
        a = tiers.fingerprint(self.d)
        v = tiers.fingerprint(self.d, "voice")
        for f in ("qc-exceptions.json", "checks.json", "CHECKS.md", "render.log", "mix.json"):   # 026: mix.json
            (self.d / f).write_text("x")
        (self.d / ".check" / "more.json").write_text("{}")
        (self.d / ".job").write_text("j-1\n")                                   # specs/023: job ids, pyc, compare sheets
        (self.d / "kit" / "sound" / "__pycache__").mkdir(parents=True)
        (self.d / "kit" / "sound" / "__pycache__" / "timing.cpython-312.pyc").write_bytes(b"pyc")
        (self.d / "compare").mkdir(); (self.d / "compare" / "sheet.jpg").write_bytes(b"jpg")
        self.assertEqual(tiers.fingerprint(self.d), a)
        (self.d / "index.html").write_text("<p>bb</p>")   # another size: the cache keys on mtime+size
        self.assertNotEqual(tiers.fingerprint(self.d), a)
        self.assertEqual(tiers.fingerprint(self.d, "voice"), v)            # the page is not part of the voice
        (self.d / "voices" / "l01.wav").write_bytes(b"RIFF2")
        self.assertNotEqual(tiers.fingerprint(self.d, "voice"), v)

    def test_remotion_voice_leaves_shots_out(self):
        """Adding a shot after the voice was approved does not make a Remotion voice stale; a changed line does.
        An approval made with the old fingerprint (whole episode.json) still holds while the file is unchanged."""
        from filmcheck import points
        d = self.d.parent / "rm"
        (d / "episode").mkdir(parents=True); (d / "public").mkdir()
        (d / "film.json").write_text(json.dumps({"engine": "remotion"}))
        (d / "public" / "voice.wav").write_bytes(b"RIFF")
        (d / "episode" / "words.json").write_text("[]"); (d / "SCRIPT.md").write_text("It rains up.")
        ep = {"script": [{"text": "It rains up."}], "voice": {"id": "el:x"}, "shots": [{"id": "S1"}], "edit": []}
        (d / "episode" / "episode.json").write_text(json.dumps(ep))
        v, old = tiers.fingerprint(d, "voice"), tiers.fingerprint(d, "voice", legacy=True)
        report.update(d, lambda x: x.setdefault("reviews", {"on": ["voice"], "approved": {}, "rejected": {}})["approved"]
                      .__setitem__("voice", {"fingerprint": old}))
        self.assertEqual(points.state(d, "voice"), "approved")              # an approval from before still holds
        ep["shots"].append({"id": "S2"}); ep["edit"].append({"shot": "S2", "at": "up"})
        (d / "episode" / "episode.json").write_text(json.dumps(ep, indent=1))
        self.assertEqual(tiers.fingerprint(d, "voice"), v)
        ep["script"][0]["text"] = "It rains down."
        (d / "episode" / "episode.json").write_text(json.dumps(ep))
        self.assertNotEqual(tiers.fingerprint(d, "voice"), v)

    def test_writing_down_the_spoken_lines_keeps_the_voice(self):
        """specs/088: a script that says exactly the spoken words, or another paragraph mark, leaves a Remotion voice
        approved; another word, or another sound, does not. An approval given with the script inside still holds."""
        from filmcheck import points
        d = self.d.parent / "rm2"
        (d / "episode").mkdir(parents=True); (d / "public").mkdir()
        (d / "film.json").write_text(json.dumps({"engine": "remotion"}))
        (d / "public" / "voice.wav").write_bytes(b"RIFF"); (d / "SCRIPT.md").write_text("Bánh đâu cô?")
        (d / "episode" / "words.json").write_text(json.dumps([{"w": w, "s": i, "e": i + 1} for i, w in enumerate(["Bánh…", "đâu", "cô?"])]))
        f = d / "episode" / "episode.json"
        f.write_text(json.dumps({"voice": {"id": "x"}}))
        approve = lambda fp: report.update(d, lambda x: x.setdefault("reviews", {"on": ["voice"], "approved": {}, "rejected": {}})    # noqa: E731
                                           ["approved"].__setitem__("voice", {"fingerprint": fp}))
        approve(tiers.fingerprint(d, "voice"))
        lines = [{"beat": "P01", "text": "Bánh…"}, {"beat": "P01", "text": "Đâu cô?"}]
        f.write_text(json.dumps({"voice": {"id": "x"}, "script": lines}))
        self.assertEqual(points.state(d, "voice"), "approved")              # the lines are only written down
        lines[1]["beat"] = "P02"
        f.write_text(json.dumps({"voice": {"id": "x"}, "script": lines}))
        self.assertEqual(points.state(d, "voice"), "approved")              # a paragraph mark
        lines[1]["text"] = "Đâu chú?"
        f.write_text(json.dumps({"voice": {"id": "x"}, "script": lines}))
        self.assertEqual(points.state(d, "voice"), "stale")                 # a word the voice does not say
        lines[1]["text"] = "Đâu cô?"
        f.write_text(json.dumps({"voice": {"id": "x"}, "script": lines}, indent=2))
        (d / "public" / "voice.wav").write_bytes(b"RIFF2")
        self.assertEqual(points.state(d, "voice"), "stale")                 # another sound
        approve(tiers.fingerprint(d, "voice", legacy="script"))
        self.assertEqual(points.state(d, "voice"), "approved")              # given before specs/088

    def test_exceptions_are_checked(self):
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(self.d, "P99.0", "flat", "why")            # no such shot
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(self.d, "P01.0", "cut_in_sentence", "why")  # not exceptable
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(self.d, "P01.0", "flat", "  ")             # no reason
        with self.assertRaises(tiers.TierError):
            tiers.add_exception(self.d, "P01.0", "flat", "x" * 201)
        self.assertEqual(tiers.add_exception(self.d, "P01.0", "blurred", "a dream, out of focus on purpose")["rule"], "blurred")
        tiers.remove_exception(self.d, "P01.0", "blurred")
        e = tiers.add_exception(self.d, "P01.0", "flat", "title card on purpose")
        self.assertEqual(tiers.load_exceptions(self.d), [e])
        self.assertTrue(tiers.remove_exception(self.d, "P01.0", "flat"))
        self.assertEqual(tiers.load_exceptions(self.d), [])

    def test_exception_recomputes_pass(self):
        fp = tiers.fingerprint(self.d)
        tiers.save_tier(self.d, "shots", tiers.result("shots", [issue("flat", "P01.0")], {}, [], 1.0, fp))
        self.assertFalse(tiers.load_tier(self.d, "shots")["pass"])
        tiers.add_exception(self.d, "P01.0", "flat", "title card on purpose")
        tiers.recompute(self.d)
        r = tiers.load_tier(self.d, "shots")
        self.assertTrue(r["pass"])
        self.assertEqual(r["issues"][0]["excepted"]["reason"], "title card on purpose")
        self.assertEqual(tiers.fingerprint(self.d), fp)
        self.assertIn("title card on purpose", (self.d / "CHECKS.md").read_text())

    def test_gate(self):
        name = self.d.name
        why = tiers.gate(self.d)
        self.assertEqual(len(why), 2)
        self.assertIn(f"sh bin/studio qc plan {name}", why[0])
        fp = tiers.fingerprint(self.d)
        tiers.save_tier(self.d, "plan", tiers.result("plan", [], {}, [], 1.0, fp))
        tiers.save_tier(self.d, "shots", tiers.result("shots", [issue("style_luma", "film", "warn")], {}, [], 1.0, fp))
        why = tiers.gate(self.d)
        self.assertEqual(len(why), 1)
        self.assertIn("accept-style", why[0])
        report.update(self.d, lambda x: x["tiers"]["shots"].update(style_accept={"reason": "night film", "at": "t"}))
        self.assertEqual(tiers.gate(self.d), [])
        (self.d / "index.html").write_text("<p>changed</p>")               # US1 AC4: a changed film is not checked
        self.assertEqual(len(tiers.gate(self.d)), 2)

    def test_render_gate_needs_the_shots_review(self):            # specs/026 T032
        import os
        import subprocess
        fp = tiers.fingerprint(self.d)
        for t in ("plan", "shots"):
            tiers.save_tier(self.d, t, tiers.result(t, [], {}, [], 1.0, fp))
        env = {**os.environ, "STUDIO_ROOT": str(self.d.parent.parent)}
        gate = lambda *x: subprocess.run([sys.executable, str(REPO / "tools" / "filmcheck" / "cli.py"), "render-gate",   # noqa: E731
                                          self.d.name, *x], capture_output=True, text=True, env=env)
        r = gate()
        self.assertEqual(r.returncode, 1)
        self.assertIn("the shots review is not approved", r.stderr)
        from filmcheck import points
        self.assertEqual(points.approve(self.d, "shots")[0], 0)
        self.assertEqual(gate().returncode, 0)
        (self.d / "index.html").write_text("<p>changed again</p>")         # plan and shots stale first, then the review
        self.assertIn("plan check", gate().stderr)
        r = gate("--skip-checks", "a trial render")
        self.assertEqual(r.returncode, 0)

    def test_skip_is_recorded(self):
        tiers.record_skip(self.d, "a test render")
        self.assertEqual(tiers.load_tier(self.d, "render")["skipped_checks"]["reason"], "a test render")


if __name__ == "__main__":
    unittest.main()
