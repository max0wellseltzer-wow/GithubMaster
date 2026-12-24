"""Ranks code files by fan-in, how many other files import them, so a session knows what to read first.

    python -S -B .claude/hooks/gravity_fanin.py [repo]
    python gravity_fanin.py --selftest

Python `import x` and `from x import y` are resolved to tracked files by module path or stem; JS and TS relative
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

PY = re.compile(r"^\s*(?:from\s+([\w.]+)\s+import\s+([^#\n]+)|import\s+([\w., ]+))", re.M)
JS = re.compile(r"""(?:from\s*|import\s*|require\(\s*)['"](\.[^'"]*)['"]""")
JSEXT = (".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs")
TOP = 15


def modules(text: str) -> set:
    found = set()
    for frm, names, plain in PY.findall(text):
        if frm:
            found.add(frm.lstrip("."))
            found.update(frm.lstrip(".") + "." + n.strip(" ()\\").split(" as ")[0] for n in names.split(","))
        else:
            found.update(n.strip().split(" as ")[0] for n in plain.split(","))
    return {m.strip(".") for m in found if m.strip(".")}


def ranking(top: Path) -> list:
    files = [f for f in kit.git(top, "ls-files").splitlines() if f.endswith((".py",) + JSEXT)]
    have = set(files)
    dotted = {}
    for f in files:
        if f.endswith(".py"):
            name = f[:-3].replace("/", ".")
            dotted.setdefault(name[:-9] if name.endswith(".__init__") else name, []).append(f)
    counts = {}
    for f in files:
        try:
            text = (top / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        hits = set()
        if f.endswith(".py"):
            for mod in modules(text):
                hits.update(g for name, gs in dotted.items() if name == mod or name.endswith("." + mod) for g in gs)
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
