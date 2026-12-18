"""The stage of a Remotion film (specs/044 research R2): films/<name>/.rm/, a folder of links laid out the way the
What If studio and its scripts expect, so the kit, the episode files and the scripts run unchanged.

.rm/src/engine            → tools/remotion/kit
.rm/src/Root.tsx, …       → tools/remotion/root/*
.rm/src/episodes/<slug>   → films/<name>/episode
.rm/src/episodes/index.ts   written: exports EPISODES = [this episode]
.rm/public/<slug>         → films/<name>/public
.rm/out/<slug>            → films/<name>/out
.rm/src/episodes/<slug>--c03, .rm/public/<slug>--c03, .rm/out/<slug>--c03
                          → films/<name>/chapters/C03/{episode,public,out}  (specs/049: a long episode's chapters)
.rm/library               → $STUDIO_DATA/remotion   (library/sfx: the shared sound clips)
.rm/node_modules, package.json → tools/remotion/…; .rm/tsconfig.json written (preserveSymlinks)
"""
import json
import os
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT_FILES = ("Root.tsx", "index.ts", "studio.config.ts", "CastSheet.tsx")


def data_dir() -> Path:
    return Path(os.environ.get("STUDIO_DATA") or Path.home() / ".local" / "share" / "claude-utube").expanduser()


def _link(path: Path, target: Path) -> None:
    target = Path(target)
    if path.is_symlink():
        if Path(os.readlink(path)) == target:
            return
        path.unlink()
    elif path.exists():
        raise FileExistsError(f"{path} exists and is not a link; delete the .rm folder and run again")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(target)


def episode_export(ep_dir: Path) -> str:
    """The name index.tsx exports with defineEpisode (export const snowedIn = defineEpisode(...))."""
    src = (ep_dir / "index.tsx").read_text(encoding="utf-8")
    m = re.search(r"export const (\w+)\s*=\s*defineEpisode\(", src)
    if not m:
        raise ValueError(f"{ep_dir / 'index.tsx'}: no `export const <name> = defineEpisode(...)`")
    return m.group(1)


def build(film: Path, slug: str) -> Path:
    film = Path(film).resolve()
    rm = film / ".rm"
    ep = film / "episode"
    for d in (film / "public", film / "out"):
        d.mkdir(exist_ok=True)
    lib = data_dir() / "remotion"
    (lib / "sfx").mkdir(parents=True, exist_ok=True)
    _link(rm / "src" / "engine", HERE / "kit")
    for f in ROOT_FILES:
        _link(rm / "src" / f, HERE / "root" / f)
    _link(rm / "src" / "episodes" / slug, ep)
    _link(rm / "public" / slug, film / "public")
    _link(rm / "out" / slug, film / "out")
    _link(rm / "library", lib)
    for f in ("node_modules", "package.json"):
        _link(rm / f, HERE / f)
    cfg = json.loads((HERE / "tsconfig.json").read_text())
    cfg["compilerOptions"]["preserveSymlinks"] = True         # resolve '../../engine' inside .rm, not from the real path
    ts = rm / "tsconfig.json"
    if ts.is_symlink():
        ts.unlink()
    ts.write_text(json.dumps(cfg, indent=1))
    name = episode_export(ep)
    idx = rm / "src" / "episodes" / "index.ts"
    text = f"import {{ {name} }} from './{slug}';\nexport const EPISODES = [{name}];\n"
    if (ep / "design.tsx").is_file():                          # specs/076: the Design step's model sheets
        text = (f"import {{ {name} }} from './{slug}';\nimport {{ DESIGN }} from './{slug}/design';\n"
                f"import {{ withDesign }} from '../engine/design';\nexport const EPISODES = [withDesign({name}, DESIGN)];\n")
    if not idx.is_file() or idx.read_text() != text:
        idx.write_text(text)
    for base in (rm / "src" / "episodes", rm / "public", rm / "out"):
        for old in base.iterdir():                             # a slug renamed, or a chapter no longer in the film
            if not old.is_symlink() or old.name == slug:
                continue
            if old.name.startswith(slug + "--") and old.resolve().is_dir():
                continue                                       # a chapter of this film (specs/049)
            old.unlink()
    (rm / "stage.json").write_text(json.dumps({"film": str(film), "slug": slug}))
    return rm


def link_chapter(film: Path, slug: str, uid: str) -> str:
    """specs/049: a chapter of a long episode as a sub-episode on the stage, so wi/voice.py reads it unchanged.
    Returns the sub-episode's slug (<slug>--c03)."""
    film = Path(film).resolve()
    rm, d = film / ".rm", film / "chapters" / uid
    sub = f"{slug}--{uid.lower()}"
    for part in ("episode", "public", "out"):
        (d / part).mkdir(parents=True, exist_ok=True)
    _link(rm / "src" / "episodes" / sub, d / "episode")
    _link(rm / "public" / sub, d / "public")
    _link(rm / "out" / sub, d / "out")
    return sub
