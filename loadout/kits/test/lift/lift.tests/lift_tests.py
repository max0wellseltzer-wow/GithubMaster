"""lift.tests: at Stop, run the workspace's one test command; a failure sends the session back with the trimmed evidence.

    Stop hook:  python -S -B .claude/hooks/lift_tests.py --hook
    python lift_tests.py --selftest

The command is GHM_TEST_CMD (settings env) or the first line of .claude/test-command that is not blank or a # comment.
With neither it is silent. It runs in the checkout (shell, GHM_TEST_SECS seconds at most, 300 unset). Exit 0: silent.
Otherwise it blocks with the command, its exit code and the last 25 lines of output (at most 2,000 characters). When
the Stop is itself the result of a block (stop_hook_active) it stays silent, so it costs at most one extra turn.
When the command passes it also reads each changed or new test_*.py (one `git status`) and blocks once, naming test
functions with no assert, pytest.raises or assert* method call (unittest assertEqual, mock assert_called_once).
Carries the assert-less test check from assay.count (folded 2026-12-18); cost: one git status per passing Stop.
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


def wanted(top: Path, env: dict) -> str:
    if env.get("GHM_TEST_CMD"):
        return env["GHM_TEST_CMD"].strip()
    try:
        lines = (top / ".claude" / "test-command").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    return next((x.strip() for x in lines if x.strip() and not x.lstrip().startswith("#")), "")


def assertless(top: Path) -> list:
    """`file: name` for each test function with no assert in a changed or new test_*.py (assert, pytest.raises,
    or any call to a method named assert*: unittest assertEqual, mock assert_called_once)."""
    out = []
    for line in kit.git(top, "status", "--porcelain", "-uall").splitlines():
        rel = line[3:].split(" -> ")[-1].strip().strip('"')
        name = Path(rel).name
        if not (name.startswith("test_") and name.endswith(".py")):
            continue
        try:
            tree = ast.parse((top / rel).read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue
        for fn in ast.walk(tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)) and fn.name.startswith("test") and not any(
                    isinstance(n, ast.Assert) or (isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")).startswith("assert"))
                    or (isinstance(n, (ast.With, ast.AsyncWith)) and any(
                        isinstance(i.context_expr, ast.Call) and getattr(i.context_expr.func, "attr", getattr(i.context_expr.func, "id", "")) == "raises"
                        for i in n.items)) for n in ast.walk(fn)):
                out.append(f"{name}: {fn.name}")
    return out


def reply(ev: dict, env: dict | None = None) -> dict | None:
    env, top = os.environ if env is None else env, kit.root(ev)
    cmd = wanted(top, env)
    if not cmd or ev.get("stop_hook_active") or ev.get("hook_event_name") != "Stop":
        return None
    try:
        secs = int(env.get("GHM_TEST_SECS") or 300)
        done = subprocess.run(cmd, shell=True, cwd=top, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=secs)
    except subprocess.TimeoutExpired:
        return kit.block(f"lift.tests: `{cmd}` did not finish in {secs} s. Say why, or make it faster, before stopping.")
    except OSError as why:
        return kit.block(f"lift.tests: `{cmd}` could not run: {why}")
    if done.returncode == 0:
        bare = assertless(top)
        return kit.block("lift.tests: tests pass, but these changed tests have no assert (they cannot fail): "
                         + ", ".join(bare[:10]) + ". Add an assert, or say why not, before stopping.") if bare else None
    tail = "\n".join((done.stdout + done.stderr).strip().splitlines()[-25:])[-2000:]
    return kit.block(f"lift.tests: `{cmd}` failed (exit {done.returncode}). Fix it, or say what is left, before stopping:\n{tail}")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "Stop", "cwd": str(top)}
    bad = ["spoke with no test command"] * (reply(ev, {}) is not None)
    py = f'"{sys.executable}"'
    bad += ["spoke on a passing command"] * (reply(ev, {"GHM_TEST_CMD": f'{py} -c "print(1)"'}) is not None)
    fail = {"GHM_TEST_CMD": f"{py} -c \"import sys; print('boom 7'); sys.exit(3)\""}
    got = reply(ev, fail)
    bad += ["a failing command did not block with its output"] * (
        not got or got.get("decision") != "block" or "boom 7" not in got["reason"] or "exit 3" not in got["reason"])
    bad += ["blocked again inside a block"] * (reply({**ev, "stop_hook_active": True}, fail) is not None)
    (top / ".claude").mkdir()
    (top / ".claude" / "test-command").write_text(f"# the one command\n\n{py} -c \"raise SystemExit(1)\"\n", encoding="utf-8")
    bad += ["did not read .claude/test-command"] * (reply(ev, {}) is None)
    slow = reply(ev, {"GHM_TEST_CMD": f'{py} -c "import time; time.sleep(5)"', "GHM_TEST_SECS": "1"})
    bad += ["a command past its time did not block"] * (not slow or "did not finish" not in slow["reason"])
    (top / "test_bare.py").write_text("def test_ok():\n    assert 1\n\ndef test_empty():\n    x = 1\n", encoding="utf-8")
    kit.git(top, "add", "test_bare.py")
    ok = {"GHM_TEST_CMD": f'{py} -c "print(1)"'}
    bare = reply(ev, ok)
    bad += ["a changed test file with an assert-less test did not block"] * (
        not bare or "test_empty" not in bare["reason"] or "test_ok" in bare["reason"])
    kit.git(top, "rm", "-q", "-f", "test_bare.py")
    (top / "test_unit.py").write_text("import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n"
                                      "        self.assertEqual(1, 1)\n", encoding="utf-8")
    bad += ["unittest assertEqual counted as no assert"] * (reply(ev, ok) is not None)
    return kit.report("lift.tests", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
