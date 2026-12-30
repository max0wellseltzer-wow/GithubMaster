"""lift.tests: at Stop, run the workspace's one test command; a failure sends the session back with the trimmed evidence.

    Stop hook:  python -S -B .claude/hooks/lift_tests.py --hook
    python lift_tests.py --selftest

The command is GHM_TEST_CMD (settings env) or the first line of .claude/test-command that is not blank or a # comment.
With neither it is silent, and also when nothing changed since the session began or since its last check here (no
changed or new file written, no commit or checkout: a question about red tests is not a false "done"). It runs in the checkout (shell, GHM_TEST_SECS seconds at most, 300 unset). Exit 0: silent.
Otherwise it blocks with the command, its exit code, the lines that name failing tests and the last 25 lines of output
(at most 2,500 characters). When
the Stop is itself the result of a block (stop_hook_active) it stays silent, so it costs at most one extra turn.
When the command passes it also reads each changed or new test_*.py (one `git status`) and blocks once, naming test
functions with no assert, pytest.raises or assert* method call (unittest assertEqual, mock assert_called_once).
Carries the assert-less test check from assay.count (folded 2026-12-18); cost: one git status per passing Stop.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import time
from datetime import datetime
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


STATE = "lift-tests.json"


def untouched(top: Path, ev: dict) -> bool:
    """True when no changed or new file was written, and HEAD did not move, since the session began or was last checked."""
    stamp = ""
    try:
        with open(str(ev.get("transcript_path") or ""), encoding="utf-8", errors="replace") as rows:
            stamp = next((m[1] for m in (re.search(r'"timestamp":\s*"([^"]+)"', row) for row in rows) if m), "")
        since = datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (OSError, ValueError):
        return False                                # no transcript to say when it began: check, as before
    since = max(since, float(kit.load(top, STATE).get(str(ev.get("session_id") or "")) or 0))
    for line in kit.git(top, "status", "--porcelain", "-uall").splitlines():
        path = top / line[3:].split(" -> ")[-1].strip('"')
        while not path.exists():                    # a deleted file: its folder was written
            path = path.parent
        if path.stat().st_mtime > since and ".claude" not in path.relative_to(top).parts[:1]:
            return False
    log = kit.git_path(top, "logs/HEAD")
    return not (log and log.is_file() and log.stat().st_mtime > since)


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
    if not cmd or ev.get("stop_hook_active") or ev.get("hook_event_name") != "Stop" or untouched(top, ev):
        return None
    try:
        return checked(top, cmd, env)
    finally:
        kit.save(top, STATE, {str(ev.get("session_id") or ""): time.time()})


def checked(top: Path, cmd: str, env: dict) -> dict | None:
    """The answer to one run of the command: None when it passes and every changed test asserts something."""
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
    said = (done.stdout + done.stderr).strip().splitlines()
    named = [x[:200] for x in said[:-25] if re.match(r"(?:FAIL|FAILED|ERROR)\b[: ]", x)][:5]
    tail = "\n".join([*named, *["..."] * bool(named), "\n".join(said[-25:])[-2000 + min(500, sum(map(len, named))):]])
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
    # 2026-12-24: a question was answered with "fix it" for tests that were red before; the failing test's name was cut off
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "t")
    note = kit.home(top) / "t.jsonl"
    note.write_text('{"type": "mode"}\n{"type": "user", "timestamp": "2099-01-01T00:00:00.000Z"}\n', encoding="utf-8")
    now = {**ev, "transcript_path": str(note), "session_id": "s"}
    bad += ["spoke of red tests in a session that changed nothing"] * (reply(now, fail) is not None)
    note.write_text(note.read_text(encoding="utf-8").replace("2099", "2001"), encoding="utf-8")
    bad += ["a commit made in the session was not checked"] * (reply(now, fail) is None)
    bad += ["the same failure was told again with nothing changed since"] * (reply(now, fail) is not None)
    (top / "a.py").write_text("x = 1\n", encoding="utf-8")
    bad += ["a new file was not checked"] * (reply(now, fail) is None)
    long = {"GHM_TEST_CMD": f"{py} -c \"print('FAIL: test_far (t.T.test_far)'); print('x' * 90 + chr(10)) ; [print('line', i, 'y' * 80) for i in range(60)]; raise SystemExit(1)\""}
    got = (reply(ev, long) or {}).get("reason", "")
    bad += [f"the failing test's name was cut off: {got[:200]!r}"] * ("test_far" not in got or "line 59" not in got or len(got) > 2600)
    return kit.report("lift.tests", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
