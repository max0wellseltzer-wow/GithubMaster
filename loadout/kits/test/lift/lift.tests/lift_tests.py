"""lift.tests: at Stop, run the workspace's one test command; a failure sends the session back with the trimmed evidence.

    Stop hook:  python -S -B .claude/hooks/lift_tests.py --hook
    python lift_tests.py --selftest

The command is GHM_TEST_CMD (settings env) or the first line of .claude/test-command that is not blank or a # comment.
With neither it is silent. It runs in the checkout (shell, GHM_TEST_SECS seconds at most, 300 unset). Exit 0: silent.
Otherwise it blocks with the command, its exit code and the last 25 lines of output (at most 2,000 characters). When
the Stop is itself the result of a block (stop_hook_active) it stays silent, so it costs at most one extra turn.
"""

from __future__ import annotations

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
        return None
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
    return kit.report("lift.tests", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
