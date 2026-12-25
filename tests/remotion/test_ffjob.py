"""specs/085: an fframes film inside a job of the app, where STUDIO_ROOT is the job folder and holds no tools/."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Job(unittest.TestCase):
    def test_modules_and_settings_come_from_the_code(self):
        with tempfile.TemporaryDirectory() as job:
            env = {k: v for k, v in os.environ.items() if k not in ("STUDIO_FF_CONF", "PYTHONPATH")}
            env.update(STUDIO_ROOT=job, STUDIO_JOB="j-1")
            for mod in ("fixer", "ffcompare", "engine"):
                r = subprocess.run([sys.executable, "-c", f"import ffpath, {mod}, ff, film; print(ff.conf_path(), film.ROOT, sep='|')"],
                                   cwd=ROOT / "tools" / "remotion", env=env, capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, f"{mod}: {r.stderr[-400:]}")
                self.assertEqual(r.stdout.strip(), f"{ROOT / '.studio' / 'fframes.json'}|{job}")


if __name__ == "__main__":
    unittest.main()
