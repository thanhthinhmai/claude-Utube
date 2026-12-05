"""specs/058: choose several films or styles on the app and delete them at once."""
import json
import os
import shutil
import subprocess
import unittest
from pathlib import Path

from helpers import PASSWORD, REPO, OnlineProject, Server

NODE_MODULES = REPO / "lib" / "lemo-opuscar" / "node_modules"


@unittest.skipUnless(shutil.which("node") and (NODE_MODULES / "playwright-core").is_dir(), "needs node and playwright-core")
class BulkDelete(unittest.TestCase):
    def test_select_and_delete_films_and_styles(self):
        p = OnlineProject()
        try:
            from studio import accounts, jobs, store
            from studio.server import create_app
            accounts.signup("owner@x.test", PASSWORD, True, role="admin", verified=True)
            u = accounts.add_user("m@x.test", PASSWORD)
            d = p.copy_fixtures_to(u["id"])
            for n in ("film-a", "film-b", "film-c"):
                shutil.copytree(d / "films" / "demo-film", d / "films" / n)
            shutil.rmtree(d / "films" / "demo-film")
            for n in ("style-a", "style-b"):
                shutil.copytree(d / "my-styles" / "demo-style", d / "my-styles" / n)
            shutil.rmtree(d / "my-styles" / "demo-style")
            (d / "my-styles" / "README.md").write_text("| slug | name |\n|---|---|\n| style-a | A |\n| style-b | B |\n", encoding="utf-8")
            jobs.create("film", "busy", links={"film": "film-c"}, owner=u["id"], status="running")   # film-c is in use
            web = Server(create_app())
            try:
                r = subprocess.run(["node", str(Path(__file__).with_name("browser_bulk_delete.cjs")), web.url, "m@x.test", PASSWORD],
                                   capture_output=True, text=True, timeout=120, env={**os.environ, "NODE_PATH": str(NODE_MODULES)})
                if r.returncode == 77:
                    self.skipTest("cannot start a browser")
                self.assertEqual(r.returncode, 0, r.stderr)
                res = json.loads(r.stdout.strip().splitlines()[-1])
            finally:
                web.close()
            self.assertEqual(res["errors"], [])
            self.assertEqual(res["filmsBefore"], ["film-a", "film-b", "film-c"])
            self.assertTrue(res["noSelectButton"])
            self.assertTrue(res["barHiddenAtStart"])
            self.assertEqual(res["boxHidden"], "0")                    # tick box only on hover...
            self.assertEqual(res["boxOnHover"], "1")
            self.assertEqual(res["othersShown"], ["1", "1"])            # ...and on every card once one is ticked
            self.assertTrue(res["barShown"])
            self.assertTrue(res["stayedOnFilms"])                       # a click ticks, it does not open the film
            self.assertEqual(res["delText"].strip(), "Delete 3")
            self.assertEqual(res["filmsAfterCancel"], ["film-a", "film-b", "film-c"])   # SC-004
            self.assertIn("film-a", res["dialogs"][0])
            self.assertIn("cannot be undone", res["dialogs"][0])
            self.assertIn("Deleted 2.", res["filmsMsg"])                # SC-002
            self.assertIn("film-c: A job is still using this.", res["filmsMsg"])
            self.assertEqual(res["filmsAfter"], ["film-c"])
            self.assertFalse((d / "films" / "film-a").exists())
            self.assertFalse((d / "films" / "film-b").exists())
            self.assertTrue((d / "films" / "film-c").is_dir())
            self.assertEqual(res["stylesCount"].strip(), "2 selected")
            self.assertEqual(res["ticksAfterCancel"], 0)
            self.assertTrue(res["barHiddenAfterCancel"])
            self.assertTrue(res["barHiddenAtZero"])
            self.assertTrue(res["openedStyle"])
            self.assertIn("Deleted 2.", res["stylesMsg"])
            self.assertEqual(res["stylesAfter"], [])
            self.assertFalse((d / "my-styles" / "style-a").exists())
            readme = (d / "my-styles" / "README.md").read_text(encoding="utf-8")
            self.assertNotIn("style-a", readme)                         # SC-003
            self.assertNotIn("style-b", readme)
            self.assertLessEqual(res["wide"], 360)
        finally:
            p.close()


if __name__ == "__main__":
    unittest.main()
