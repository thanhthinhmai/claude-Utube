"""Is a set script safe to run in Blender (specs/087 FR-016)? Blender runs it with the rights of the owner's Windows user,
outside the sandbox of a job, so a script may only build shapes with the kit `k` and do sums. The words it may use are listed;
everything else is refused before Blender opens. The script is only read here, never run."""
import ast
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blender.config import BlenderError  # noqa: E402

BUILTINS = {"abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float", "int", "isinstance", "len", "list", "map",
            "max", "min", "print", "range", "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip", "hasattr", "getattr",
            "ValueError", "KeyError", "IndexError", "TypeError", "Exception"}
KIT = {"math", "rng", "rgb", "mat", "brick", "glass", "box", "poly", "cyl", "tor", "ball", "soft", "lamp", "sky", "exposure", "gamma",
       "saturation", "view", "variant"}
SUMS = {"sin", "cos", "tan", "asin", "acos", "atan", "atan2", "pi", "tau", "e", "inf", "sqrt", "hypot", "floor", "ceil", "radians", "degrees",
        "exp", "log", "pow", "fabs", "fmod", "copysign", "dist", "isclose"}
CHANCE = {"random", "uniform", "choice", "choices", "randint", "randrange", "shuffle", "sample", "gauss", "triangular"}
PLAIN = {"append", "extend", "insert", "pop", "remove", "clear", "copy", "get", "items", "keys", "values", "setdefault", "update", "add",
         "index", "count", "sort", "reverse", "discard", "union", "join", "split", "startswith", "endswith", "lower", "upper", "replace",
         "strip"}
# what a made object may be asked to do: move, turn, scale, soften, be copied and put in the scene
OBJECT = {"location", "rotation_euler", "scale", "dimensions", "x", "y", "z", "parent", "data", "polygons", "use_smooth", "vertices", "co",
          "normal", "name", "hide_render", "visible_shadow", "scene", "collection", "objects", "link", "materials", "energy", "color", "size",
          "size_y", "angle", "spread", "spot_size", "spot_blend", "shape", "type"}
ATTRS = KIT | SUMS | CHANCE | PLAIN | OBJECT


def problems(src: str, name: str = "set.py") -> list:
    """What a script uses that a set may not, as ["line 3: open"]; empty when it is safe."""
    try:
        tree = ast.parse(src)
    except (SyntaxError, ValueError, RecursionError) as e:
        return [f"line {getattr(e, 'lineno', None) or 1}: it does not read as Python"]
    import builtins
    own, out = set(), []
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            own.add(n.name)
        elif isinstance(n, ast.arg):
            own.add(n.arg)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            own.add(n.id)

    def bad(n, what):
        out.append(f"line {getattr(n, 'lineno', 1)}: {what}")
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            bad(n, "import")
        elif isinstance(n, (ast.Global, ast.Nonlocal, ast.AsyncFunctionDef, ast.Await, ast.With, ast.AsyncWith, ast.ClassDef,
                            ast.Match)):
            bad(n, type(n).__name__.lower().replace("def", ""))
        elif isinstance(n, ast.Name):
            if n.id.startswith("__"):
                bad(n, n.id)
            elif n.id not in BUILTINS and (hasattr(builtins, n.id) or isinstance(n.ctx, ast.Load) and n.id not in own):
                bad(n, n.id)                                   # a word of Python stays one, even where the script gives it a value
            elif isinstance(n.ctx, ast.Store) and hasattr(builtins, n.id) and n.id in ("getattr", "hasattr"):
                bad(n, f"{n.id} given another meaning")
        elif isinstance(n, ast.Attribute):
            if n.attr not in ATTRS:
                bad(n, f".{n.attr}")
        elif isinstance(n, ast.keyword) and n.arg and n.arg.startswith("__"):
            bad(n.value, n.arg)
        if isinstance(n, ast.Name) and n.id in ("getattr", "hasattr") and isinstance(n.ctx, ast.Load):
            call = next((c for c in ast.walk(tree) if isinstance(c, ast.Call) and c.func is n), None)
            if not call or call.keywords or len(call.args) < 2 or not (isinstance(call.args[1], ast.Constant) and call.args[1].value in ATTRS):
                bad(n, f"{n.id} with a name that is not a plain word of the kit")
    return sorted(set(out), key=lambda x: (int(x.split()[1].rstrip(":")), x))


def check(src: str, name: str) -> None:
    got = problems(src, name)
    if got:
        raise BlenderError("unsafe_set", f"blender/sets/{name}: a set may only use the kit `k`, sums and plain lists; not allowed: "
                           + "; ".join(got[:8]) + (f" and {len(got) - 8} more" if len(got) > 8 else ""))


# ---------------------------------------------------------------- sets run from a chat: a film may come from a job of the app
def _trust_file() -> Path:
    return Path(os.environ.get("STUDIO_TRUSTED_SETS") or Path(__file__).resolve().parents[2] / ".studio" / "trusted-sets.json")


def trusted(src: str) -> bool:
    try:
        return hashlib.sha256(src.encode()).hexdigest() in json.loads(_trust_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False


def trust(src: str, what: str) -> None:
    """The owner read this very text and runs it with their own rights; any change to it asks again."""
    p = _trust_file()
    try:
        had = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        had = {}
    had[hashlib.sha256(src.encode()).hexdigest()] = what
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(had, indent=1), encoding="utf-8")


def guard(src: str, name: str, film: str = "<film>") -> None:
    """check(), unless the owner trusts this text."""
    if trusted(src):
        return
    try:
        check(src, name)
    except BlenderError as e:
        e.message += f". Did you write it yourself? Read it, then: sh bin/studio blender trust {film} {name}"
        raise BlenderError(e.code, e.message) from None
