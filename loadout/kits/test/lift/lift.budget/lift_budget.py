"""lift.budget: on a red pytest run, the output the session reads is cut to a byte budget, failures first.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/lift_budget.py --hook     BUDGET env, default 1200 bytes
    python lift_budget.py --selftest

Card 294 (test/lift; bred from lift.delta x cheapest-falsifier-first, crossover: delta shows what changed, the child caps
the test output and keeps failures first). It asks: how do I see a red run in under N tokens? For a Bash call with
'pytest' in it whose output has failures, the result is replaced by: each failure header (the node name), the last
assert or E line under it, and the FAILED summary lines; passing lines are dropped; the whole is cut to BUDGET bytes.
A green run, and any other command, is left alone (no replacement). Cost every session: one hook run per pytest call;
at most BUDGET bytes back on a red run. Measured: not measured. The card's kill test (every failing node name shown on
20 logs; under 40 percent saved on red runs is a fault) has not been run.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

HEADER = re.compile(r"^_{3,} (.+?) _{3,}$")
SHOUT = re.compile(r"^(?:FAILED|ERROR) ")
ASSERT = re.compile(r"^E\s")


def budget() -> int:
    try:
        return max(200, int(os.environ.get("BUDGET", "1200")))
    except ValueError:
        return 1200


def squeeze(text: str, cap: int) -> str:
    """Failure headers, the last E line under each, and the FAILED summary; cut to cap bytes."""
    kept, blocks = [], []
    for line in text.splitlines():
        head = HEADER.match(line)
        if head:
            blocks.append([line, None])
        elif ASSERT.match(line) and blocks:
            blocks[-1][1] = line
        elif SHOUT.match(line):
            kept.append(line)
    for head, err in blocks:
        kept.append(head)
        if err:
            kept.append(err)
    out = "\n".join(dict.fromkeys(kept)) + "\n"
    raw = out.encode("utf-8")
    if len(raw) <= cap:
        return out
    return raw[:cap - 20].decode("utf-8", errors="ignore") + "\n...[cut to budget]\n"


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse" or "pytest" not in kit.command(ev):
        return None
    resp = ev.get("tool_response")
    if not isinstance(resp, dict):
        return None
    text = str(resp.get("stdout") or "") + "\n" + str(resp.get("stderr") or "")
    if not re.search(r"^(?:FAILED|ERROR) |^_{3,} .+ _{3,}$", text, re.M):
        return None
    return kit.replace(resp, squeeze(text, budget()))


def selftest() -> int:
    noisy = "\n".join(f"tests/test_ok.py::test_{n} PASSED" for n in range(60))
    red = (noisy + "\n" + "=" * 20 + "\n____ test_bad_one ____\n" + "x = 1\n" * 40 + "E   assert 1 == 2\n"
           + "____ test_bad_two ____\nE   KeyError: 'k'\n" + "FAILED tests/test_bad.py::test_bad_one - assert 1 == 2\n"
           + "FAILED tests/test_bad.py::test_bad_two - KeyError\n" + "2 failed, 60 passed\n")
    ev = lambda out, cmd="pytest -q": {"hook_event_name": "PostToolUse", "tool_name": "Bash",
                                       "tool_input": {"command": cmd}, "tool_response": {"stdout": out, "stderr": ""}}
    bad = []
    got = (reply(ev(red)) or {}).get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    bad += ["a failing node name lost"] * ("test_bad_one" not in got or "test_bad_two" not in got)
    bad += ["over the byte budget"] * (len(got.encode("utf-8")) > budget())
    bad += ["under 40 percent saved"] * (len(got) > 0.6 * len(red))
    bad += ["spoke on a green run"] * (reply(ev(noisy)) is not None)
    bad += ["spoke on a plain command"] * (reply(ev(red, "ls -la")) is not None)
    return kit.report("LIFT.BUDGET", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
