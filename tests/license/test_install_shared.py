"""deploy/license/install-shared.sh beside another project's Caddy (specs/091), with a fake docker and curl."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import REPO, signing

OTHER = "other.example.com {\n\trespond 404\n}"          # no newline at the end, on purpose
DOCKER = r'''#!/bin/sh
echo "docker $*" >> "$FAKE/log"
case "$1" in
  ps) cat "$FAKE/ps" ;;
  inspect) case "$3" in *Mounts*) echo "$FAKE/Caddyfile" ;; *) echo other_default; echo ;; esac ;;
  build|compose) : ;;
  run) for a in "$@"; do case "$a" in *:/out) out=${a%:/out} ;; esac; done
       exec "$PY" "$CLI" keygen --out "$out/key" ;;
  exec) shift 2
    case "$*" in
      "caddy version") echo v2 ;;
      "printenv DOMAIN") echo other.example.com ;;
      cat*) cat "$FAKE/Caddyfile" ;;
      wget*) : ;;
      "caddy validate"*) [ ! -e "$FAKE/refuse" ] ;;
      "caddy reload"*) cp "$FAKE/Caddyfile" "$FAKE/loaded" ;;
    esac ;;
esac
'''
CURL = r'''#!/bin/sh
case "$*" in
  *other.example.com*) if [ -e "$FAKE/breaks" ] && grep -q cu-license "$FAKE/loaded" 2>/dev/null; then printf 502; else printf 404; fi ;;
esac
'''


class InstallShared(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp(prefix="shared."))
        self.addCleanup(shutil.rmtree, self.t)
        self.lic = self.t / "deploy" / "license"
        shutil.copytree(REPO / "deploy" / "license", self.lic, ignore=shutil.ignore_patterns(".env", "data"))
        self.fake = self.t / "fake"
        (self.fake / "bin").mkdir(parents=True)
        for name, text in {"docker": DOCKER, "curl": CURL, "sudo": '#!/bin/sh\nexec "$@"\n', "chown": "#!/bin/sh\n"}.items():
            p = self.fake / "bin" / name
            p.write_text(text)
            p.chmod(0o755)
        (self.fake / "ps").write_text("abc\n")
        self.caddyfile = self.fake / "Caddyfile"
        self.caddyfile.write_text(OTHER)
        self.inode = self.caddyfile.stat().st_ino

    def run_it(self, *args):
        env = {**os.environ, "PATH": f"{self.fake / 'bin'}:{os.environ['PATH']}", "FAKE": str(self.fake), "CU_WAIT_S": "0",
               "PY": sys.executable, "CLI": str(REPO / "tools" / "license" / "cli.py")}
        return subprocess.run(["sh", str(self.lic / "install-shared.sh"), *args], env=env, capture_output=True, text=True, timeout=60)

    def env(self):
        return dict(x.split("=", 1) for x in (self.lic / ".env").read_text().splitlines())

    def test_adds_one_block_and_keeps_the_key(self):
        r = self.run_it("license.example.com", "me/repo")
        self.assertEqual(r.returncode, 0, r.stderr)
        e = self.env()
        self.assertEqual(signing.public_of(e["LICENSE_SIGNING_KEY"]), e["LICENSE_PUBLIC_KEY"])
        self.assertIn(e["LICENSE_PUBLIC_KEY"], r.stdout)
        self.assertNotIn(e["LICENSE_SIGNING_KEY"], r.stdout + r.stderr + (self.fake / "log").read_text())
        self.assertEqual((self.lic / ".env").stat().st_mode & 0o777, 0o600)
        self.assertEqual(e["EDGE_NETWORK"], "other_default")
        once = self.caddyfile.read_text()
        self.assertTrue(once.startswith(OTHER + "\n"))
        self.assertIn("\nlicense.example.com {", once)
        self.assertEqual(self.caddyfile.stat().st_ino, self.inode, "the container sees the file by its inode")
        r = self.run_it()                                   # again, nothing given: the same key, still one block
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.env(), e)
        self.assertEqual(self.caddyfile.read_text(), once)

    def test_puts_the_file_back(self):
        for trouble in ("refuse", "breaks"):
            with self.subTest(trouble):
                (self.fake / trouble).touch()
                r = self.run_it("license.example.com", "me/repo")
                self.assertEqual(r.returncode, 1)
                self.assertIn("back in place", r.stderr)
                self.assertEqual(self.caddyfile.read_text(), OTHER)
                self.assertEqual((self.fake / "loaded").read_text(), OTHER)
                (self.fake / trouble).unlink()

    def test_refuses_before_touching_anything(self):
        for args, ps in (((), "abc\n"), (("bad domain", "me/repo"), "abc\n"), (("other.example.com", "me/repo"), "abc\n"),
                         (("license.example.com", "me/repo"), ""), (("license.example.com", "me/repo"), "a\nb\n")):
            with self.subTest(args=args, ps=ps):
                (self.fake / "ps").write_text(ps)
                self.assertEqual(self.run_it(*args).returncode, 1)
                self.assertEqual(self.caddyfile.read_text(), OTHER)
                self.assertFalse((self.lic / ".env").exists())


if __name__ == "__main__":
    unittest.main()
