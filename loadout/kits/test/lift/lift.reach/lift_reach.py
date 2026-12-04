"""lift.reach: after an edit, runs only the test files that import the edited module, and reports the result.

    PostToolUse hook (Edit, Write):  python -S -B .claude/hooks/lift_reach.py --hook
    python lift_reach.py --selftest

Why: card 300, bred from tests.syntax x lift.changed (mediant). After one edit the question is "which tests can this
break?". The hook scans the checkout's test_*.py files with ast, keeps those that import the edited module by its name
(or is itself the edited test), and runs pytest on just those. It says "N test file(s) pass", or names the first
FAILED node. Silent when no test imports the edited module.
Cost every session: one ast scan of the test files per edit; one targeted pytest run when something imports it.
Measured: not measured.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def importers(top: Path, module: str) -> list[Path]:
    """The test files under the checkout that import `module` (matched on its last dotted part)."""
    found = []
    for test in sorted(top.rglob("test_*.py")):
        if {".git", "__pycache__"} & set(test.parts):
            continue
        try:
            tree = ast.parse(test.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError:
            continue
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names += [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names += [node.module or ""] + [alias.name for alias in node.names]
        if any(name.split(".")[-1] == module for name in names if name):
            found.append(test)
    return found


def run_targets(top: Path, files: list[Path]) -> str:
    """One pytest run over the given files, reported in one line."""
    args = [sys.executable, "-m", "pytest", "-q", "--tb=no", "-p", "no:cacheprovider"]
    try:
        quiet = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}   # no stale .pyc of an edited test
        got = subprocess.run(args + [str(f.relative_to(top)) for f in files], cwd=str(top), capture_output=True,
                             text=True, timeout=120, env=quiet)
    except subprocess.TimeoutExpired:
        return "lift.reach: the targeted run did not finish in 120 seconds"
    if "No module named pytest" in got.stderr:
        return "lift.reach: pytest is not installed, so the targeted run did not happen"
    if got.returncode == 0:
        return f"lift.reach: {len(files)} test file(s) pass"
    failed = [line for line in got.stdout.splitlines() if line.startswith("FAILED")]
    return "lift.reach: " + (failed[0] if failed else f"pytest exited {got.returncode}")


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Edit", "Write"):
        return None
    top = kit.root(ev)
    path = Path(str((ev.get("tool_input") or {}).get("file_path") or ""))
    if not path.is_absolute():
        path = top / path
    if path.suffix != ".py":
        return None
    targets = importers(top, path.stem)
    if path.name.startswith("test_"):
        targets = sorted(set(targets) | {path})
    if not targets:
        return None
    return kit.context("PostToolUse", run_targets(top, targets))


def selftest() -> int:
    top = kit.sandbox()

    def put(name: str, body: str) -> Path:
        target = top / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
        return target

    def edit(target: Path) -> dict | None:
        return reply({"hook_event_name": "PostToolUse", "tool_name": "Edit", "cwd": str(top),
                      "tool_input": {"file_path": str(target)}})

    module = put("lib/calc.py", "def add(a, b):\n    return a + b\n")
    put("tests/test_calc.py", "from lib.calc import add\n\ndef test_add():\n    assert add(1, 2) == 3\n")
    put("tests/test_other.py", "def test_unrelated():\n    assert False\n")
    bad = []
    got = str(edit(module))
    bad += ["the importing test did not pass or was not counted"] * ("1 test file(s) pass" not in got)
    bad += ["a test that does not import the module was run"] * ("unrelated" in got)
    put("tests/test_calc.py", "from lib.calc import add\n\ndef test_add():\n    assert add(1, 2) == 4\n")
    bad += ["a failing importer was not named"] * ("test_calc.py::test_add" not in str(edit(module)))
    put("lib/loose.py", "VALUE = 1\n")
    bad += ["ran tests for a module nothing imports"] * (edit(top / "lib/loose.py") is not None)
    return kit.report("lift.reach", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
