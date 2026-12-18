"""PostToolUse hook (Edit|Write on test_*.py): warns for each test function that has no assert.

    PostToolUse hook (Edit|Write):  python -S -B .claude/hooks/assay_count.py --hook
    python assay_count.py --selftest

Why: a test with no assert passes whatever the code does, and it reads as coverage (card 284, crossed from lift.cage
and lift.antigram, and test-quality review: the cage fences the edit, this counts the asserts in it). For each
function named test* in the edited file, it counts ast Assert nodes and `pytest.raises` blocks (a `with` whose
context is a call to raises). A test with zero is named in one line of context for the session.
Silent: nothing for a file that is not test_*.py, for a file that does not parse, or when every test asserts.
Cost every session: one hook run per Edit or Write; 0 bytes when all tests assert.
Measured: not measured.
Builds the core only: counts asserts and raises per test; it does not look inside helper functions the test calls.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402


def is_raises(item: ast.withitem) -> bool:
    call = item.context_expr
    return isinstance(call, ast.Call) and (getattr(call.func, "attr", "") == "raises" or getattr(call.func, "id", "") == "raises")


def assert_count(func: ast.AST) -> int:
    """Assert statements plus pytest.raises blocks inside one function (nested ones included)."""
    total = 0
    for node in ast.walk(func):
        if isinstance(node, ast.Assert):
            total += 1
        elif isinstance(node, (ast.With, ast.AsyncWith)) and any(is_raises(item) for item in node.items):
            total += 1
    return total


def bare_tests(source: str) -> list:
    """Names of test functions (test* at any depth) with no assert, in file order."""
    tree = ast.parse(source)
    return [node.name for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")
            and assert_count(node) == 0]


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Edit", "Write", "MultiEdit"):
        return None
    path = Path(str((ev.get("tool_input") or {}).get("file_path") or ""))
    if not path.name.startswith("test_") or not path.name.endswith(".py"):
        return None
    try:
        source = path.read_text(encoding="utf-8")
        bare = bare_tests(source)
    except (OSError, SyntaxError, ValueError):
        return None
    if not bare:
        return None
    return kit.context("PostToolUse", f"{path.name}: no assert in {', '.join(bare)} (such a test cannot fail)")


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    ev = lambda name: {"tool_name": "Write", "tool_input": {"file_path": str(top / name)}, "cwd": str(top)}
    (top / "test_mixed.py").write_text(
        "import pytest\n\ndef test_good():\n    assert 1 == 1\n\n"
        "def test_raises():\n    with pytest.raises(ZeroDivisionError):\n        1 / 0\n\n"
        "def test_empty():\n    value = 3\n", encoding="utf-8")
    text = (reply(ev("test_mixed.py")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += [f"zero-assert test not named: {text!r}"] * ("test_empty" not in text)
    bad += ["a test with an assert or a raises was named"] * ("test_good" in text or "test_raises" in text)
    (top / "test_full.py").write_text("def test_a():\n    assert True\n\ndef test_b():\n    assert 2 > 1\n",
                                      encoding="utf-8")
    bad += ["silent case: every test asserts, yet it spoke"] * (reply(ev("test_full.py")) is not None)
    bad += ["a non-test file was checked"] * (reply(ev("helper.py")) is not None)
    return kit.report("assay.count", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
