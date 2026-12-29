"""qc tiers, shots.json and Fix with Claude for Remotion films (specs/044 T028–T033)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

import rmfake  # noqa: F401  (paths)
from rmfake import F, ROOT, make_film

from filmcheck import plancheck, rmfilm, shotsexport, tiers  # noqa: E402

WORDS = [{"w": "The", "s": 0.1, "e": 0.3, "p": "", "b": 0}, {"w": "snow", "s": 0.3, "e": 0.8, "p": ".", "b": 0},
         {"w": "Then", "s": 1.6, "e": 1.9, "p": "", "b": 1}, {"w": "dark", "s": 1.9, "e": 2.6, "p": ".", "b": 1}]


class QcBridge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = make_film(Path(self.tmp.name))
        ep = json.loads((self.d / "episode" / "episode.json").read_text())
        ep["script"] = [{"beat": "cold open", "text": "The snow."}, {"beat": "cold open", "text": "Then dark."}]
        (self.d / "episode" / "episode.json").write_text(json.dumps(ep))
        (self.d / "episode" / "words.json").write_text(json.dumps(WORDS))

    def tearDown(self):
        self.tmp.cleanup()

    def test_shots_from_timeline(self):
        self.assertEqual([(s["id"], s["t0"], s["t1"]) for s in rmfilm.shots(self.d)],
                         [("S1", 0.0, 1.0), ("S2", 1.0, 2.0), ("S3", 2.0, 3.0)])
        self.assertEqual(tiers.shot_ids(self.d), {"S1", "S2", "S3"})

    def test_plan_input_and_narration(self):
        inp = plancheck.read_input(self.d, None, tiers.fingerprint(self.d))
        self.assertEqual(inp["engine"], "remotion")
        self.assertAlmostEqual(inp["dur"], 3.0)
        self.assertEqual(len(inp["shots"]), 3)
        from filmcheck import qc
        nar = qc.load_narration(self.d)
        self.assertEqual([ln["id"] for ln in nar["lines"]], ["b000", "b001"])
        self.assertAlmostEqual(nar["lines"][1]["words"][0][1], 1.6)      # absolute seconds again
        self.assertEqual(nar["lines"][0]["para"], "cold open")

    def test_narration_without_beat_index(self):
        """wi voice.py writes words without "b": beats come from the script's word counts."""
        (self.d / "episode" / "words.json").write_text(json.dumps([{k: v for k, v in w.items() if k != "b"} for w in WORDS]))
        rmfilm.write_narration(self.d)
        from filmcheck import qc
        nar = qc.load_narration(self.d)
        self.assertEqual([ln["id"] for ln in nar["lines"]], ["b000", "b001"])
        self.assertAlmostEqual(nar["lines"][1]["at"], 1.6)

    def test_fingerprint_skips_stage(self):
        fp = tiers.fingerprint(self.d)
        (self.d / ".rm").mkdir()
        (self.d / ".rm" / "x.ts").write_text("x")
        tiers._FP_CACHE.clear()
        self.assertEqual(tiers.fingerprint(self.d), fp)

    def test_final_cuts_from_timeline(self):
        """T052: tier 4 takes the cuts from timeline.json even when the tier 1 input is stale (no scene detection)."""
        from filmcheck import qc
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3",
                        "-f", "lavfi", "-i", "sine=f=440:d=3", "-shortest", "-pix_fmt", "yuv420p",
                        str(self.d / f"{self.d.name}.mp4")], check=True)
        rmfilm.write_narration(self.d)
        m = qc.measure(self.d)["measures"]
        self.assertEqual(m.get("cuts"), [1.0, 2.0])
        self.assertEqual(m.get("cuts_from"), "shot list (tier 1)")

    def test_shots_export(self):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3",
                        "-pix_fmt", "yuv420p", str(self.d / f"{self.d.name}.mp4")], check=True)
        code, lines = shotsexport.export(self.d)
        self.assertEqual(code, 0, lines)
        doc = json.loads((self.d / "shots.json").read_text())
        self.assertEqual(doc["source"], "timeline")
        self.assertEqual([r[3] for r in doc["shots"]], ["S1", "S2", "S3"])


