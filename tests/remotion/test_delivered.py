"""The delivered copy never changes before film replace (FR-013, SC-003)."""
import hashlib
import os
import unittest

from rmfake import FakeEngine, F, make_film  # noqa: I001  (puts tools/remotion on the path)
import cli  # noqa: E402
import fixer  # noqa: E402


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


class DeliveredTest(unittest.TestCase):
    def test_master_does_not_touch_the_app_copy(self):
        with FakeEngine() as tmp:
            d = make_film(tmp)
            doc = F.load(d)
            fixer.render(doc, log=lambda m: None)
            fin = F.final(doc)
            fin.write_bytes(b"delivered v1")
            app = tmp / "app" / "films" / "demo" / "demo.mp4"
            app.parent.mkdir(parents=True)
            os.link(fin, app)                                   # the app's store shares the file (hard link)
            h = sha(app)

            def fake_wi(doc, script, args, check=True):        # master.py writes the final in place, like the real one
                if script == "master":
                    with open(F.final(doc), "wb") as f:
                        f.write(b"new master")
                return 0
            old, cli.wi = cli.wi, fake_wi
            try:
                cli.master(doc)
            finally:
                cli.wi = old
            self.assertEqual(sha(app), h)
            self.assertEqual(fin.read_bytes(), b"new master")
            self.assertEqual(fin.stat().st_nlink, 1)


if __name__ == "__main__":
    unittest.main()
