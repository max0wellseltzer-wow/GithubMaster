"""dupes: groups the test functions whose bodies are the same once their names are stripped.

    python dupes.py <dir>          prints each group of two or more tests, then the count; exit 0
    python dupes.py --selftest

Card 292 (test/lift; bred from lift.antigram x five-bin-test-triage, heterosis: antigram spots one bad test, the child
finds tests whose bodies say the same thing twice). It asks: which tests say the same thing twice? Every function named
test* in every test_*.py under <dir> is parsed with ast; names (function, arguments, variables) are blanked, constants are
kept, so two tests that differ by an assert or a constant are NOT a group. Run on demand; no hook, no network.
Cost every session: 0 at start; one parse of the test files on demand. Measured: not measured. The card's kill test
(3 or more real duplicates in the repo's tests, and no false group) has not been run.
"""

from __future__ import annotations

import ast
import hashlib
import sys
from pathlib import Path


class Blank(ast.NodeTransformer):
    def visit_Name(self, node: ast.Name) -> ast.Name:
        return ast.copy_location(ast.Name(id="_", ctx=node.ctx), node)

    def visit_arg(self, node: ast.arg) -> ast.arg:
        return ast.copy_location(ast.arg(arg="_"), node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        self.generic_visit(node)
        node.name = "_"
        return node

    visit_AsyncFunctionDef = visit_FunctionDef


def blanked(func: ast.AST) -> str:
    """A hash of the function's body with every name blanked; equal hashes mean the same test."""
    copy = Blank().visit(ast.parse(ast.unparse(func)).body[0])
    return hashlib.sha256(ast.dump(copy, include_attributes=False).encode("utf-8")).hexdigest()


def scan(root: Path) -> dict:
    """{hash: [file::test, ...]} for every test function under root whose body hashes to the same value."""
    seen: dict = {}
    for path in sorted(root.rglob("test_*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                seen.setdefault(blanked(node), []).append(f"{path.as_posix()}::{node.name}")
    return {key: names for key, names in seen.items() if len(names) > 1}


def selftest() -> int:
    import tempfile
    top = Path(tempfile.mkdtemp(prefix="dupes-test-"))
    (top / "test_one.py").write_text("def test_a(x):\n    assert x + 1 == 2\n\ndef test_c():\n    assert 5 == 5\n",
                                     encoding="utf-8")
    (top / "test_two.py").write_text("def test_b(y):\n    assert y + 1 == 2\n\ndef test_d():\n    assert 5 == 6\n",
                                     encoding="utf-8")
    groups = list(scan(top).values())
    bad = []
    named = [sorted(name.rsplit("/", 1)[-1] for name in g) for g in groups]
    bad += ["renamed twin not grouped"] * (named != [["test_one.py::test_a", "test_two.py::test_b"]])
    bad += ["constant difference grouped"] * (any("test_d" in " ".join(g) for g in named))
    bad += ["plain helper counted as a test"] * (any("test_c" in " ".join(g) for g in named))
    print("DUPES " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        print(__doc__.split("\n\n")[1].strip())
        sys.exit(2)
    found = scan(Path(sys.argv[1]))
    for names in found.values():
        print("group: " + ", ".join(names))
    print(f"{len(found)} group(s) of duplicate tests")
