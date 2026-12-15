"""Lists tracked code and .md files that no other tracked file names: candidates to delete or to link.

    python -S -B .claude/hooks/orphans_unref.py [repo]
    python orphans_unref.py --selftest

A file counts as named when another tracked file holds its relative path, its file name, or (code) its stem as an
import. Skipped: README.md, entry points (`if __name__ ==`), install.py, tests, config files and __init__.py.
A hit is a question, not a verdict: a file run by hand or by a tool outside the repo looks the same.
"""

from __future__ import annotations

import argparse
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
SKIP = re.compile(r"(^|/)(README\.md|install\.py|__init__\.py|conftest\.py|test_[^/]*|[^/]*_test\.[a-z]+|"
                  r"[^/]*\.test\.[a-z]+|tests?|config)(/|$)")


def orphans(top: Path) -> list:
    files = [f for f in kit.git(top, "ls-files").splitlines() if f.endswith(CODE + (".md",))]
    texts, words = {}, {}
    for f in files:
        try:
            texts[f] = (top / f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        words[f] = {w for a, b in IMPORT.findall(texts[f]) for w in re.split(r"[^\w]+", a or b)}
    lone = []
    for f, text in texts.items():
        stem = Path(f).stem
        if SKIP.search(f) or "if __name__ ==" in text:
            continue
        name = Path(f).name
        used = any(g != f and (f in t or name in t or (f.endswith(CODE) and stem in words[g]))
                   for g, t in texts.items())
        if not used:
            lone.append(f)
    return sorted(lone)


def selftest() -> int:
    top = kit.sandbox()
    for name, text in {"used.py": "X = 1\n", "main.py": "import used\nprint(used.X)\n", "lonely.py": "Y = 2\n",
                       "notes.md": "see [a](docs/linked.md)\n", "docs/linked.md": "hi\n", "docs/lost.md": "hi\n", "pkg/tool.py": "Z = 3\n", "notes2.md": "run tool.py by hand\n",
                       "run.py": "if __name__ == '__main__':\n    pass\n", "tests/test_x.py": "pass\n"}.items():
        (top / name).parent.mkdir(exist_ok=True)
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
