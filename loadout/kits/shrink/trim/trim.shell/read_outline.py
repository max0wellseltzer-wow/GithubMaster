"""The outline of a big file: every class, function and heading with its line range. trim.shell's own helper, copied
beside its hook; reads.budget and the outline-read skill use the same file.

    python read_outline.py <file>          print the outline
    python read_outline.py --selftest

Python is outlined from its syntax tree (exact ranges); Markdown by its headings; other code by lines that start a
function, class or type. GHM_OUTLINE_LINES sets BIG (default 400): the line count from which trim.shell gives it.
It was reads.outline's, a hook that refused a whole Read of a big file. That hook was retired 2026-12-24: in long jobs it
doubled the reads and saved nothing (workshop/bench/PROOF.md, that date). Standard library only.
"""
from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path

BIG = int(os.environ.get("GHM_OUTLINE_LINES") or 400)
CAP = 120                                                    # outline lines at most
TEXT = {".json", ".jsonl", ".tsv", ".csv", ".py", ".md", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".java", ".kt", ".cs", ".rb", ".php", ".c", ".h",
        ".cpp", ".hpp", ".swift", ".scala", ".sh", ".ps1", ".toml", ".yaml", ".yml", ".txt", ".rst"}
STARTS = re.compile(r"^\s*(export\s+)?(async\s+)?(def|class|function|func|fn|type|interface|struct|enum|impl|trait|"
                    r"public|private|protected|internal|static|module|const\s+\w+\s*=\s*(async\s*)?\()\b")


def python_outline(text: str) -> list[str]:
    out = []
    def walk(nodes, depth):
        for node in nodes:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = (ast.get_docstring(node) or "").strip().splitlines()
                out.append(f"{'  ' * depth}{node.lineno}-{node.end_lineno}  {'class' if isinstance(node, ast.ClassDef) else 'def'} "
                           f"{node.name}{'  - ' + doc[0][:80] if doc else ''}")
                if isinstance(node, ast.ClassDef):
                    walk(node.body, depth + 1)
    walk(ast.parse(text).body, 0)
    return out


def outline(path: Path, text: str) -> list[str]:
    lines = text.splitlines()
    if path.suffix == ".py":
        try:
            return python_outline(text)
        except (SyntaxError, ValueError):
            pass
    marks = [(i, line) for i, line in enumerate(lines, 1)
             if (path.suffix in (".md", ".rst") and re.match(r"^#{1,4} ", line)) or (path.suffix not in (".md", ".rst") and STARTS.match(line))]
    ends = [i - 1 for i, _ in marks[1:]] + [len(lines)]
    return [f"{i}-{end}  {line.strip()[:100]}" for (i, line), end in zip(marks, ends)]


def selftest() -> int:
    bad = []
    code = "".join(f"def f{i}():\n    '''Does {i}.'''\n    return {i}\n\n" for i in range(110)) + "class K:\n    def m(self):\n        return 1\n"
    got = "\n".join(outline(Path("big.py"), code))
    bad += ["the outline lacks a function's range"] * ("1-3  def f0  - Does 0." not in got)
    bad += ["the outline lacks a method inside a class"] * ("  442-443  def m" not in got)
    notes = "".join(f"## Part {i}\n" + "text\n" * 20 for i in range(30))
    bad += ["a Markdown file was not outlined by its headings"] * ("1-21  ## Part 0" not in "\n".join(outline(Path("n.md"), notes)))
    bad += ["a file with nothing to outline got one"] * bool(outline(Path("data.txt"), "row\n" * 1000))
    bad += ["code that does not parse was not outlined by its lines"] * (outline(Path("x.py"), "def a(:\n  1\ndef b():\n") != ["1-2  def a(:", "3-3  def b():"])
    for item in bad:
        print("  " + item)
    print("READ OUTLINE FAILED" if bad else f"READ OUTLINE OK ({len(code)} bytes -> {len(got)})")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and Path(sys.argv[1]).is_file():
        target = Path(sys.argv[1])
        print("\n".join(outline(target, target.read_text(encoding="utf-8", errors="replace"))))
        sys.exit(0)
    print(__doc__)
    sys.exit(2)