class ReviewPoints(unittest.TestCase):
    """specs/044 T046–T049: Voice and Mix points, the poster and the shots.json source of a Remotion film."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = make_film(Path(self.tmp.name))
        ep = json.loads((self.d / "episode" / "episode.json").read_text())
        ep["script"] = [{"beat": "a", "text": "The snow."}, {"beat": "a", "text": "Then dark."}]
        (self.d / "episode" / "episode.json").write_text(json.dumps(ep))
        (self.d / "episode" / "words.json").write_text(json.dumps(WORDS))
        tiers._FP_CACHE.clear()

    def tearDown(self):
        self.tmp.cleanup()

    def _wav(self, p):
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=3", str(p)], check=True)

    def test_voice_point(self):
        from filmcheck import points, voicecheck
        self.assertFalse(points.reached(self.d, "voice"))
        self._wav(self.d / "public" / "voice.wav")
        self.assertTrue(points.reached(self.d, "voice"))
        self.assertEqual([p.name for p in tiers._files(self.d, "voice")], ["voice.wav", "words.json", "episode.json"])
        self.assertTrue(voicecheck.run(self.d)["pass"])
        self.assertEqual(points.checks_pass(self.d, "voice"), [])
        bad = WORDS[:2] + [dict(WORDS[2], s=2.5, e=2.7), dict(WORDS[3], s=3.6, e=3.9)]   # 1.6 s pause inside b1
        (self.d / "episode" / "words.json").write_text(json.dumps(bad))
        self.assertTrue(points.checks_pass(self.d, "voice"))            # the check ran on another voice
        res = voicecheck.run(self.d)
        self.assertFalse(res["pass"])
        self.assertEqual([i["rule"] for i in res["issues"]], ["pause_in_line"])
        ref = res["issues"][0]["ref"]
        with mock.patch.dict(os.environ, {"STUDIO_JOB": "j-1"}):        # the owner's word only, never a job's
            self.assertRaises(tiers.TierError, tiers.add_exception, self.d, ref, "pause_in_line", "wanted")
        self.assertRaises(tiers.TierError, tiers.add_exception, self.d, "b999", "pause_in_line", "wanted")
        with mock.patch.dict(os.environ):
            os.environ.pop("STUDIO_JOB", None)
            tiers.add_exception(self.d, ref, "pause_in_line", "wanted")
        tiers.recompute(self.d)
        self.assertEqual(points.checks_pass(self.d, "voice"), [])
        self.assertTrue(voicecheck.run(self.d)["pass"])                 # and it holds in a new run

    def test_mix_point(self):
        from filmcheck import points
        self.assertFalse(points.reached(self.d, "mix"))
        (self.d / "out").mkdir()
        self._wav(self.d / "public" / "voice.wav")
        fin = self.d / "out" / "demo-final.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3",
                        "-pix_fmt", "yuv420p", str(fin)], check=True)
        self.assertTrue(points.reached(self.d, "mix"))
        self.assertEqual(points.checks_pass(self.d, "mix"), ["out/report.json has no loudness"])
        (self.d / "out" / "report.json").write_text(json.dumps({"lufs": -14.2}))
        self.assertEqual(points.checks_pass(self.d, "mix"), [])
        fp = points.fingerprint(self.d, "mix")
        os.utime(self.d / "public" / "voice.wav", (fin.stat().st_mtime + 5,) * 2)
        self.assertIn("render again", points.checks_pass(self.d, "mix")[0])
        (self.d / "out" / "report.json").write_text(json.dumps({"lufs": -13.0}))
        self.assertNotEqual(points.fingerprint(self.d, "mix"), fp)

    def test_poster(self):
        import cli
        doc = F.load(self.d)
        self.assertIsNone(cli.poster(doc))                          # no master yet
        F.final(doc).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3",
                        "-pix_fmt", "yuv420p", str(F.final(doc))], check=True)
        self.assertEqual(cli.poster(doc), self.d / "poster.jpg")
        self.assertTrue((self.d / "poster.jpg").stat().st_size > 0)
        self.assertIsNone(cli.poster(doc))                          # an existing poster is kept

    def test_qc_keeps_source(self):
        from filmcheck import qc
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=320x180:r=30:d=3",
                        "-pix_fmt", "yuv420p", str(self.d / f"{self.d.name}.mp4")], check=True)
        (self.d / "out").mkdir(exist_ok=True)
        (self.d / "out" / "shots.json").write_text(json.dumps(shotsexport.doc_from(rmfilm.marks(self.d), 3.0, 30,
                                                                                     "demo.mp4", "timeline")))
        line = qc.film_shots(self.d, None)
        self.assertEqual(json.loads((self.d / "shots.json").read_text())["source"], "timeline", line)


class PaidVoiceGate(unittest.TestCase):
    """specs/044 T050: wi voice never reaches ElevenLabs without --yes; only the Kokoro voice runs without it."""
    def test_gate(self):
        import argparse
        import cli
        with tempfile.TemporaryDirectory() as t:
            d = make_film(Path(t))
            calls = []
            old_load, old_wi = cli.load, cli.wi
            cli.load, cli.wi = (lambda name: F.load(d)), (lambda doc, s, args, check=True: calls.append((s, args)) or 0)
            try:
                for voice in ({}, {"engine": "elevenlabs"}, {"engine": "other"}):
                    ep = json.loads((d / "episode" / "episode.json").read_text())
                    ep["voice"] = voice
                    (d / "episode" / "episode.json").write_text(json.dumps(ep))
                    with self.assertRaises(F.RmError):
                        cli.cmd_wi(argparse.Namespace(film="demo", script="voice", args=[]))
                self.assertEqual(calls, [])
                cli.cmd_wi(argparse.Namespace(film="demo", script="voice", args=["--yes"]))
                ep["voice"] = {"engine": "kokoro"}
                (d / "episode" / "episode.json").write_text(json.dumps(ep))
                cli.cmd_wi(argparse.Namespace(film="demo", script="voice", args=[]))
                self.assertEqual(calls, [("voice", []), ("voice", [])])
                self.assertEqual(cli._voice_engine(F.load(d)), "kokoro")
            finally:
                cli.load, cli.wi = old_load, old_wi


class FixWithClaude(unittest.TestCase):
    def test_prompt_and_engine(self):
        with tempfile.TemporaryDirectory() as t:
            d = make_film(Path(t))
            os.environ["STUDIO_WORK"] = t
            sys.path.insert(0, str(ROOT / "tools" / "runner"))
            import importlib
            import agent
            importlib.reload(agent)
            p = agent.fix_prompt({"film": d.name, "notes": ["n1"]})
            self.assertIn("remotion fix", p)
            self.assertNotIn("ae fix", p)
            self.assertEqual(agent._engine(d.name), "remotion")
            self.assertIn("ae fix", agent.fix_prompt({"film": "nofilm", "notes": ["n1"]}))


if __name__ == "__main__":
    unittest.main()
