"""Lists tracked code and .md files that no other tracked file names: candidates to delete or to link.

    python -S -B .claude/hooks/orphans_unref.py [repo]
    python orphans_unref.py --selftest

A file counts as named when another tracked text file (a workflow or package.json too) holds its relative path, its file
name, or (code) its stem as an import: `./path-validation` names path-validation.ts, `require('..')` the index above.
Skipped: README.md, entry points (`if __name__ ==`), install.py, tests, config files, __init__.py, and what a program
finds by its place (.claude/, .github/, docs/conf.py, the community pages GitHub links itself).
A hit is a question, not a verdict: a file run by hand or by a tool outside the repo looks the same.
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

CODE = (".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs")
IMPORT = re.compile(r"^\s*(?:from|import)\s+([^\n#;(]*)|(?:from|require\(|import\()\s*['\"]([^'\"]+)", re.M)
SPEC = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\(\s*)['"]([^'"\n]+)""")       # the path in a JS or TS import
SKIP = re.compile(r"(^|/)(README\.md|install\.py|__init__\.py|conftest\.py|test_[^/]*|[^/]*_test\.[a-z]+|"
                  r"[^/]*\.test\.[a-z]+|tests?|config|\.claude|\.github|docs/conf\.py|"
                  r"(CONTRIBUTING|CODE_OF_CONDUCT|SECURITY|CHANGELOG|HISTORY|SUPPORT)\.\w+)(/|$)")
BIG = 1_000_000             # bytes: a larger file is data, not a page that names others


def targets(f: str, specs: list) -> set:
    """What a JS or TS file's import paths can mean: the last part whole, without its ending, and a folder's index."""
    out = set()
    for spec in specs:
        base = posixpath.normpath(posixpath.join(posixpath.dirname(f), spec)) if spec.startswith(".") else spec
        last = posixpath.basename(spec)
        out |= {re.sub(r"\.[cm]?[jt]sx?$", "", last)} - {".", "..", ""}
        out |= {posixpath.normpath(f"{base}/index{end}") for end in CODE[1:]} if spec.startswith(".") else set()
    return out


def orphans(top: Path) -> list:
    """Every text is read once into the words it holds, so a repo of thousands of files takes seconds, not minutes."""
    texts, by, odd = {}, {}, []
    for f in kit.git(top, "ls-files").splitlines():
        try:
            if (top / f).stat().st_size > BIG and not f.endswith(CODE + (".md",)):
                continue
            text = (top / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        said = {w.strip(".") for w in re.findall(r"[\w.-]+", text)}
        if f.endswith(CODE + (".md",)):
            texts[f] = text
            said |= {("import", w) for a, b in IMPORT.findall(text) for w in re.split(r"[^\w]+", a or b)}
        if f.endswith(CODE[1:]):
            said |= {("import", w) for w in targets(f, SPEC.findall(text))}
        for word in said:
            by.setdefault(word, set()).add(f)
        odd.append((f, text))
    lone = []
    for f, text in texts.items():
        name, stem = Path(f).name, Path(f).stem
        if SKIP.search(f) or "if __name__ ==" in text:
            continue
        asked = [name.strip(".")] + ([("import", stem), ("import", f)] if f.endswith(CODE) else [])
        used = any(by.get(word, set()) - {f} for word in asked)
        if not used and not re.fullmatch(r"[\w.-]+", name):          # a name with a space in it is no single word
            used = any(g != f and name in t for g, t in odd)
        if not used:
            lone.append(f)
    return sorted(lone)


def selftest() -> int:
    top = kit.sandbox()
    for name, text in {"used.py": "X = 1\n", "main.py": "import used\nprint(used.X)\n", "lonely.py": "Y = 2\n",
                       "notes.md": "see [a](docs/linked.md)\n", "docs/linked.md": "hi\n", "docs/lost.md": "hi\n", "pkg/tool.py": "Z = 3\n", "notes2.md": "run tool.py by hand\n",
                       "web/path-check.ts": "export const p = 1\n", "web/use.test.ts": "import { p } from './path-check'\n",
                       "index.js": "exports.x = 1\n", "web/all.test.js": "const x = require('..')\n", "act.yml": "run: node web/job.js\n",
                       "web/job.js": "go()\n", ".claude/agents/look.md": "an agent\n",
                       "run.py": "if __name__ == '__main__':\n    pass\n", "tests/test_x.py": "pass\n"}.items():
        (top / name).parent.mkdir(parents=True, exist_ok=True)
        (top / name).write_text(text, encoding="utf-8")
    kit.git(top, "add", ".")
    got = orphans(top)
    bad = ["missed lonely.py"] * ("lonely.py" not in got) + ["missed docs/lost.md"] * ("docs/lost.md" not in got)
    bad += [f"false orphan {f}" for f in got if f not in ("lonely.py", "docs/lost.md", "notes.md", "main.py", "notes2.md")]
    bad += ["pkg/tool.py, named by file name in a page, called an orphan"] * ("pkg/tool.py" in got)
    return kit.report("ORPHANS UNREF", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("repo", nargs="?", default=".")
    rows = orphans(Path(ask.parse_args().repo).resolve())
    print(f"[orphans] {len(rows)} tracked file(s) no other file names; delete or link:")
    print("\n".join("  " + f for f in rows))
