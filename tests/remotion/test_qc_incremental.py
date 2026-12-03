"""specs/050 US4: qc shots of a Remotion film measures only the changed shots and their neighbours, and finds the same
problems as a full run. The drawing (Remotion), the page measuring and the labeler are fakes: no Chrome, no claude."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import rmfake  # noqa: F401  (paths)
from rmfake import F, make_film

from PIL import Image, ImageStat

from filmcheck import labeler, motioncheck, rmfilm, shotcheck, tiers

SHOTS = tuple((f"S{i}", (i - 1) * 30, i * 30) for i in range(1, 9))
RGB = {"red": (200, 40, 40), "blue": (40, 40, 200), "green": (40, 180, 40), "gray": (128, 128, 128),
       "black": (0, 0, 0), "yellow": (220, 220, 40), "white": (250, 250, 250)}


class Fakes:
    def __init__(self, d):
        self.d, self.drawn, self.labelled, self.mode = d, [], [], "gpu"

    def frames(self, d, job):
        doc = F.load(Path(d))
        fps = doc["timeline"]["fps"]
        out = Path(job["out"])
        res = {"mode": self.mode, "renderer": "fake", "frames": [], "motion": []}
        for kind, sub in (("frames", ""), ("motion", "motion")):
            for f in job.get(kind) or []:
                color = rmfake.color_of(doc, int(round(f["t"] * fps)))
                p = out / sub / f"{f['key']}.jpg"
                p.parent.mkdir(parents=True, exist_ok=True)
                rgb = RGB.get(color, (128, 128, 128))
                if self.mode == "video":                       # a frame cut from the encoded video differs a little
                    rgb = tuple(min(255, c + 3) for c in rgb)
                Image.new("RGB", (96, 54), rgb).save(p)
                res[kind].append(dict(f, file=str(p)))
                self.drawn.append(f["key"])
        return res

    def node(self, args, timeout=0):
        job = json.loads(Path(args[2]).read_text())
        if "sheet" in job:
            n = max(1, (len(job["frames"]) + 47) // 48)
            return {"sheets": [str(Path(job["out"]) / f"{job['sheet'].get('prefix', 'sheet')}-{k + 1}.jpg") for k in range(n)]}
        got = []
        for f in job["frames"]:
            lum = sum(ImageStat.Stat(Image.open(f["file"]).convert("RGB")).mean) / 765
            got.append(dict(f, texts=[], m={"text_share": 0, "blown_share": 0.3 if lum > 0.95 else 0,
                                            "content_p50": lum, "dominant_share": 0.3, "luma_sd": 0.2,
                                            "luma_mean": lum, "sat_p50": 0.3}))
        return {"frames": got, "motion": [dict(f) for f in job.get("motion") or []]}

    def label(self, groups, hints, timeout=0):
        ids = [i for _, g in groups for i in g]
        self.labelled += ids
        return {"labels": {i: {"scale": "wide", "angle": "eye"} for i in ids}, "model": "fake", "usage": {}, "calls": 1}


class IncrementalQc(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="qcinc-"))
        self.d = make_film(self.tmp, shots=SHOTS)
        self.fk = Fakes(self.d)
        self.saved = (rmfilm.frames, shotcheck._node, labeler.label, labeler.vanish_hints, shotcheck.focus.measure)
        rmfilm.frames = self.fk.frames
        shotcheck._node = self.fk.node
        labeler.label = self.fk.label
        labeler.vanish_hints = lambda files: {}
        shotcheck.focus.measure = lambda p: {"focused_share": 0.5, "sharpest": 1.0}
        tiers._FP_CACHE.clear()

    def tearDown(self):
        rmfilm.frames, shotcheck._node, labeler.label, labeler.vanish_hints, shotcheck.focus.measure = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def recolor(self, shot, color):
        p = self.d / "episode" / "shots.tsx"
        p.write_text("\n".join((l.split("// ")[0] + "// " + color) if l.startswith(f"export const {shot}:") else l
                               for l in p.read_text().splitlines()) + "\n")
        tiers._FP_CACHE.clear()

    def run_qc(self, full=False):
        self.fk.drawn, self.fk.labelled = [], []
        return shotcheck.run(self.d, None, say=lambda m: None, full=full)

    @staticmethod
    def problems(res):
        return sorted((i["ref"], i["rule"], i["severity"]) for i in res["issues"])

    def test_same_problems_as_a_full_run(self):
        self.recolor("S5", "black")                                   # a dark shot: one problem to find
        first = self.run_qc()
        self.assertEqual(len(self.fk.drawn), 8)
        self.assertIn(("S5", "dark", "block"), self.problems(first))
        for shot, color, redo in (("S1", "black", ["S1", "S2"]), ("S5", "red", ["S4", "S5", "S6"]),
                                  ("S8", "black", ["S7", "S8"])):
            self.recolor(shot, color)
            inc = self.run_qc()
            self.assertEqual(sorted(self.fk.drawn), sorted(redo), shot)
            self.assertEqual(inc["measures"]["incremental"], {"redrawn": redo, "reused": 8 - len(redo)})
            self.assertEqual(sorted(self.fk.labelled), sorted(redo))
            self.assertEqual(inc["fingerprint"], tiers.fingerprint(self.d))
            full = self.run_qc(full=True)
            self.assertEqual(len(self.fk.drawn), 8)
            self.assertNotIn("incremental", full["measures"])
            self.assertEqual(self.problems(inc), self.problems(full), shot)
        self.assertIn(("S1", "dark", "block"), self.problems(full))
        self.assertNotIn(("S5", "dark", "block"), self.problems(full))

    def test_nothing_changed_draws_nothing(self):
        self.run_qc()
        res = self.run_qc()
        self.assertEqual(self.fk.drawn, [])
        self.assertEqual(res["measures"]["incremental"]["reused"], 8)
        self.assertTrue((self.d / ".check" / "shots" / "S3.jpg").is_file())    # kept frames are still there

    def test_shared_change_measures_all(self):
        self.run_qc()
        p = self.d / "episode" / "shots.tsx"
        p.write_text("// a helper all shots use\n" + p.read_text())
        self.run_qc()
        self.assertEqual(len(self.fk.drawn), 8)

    def test_words_or_mode_change_measures_all(self):
        self.run_qc()
        (self.d / "episode" / "words.json").write_text(json.dumps([{"w": "Hi", "s": 0, "e": 0.2, "p": "."}]))
        self.run_qc()
        self.assertEqual(len(self.fk.drawn), 8)
        fr = self.d / ".check" / "shots" / "frames-still.json"
        doc = json.loads(fr.read_text())
        doc["mode"] = "software"                                        # last run drawn another way
        fr.write_text(json.dumps(doc))
        self.recolor("S2", "yellow")
        self.run_qc()
        self.assertEqual(len(self.fk.drawn), 3 + 8)                       # tried S1–S3, saw the mode, measured all

    def test_motion_frames_are_merged(self):
        real = motioncheck.template_of
        shotcheck.motioncheck.template_of = lambda d: {"motion": {"still_person_min_s": 2.0}}
        try:
            self.recolor("S6", "black")
            first = self.run_qc()
            self.assertEqual(len(self.fk.drawn), 8 * 5)                       # middle + 4 motion frames per shot
            self.recolor("S6", "red")
            inc = self.run_qc()
            self.assertEqual(len(self.fk.drawn), 3 * 5)
            full = self.run_qc(full=True)
            self.assertEqual(self.problems(inc), self.problems(full))
            self.assertEqual(inc["measures"].get("motion_frames", None), full["measures"].get("motion_frames", None))
            fr = json.loads((self.d / ".check" / "shots" / "frames-still.json").read_text())
            self.assertEqual(len(fr["motion"]), 32)
            self.assertNotEqual(self.problems(first), self.problems(full))
        finally:
            shotcheck.motioncheck.template_of = real

    def test_frames_generation_in_video_mode(self):
        """analyze R1: a fix that encoded the video again changes every frame, so the next qc measures all."""
        real = rmfilm.state
        gen = {"n": 1}
        rmfilm.state = lambda d: dict(real(d), mode="video", frames_gen=gen["n"])
        self.fk.mode = "video"                                          # state "video": frames are cut from the video
        try:
            self.run_qc()
            self.recolor("S4", "yellow")
            self.run_qc()
            self.assertEqual(len(self.fk.drawn), 3)
            gen["n"] = 2
            self.recolor("S4", "white")
            self.run_qc()
            self.assertEqual(len(self.fk.drawn), 8)
        finally:
            rmfilm.state = real

    def use_mode(self, kind):
        """specs/051: the film's raw video matches its code ("video") or not ("still", Remotion draws on the GPU)."""
        self.fk.mode = "video" if kind == "video" else "gpu"
        real = self.real_state
        rmfilm.state = lambda d: dict(real(d), mode=kind, frames_gen=1 if kind == "video" else None)

    def test_other_mode_keeps_the_baseline(self):
        self.real_state = rmfilm.state
        try:
            self.use_mode("video")
            self.run_qc()
            self.assertEqual(len(self.fk.drawn), 8)
            self.recolor("S5", "black")
            self.use_mode("still")                                     # qc before fix: the raw video is stale
            self.run_qc()
            self.assertEqual(len(self.fk.drawn), 8)                    # no still baseline yet
            self.assertEqual(self.fk.labelled, ["S5"])                 # labels do not depend on the mode
            self.use_mode("video")                                     # after fix
            inc = self.run_qc()
            self.assertEqual(sorted(self.fk.drawn), ["S4", "S5", "S6"])
            self.assertEqual(self.fk.labelled, [])                     # same code as the still run: its labels hold
            self.assertEqual(inc["measures"]["incremental"]["redrawn"], ["S4", "S5", "S6"])
            full = self.run_qc(full=True)
            self.assertEqual(self.problems(inc), self.problems(full))
            self.assertIn(("S5", "dark", "block"), self.problems(full))
            self.recolor("S2", "black")
            self.use_mode("still")                                     # the still baseline is still there
            self.run_qc()
            self.assertEqual(sorted(self.fk.drawn), ["S1", "S2", "S3"])
            out = self.d / ".check" / "shots"
            self.use_mode("video")                                     # S2 fixed: video pictures come back from its copy
            self.run_qc()
            self.assertEqual(sorted(self.fk.drawn), ["S1", "S2", "S3"])
            self.assertEqual(Image.open(out / "S8.jpg").getpixel((5, 5))[0], RGB["gray"][0] + 3)
            self.assertTrue((out / "frames-video.json").is_file())
            self.assertTrue((out / "frames-still.json").is_file())
        finally:
            rmfilm.state = self.real_state

    def test_changed_image_is_measured_again(self):
        self.run_qc()
        out = self.d / ".check" / "shots"
        good = (out / "S3.jpg").read_bytes()
        Image.new("RGB", (96, 54), (1, 2, 3)).save(out / "S3.jpg")              # drawn over: the mode's copy is put back
        self.run_qc()
        self.assertEqual(self.fk.drawn, [])
        self.assertEqual((out / "S3.jpg").read_bytes(), good)
        Image.new("RGB", (96, 54), (1, 2, 3)).save(out / "S3.jpg")              # no good copy either: measure again
        Image.new("RGB", (96, 54), (1, 2, 3)).save(out / ".mode-still" / "S3.jpg")
        self.run_qc()
        self.assertEqual(sorted(self.fk.drawn), ["S2", "S3", "S4"])

    def test_old_single_file_is_read(self):
        self.run_qc()
        out = self.d / ".check" / "shots"
        doc = json.loads((out / "frames-still.json").read_text())
        for f in doc["frames"] + doc["motion"]:
            f.pop("sha", None)
        (out / "frames.json").write_text(json.dumps(doc))
        (out / "frames-still.json").unlink()
        self.recolor("S7", "yellow")
        self.run_qc()
        self.assertEqual(sorted(self.fk.drawn), ["S6", "S7", "S8"])
        self.assertFalse((out / "frames.json").exists())
        self.assertTrue((out / "frames-still.json").is_file())


if __name__ == "__main__":
    unittest.main()
