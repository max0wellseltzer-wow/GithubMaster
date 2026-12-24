"""Flips one comparison or addition in a copy of a source file and runs the test once against the copy.

    python -S -B .claude/hooks/assay_flip.py src.py test.py
    python assay_flip.py --selftest

Why: a passing test proves only that it passes, not that it notices a wrong result (card 285, crossed from lift.tests
and falsifier-view: lift.tests proves a test passes; this proves it can fail, by changing the code it covers).
The first ==, < or + in src.py is flipped (== to !=, < to >=, + to -) with ast, in a copy written under
scratch/flip/. The copy of the test is run once with pytest from that folder, so `import <module>` in the test
finds the mutant. It prints KILLED when the test fails on the mutant, SURVIVED when it still passes, and NOTHING TO
FLIP when the file has none of the three. The original src.py is never written to: the selftest checks its hash.
The test is run on an unflipped copy first: red there, it proves nothing, so the answer is RED BEFORE THE FLIP, exit 1.
Cost: 0 at start; two test runs per call; run on demand.
Measured: not measured.
"""

from __future__ import annotations

import ast
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

FLIPS = {ast.Eq: ast.NotEq, ast.Lt: ast.GtE, ast.Add: ast.Sub}


class FlipFirst(ast.NodeTransformer):
    """Replaces the first matching operator in source order; `done` says whether one was found."""

    def __init__(self) -> None:
        self.done = False

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        for i, op in enumerate(node.ops):
            if not self.done and type(op) in FLIPS:
                node.ops[i] = FLIPS[type(op)]()
                self.done = True
        return self.generic_visit(node)

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        if not self.done and type(node.op) is ast.Add:
            node.op = ast.Sub()
            self.done = True
        return self.generic_visit(node)


def flipped_source(source: str) -> str | None:
    """The source with its first flip applied, or None when there is nothing to flip."""
    tree = FlipFirst()
    new = tree.visit(ast.parse(source))
    if not tree.done:
        return None
    return ast.unparse(ast.fix_missing_locations(new)) + "\n"


def judge(src: Path, test: Path) -> str:
    """KILLED, SURVIVED, NOTHING TO FLIP or RED BEFORE THE FLIP for one source file and its test file."""
    original = src.read_text(encoding="utf-8")
    text = flipped_source(original)
    if text is None:
        return "NOTHING TO FLIP"
    red = []
    for code in (original, text):                  # each in a folder of its own: no cached module of the other
        work = Path(tempfile.mkdtemp(prefix="flip-"))
        (work / src.name).write_text(code, encoding="utf-8")
        (work / test.name).write_text(test.read_text(encoding="utf-8"), encoding="utf-8")
        red.append(subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", test.name], cwd=str(work),
                                  capture_output=True, text=True).returncode != 0)
        if red == [True]:
            return "RED BEFORE THE FLIP"
    return "KILLED" if red[1] else "SURVIVED"


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp())
    src = work / "addmod.py"
    src.write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")
    test = work / "test_addmod.py"
    test.write_text("from addmod import add\n\ndef test_add():\n    assert add(1, 2) == 3\n", encoding="utf-8")
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    bad += ["a test that checks the result did not kill the flip"] * (judge(src, test) != "KILLED")
    bad += ["the source file changed"] * (hashlib.sha256(src.read_bytes()).hexdigest() != digest)
    lazy = work / "lazymod.py"
    lazy.write_text("def g(x):\n    y = x + 1\n    return 42\n", encoding="utf-8")
    lazy_test = work / "test_lazymod.py"
    lazy_test.write_text("from lazymod import g\n\ndef test_g():\n    assert g(0) == 42\n", encoding="utf-8")
    bad += ["a test that ignores the flipped line did not survive"] * (judge(lazy, lazy_test) != "SURVIVED")
    broken = work / "test_broken.py"
    broken.write_text("from addmod import add\n\ndef test_add():\n    raise RuntimeError(\"cannot run\")\n", encoding="utf-8")
    bad += ["a test that was red before the flip was called a kill"] * (judge(src, broken) != "RED BEFORE THE FLIP")
    plain = work / "constmod.py"
    plain.write_text("VALUE = 'text'\n", encoding="utf-8")
    bad += ["a file with nothing to flip was judged"] * (judge(plain, lazy_test) != "NOTHING TO FLIP")
    for item in bad:
        print("  " + item)
    print("ASSAY.FLIP FAILED" if bad else "ASSAY.FLIP OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 3:
        sys.exit("usage: assay_flip.py src.py test.py")
    said = judge(Path(sys.argv[1]), Path(sys.argv[2]))
    print(said)
    sys.exit(said == "RED BEFORE THE FLIP")
