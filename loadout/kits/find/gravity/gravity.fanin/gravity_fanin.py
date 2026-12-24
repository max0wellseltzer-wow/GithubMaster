"""Ranks code files by fan-in, how many other files import them, so a session knows what to read first.

    python -S -B .claude/hooks/gravity_fanin.py [repo]
    python gravity_fanin.py --selftest

Python `import x` and `from x import y` are resolved to tracked files: a relative import by path, another by module
path or stem. `from pkg import name` counts for pkg/name.py when there is one, else for pkg. JS and TS relative
`import ... from './x'` and `require('./x')` by path. Prints the top 15. A file many others import is a
file whose change reaches far: read it first.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

PY = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import\s+(\([^)]*\)|(?:\\\n|[^#\n])+)|import\s+([\w., ]+))", re.M)
STDLIB = getattr(sys, "stdlib_module_names", frozenset())
JS = re.compile(r"""(?:from\s*|import\s*|require\(\s*)['"](\.[^'"]*)['"]""")
JSEXT = (".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs")
TOP = 15


def imports(text: str) -> set:
    """(module, name) for each import; name is "" for a plain `import module`."""
    found = set()
    for frm, names, plain in PY.findall(text):
        for n in re.sub(r"#.*", "", names or plain).split(","):
            word = (n.strip(" ()\\\n\t").split() or [""])[0]
            if word:
                found.add((frm, word) if frm else (word, ""))
    return found


def importers_of(module: str, importer: str, ends: dict) -> list:
    """The tracked files a module name means, seen from the file that imports it. `ends` holds every module's dotted
    name and each of its tails (a.b.c, b.c, c), so `import core` finds pkg/core.py."""
    here = importer.split("/")[:-1]
    if module.startswith("."):
        up = len(module) - len(module.lstrip(".")) - 1
        return [f for whole, f in ends.get(module.lstrip(".") or (here[len(here) - up - 1] if len(here) > up else ""), [])
                if whole == ".".join([*here[:len(here) - up], *filter(None, module.lstrip(".").split("."))])]
    known = ends.get(module, [])
    near = [f for whole, f in known if whole in (module, ".".join([*here, module]))]
    return near or ([] if module.split(".")[0] in STDLIB else [f for _, f in known])


def ranking(top: Path) -> list:
    files = [f for f in kit.git(top, "ls-files").splitlines() if f.endswith((".py",) + JSEXT)
             and not f.startswith(".claude/moments/")]        # GithubMaster's own, no part of the project
    have = set(files)
    ends = {}
    for f in files:
        if f.endswith(".py"):
            parts = f[:-3].split("/")
            parts = parts[:-1] if parts[-1] == "__init__" and parts[1:] else parts
            for n in range(len(parts)):
                ends.setdefault(".".join(parts[n:]), []).append((".".join(parts), f))
    counts = {}
    for f in files:
        try:
            text = (top / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = set()
        if f.endswith(".py"):
            for mod, name in imports(text):
                dot = "" if mod.endswith(".") else "."
                hits.update((name and importers_of(f"{mod}{dot}{name}", f, ends)) or importers_of(mod, f, ends))
        else:
            for rel in JS.findall(text):
                base = posixpath.normpath(posixpath.join(posixpath.dirname(f), rel))
                hits.update(c for c in [base] + [base + e for e in JSEXT] + [posixpath.normpath(base + "/index" + e) for e in JSEXT]
                            if c in have)
        for g in hits - {f}:
            counts[g] = counts.get(g, 0) + 1
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:TOP]


def selftest() -> int:
    top = kit.sandbox()
    for name, text in {"pkg/core.py": "X = 1\n", "pkg/a.py": "from pkg.core import X\n", "b.py": "import core\n",
                       "c.py": "from pkg import a\nimport os\n", "web/u.js": "export const u = 1\n",
                       "web/v.js": "import { u } from './u'\n", "web/w.ts": "const u = require('./u.js')\n",
                       "index.js": "exports.i = 1\n", "test/t.js": "const i = require('..')\n"}.items():
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", ".")
    got = dict(ranking(top))
    bad = ["core.py fan-in not 2"] * (got.get("pkg/core.py") != 2)
    bad += ["a.py not counted"] * (got.get("pkg/a.py") != 1)
    bad += ["u.js fan-in not 2"] * (got.get("web/u.js") != 2)
    bad += ["the index a test takes with require('..') was not counted"] * (got.get("index.js") != 1)
    bad += ["unimported file listed"] * ("c.py" in got or "web/v.js" in got)
    # `from pkg import module` is an import of the module, not of the package's __init__.py; `from pkg import NAME` is
    for name, text in {"kit/__init__.py": "NAME = 1\n", "kit/one.py": "", "kit/two.py": "from . import one\n", "one.py": "",
                       "u1.py": "from kit import one\n", "u2.py": "from kit import one, NAME\n", "u3.py": "from kit import (one,\n    two)\n",
                       "u4.py": "import kit.one\n"}.items():
        (top / name).parent.mkdir(exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", ".")
    got = dict(ranking(top))
    bad += [f"kit/__init__.py has {got.get('kit/__init__.py')} importers, not 1"] * (got.get("kit/__init__.py") != 1)
    bad += [f"kit/one.py has {got.get('kit/one.py')} importers, not 5"] * (got.get("kit/one.py") != 5)
    bad += ["`from kit import one` counted for another one.py"] * ("one.py" in got)
    bad += ["a name on the second line of a bracketed import was lost"] * (got.get("kit/two.py") != 1)
    kit.git(top, "rm", "-rqf", "kit", "one.py", "u1.py", "u2.py", "u3.py", "u4.py")
    # a package is imported by its folder name; only the top 15 are listed, equal counts by path
    (top / "aapkg").mkdir()
    (top / "aapkg" / "__init__.py").write_text("Y = 1\n", encoding="utf-8")
    (top / "d.py").write_text("import aapkg\n", encoding="utf-8")
    for n in range(17):
        (top / f"m{n:02d}.py").write_text("Z = 1\n", encoding="utf-8")
    (top / "imp.py").write_text("".join(f"import m{n:02d}\n" for n in range(17)), encoding="utf-8")
    kit.git(top, "add", ".")
    rows = ranking(top)
    bad += ["a package's __init__.py was not counted for `import aapkg`"] * (dict(rows).get("aapkg/__init__.py") != 1)
    bad += [f"{len(rows)} files listed, not the top 15"] * (len(rows) != 15)
    ones = [name for name, n in rows if n == 1]
    bad += ["files of equal fan-in are not in path order"] * (ones != sorted(ones))
    bad += ["the most imported file is not first"] * (rows[0] != ("pkg/core.py", 2) and rows[0][1] != 2)
    return kit.report("GRAVITY FANIN", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("repo", nargs="?", default=".")
    rows = ranking(Path(ask.parse_args().repo).resolve())
    print(f"[gravity] {len(rows)} most imported files, read these first:" if rows else "[gravity] no tracked file imports another (Python, JS and TS are read)")
    for path, n in rows:
        print(f"  {n:4d}  {path}")
