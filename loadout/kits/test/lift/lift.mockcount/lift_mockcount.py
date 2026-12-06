"""lift.mockcount: warns when a test edit has three more mock calls than asserts.

    PostToolUse hook (Edit, Write):  python -S -B .claude/hooks/lift_mockcount.py --hook
    python lift_mockcount.py --selftest

Why: card 297, bred from lift.cage x falsifier-view (crossover). A test made mostly of mocks checks the mocks and
refutes nothing, so the question is "is this test checking the code or the mocks?". The hook counts Mock, MagicMock,
AsyncMock and patch calls (decorators included) against assert statements and assert* calls, in a file named
test_*.py only. It warns when mocks minus asserts is 3 or more; a file with 2 mocks never warns.
Cost every session: one hook run per test-file edit, one read of that file; 0 bytes of output when fine.
Measured: not measured.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MOCK_CALLS = {"Mock", "MagicMock", "AsyncMock", "patch"}


def mock_balance(text: str) -> tuple[int, int]:
    """(mock calls, asserts) in one test file's source; (0, 0) when the source does not parse."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return 0, 0
    mocks = asserts = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert):
            asserts += 1
        elif isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            mocks += name in MOCK_CALLS
            asserts += name.startswith("assert")
    return mocks, asserts


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Edit", "Write"):
        return None
    ask = ev.get("tool_input") or {}
    path = Path(str(ask.get("file_path") or ""))
    if not path.name.startswith("test_") or path.suffix != ".py":
        return None
    if not path.is_absolute():
        path = kit.root(ev) / path
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    mocks, asserts = mock_balance(text)
    if mocks - asserts < 3:
        return None
    return kit.context("PostToolUse", f"lift.mockcount: {path.name} has {mocks} mock calls and {asserts} asserts. "
                       "Check the code, not the mocks: a test made of mocks refutes nothing.")


def selftest() -> int:
    top = kit.sandbox()

    def write_test(name: str, body: str, tool: str = "Write") -> dict | None:
        target = top / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        return reply({"hook_event_name": "PostToolUse", "tool_name": tool, "cwd": str(top),
                      "tool_input": {"file_path": str(target)}})

    two_mocks = "from unittest.mock import Mock\n\ndef test_two():\n    m = Mock()\n    n = Mock()\n"
    mock_heavy = ("from unittest.mock import Mock, patch\n\ndef test_heavy():\n    a = Mock()\n    b = Mock()\n"
                  "    c = patch('x')\n    d = Mock()\n    assert a\n")
    balanced = ("from unittest.mock import Mock\n\ndef test_even():\n    a = Mock()\n    b = Mock()\n    c = Mock()\n"
                "    assert a\n    assert b\n    assert c\n")
    bad = []
    bad += ["warned on two mocks with no asserts"] * (write_test("tests/test_two.py", two_mocks) is not None)
    found = write_test("tests/test_heavy.py", mock_heavy, tool="Edit")
    bad += ["no warning on four mocks and one assert"] * (found is None)
    bad += ["the warning does not name the hook"] * ("lift.mockcount" not in str(found or ""))
    bad += ["warned on a file that is not a test"] * (write_test("app.py", mock_heavy) is not None)
    bad += ["warned on a balanced test"] * (write_test("tests/test_even.py", balanced) is not None)
    bad += ["warned on a Bash event"] * (reply({"tool_name": "Bash", "tool_input": {"command": "ls"}}) is not None)
    return kit.report("lift.mockcount", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
