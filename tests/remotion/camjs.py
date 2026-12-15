"""specs/065: run a piece of TypeScript from tools/remotion/kit/cam in Node, bundled by the esbuild Remotion ships.
`run(code)` bundles `code` (ESM, may import from KIT_CAM) and returns what it prints as JSON."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RM = ROOT / "tools" / "remotion"
KIT_CAM = RM / "kit" / "cam"
ESBUILD = RM / "node_modules" / ".bin" / "esbuild"


def available() -> bool:
    return ESBUILD.is_file() and shutil.which("node") is not None


def run(code: str, timeout: int = 60):
    with tempfile.TemporaryDirectory() as td:
        entry = Path(td) / "entry.ts"
        entry.write_text(code.replace("KIT_CAM", str(KIT_CAM)))
        out = Path(td) / "out.mjs"
        b = subprocess.run([str(ESBUILD), str(entry), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}",
                            "--external:react", "--external:remotion", "--log-level=error",
                            f"--resolve-extensions=.ts,.tsx,.js"], capture_output=True, text=True, cwd=RM, timeout=timeout)
        if b.returncode:
            raise RuntimeError(b.stderr)
        r = subprocess.run(["node", str(out)], capture_output=True, text=True, cwd=RM, timeout=timeout)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return json.loads(r.stdout)
