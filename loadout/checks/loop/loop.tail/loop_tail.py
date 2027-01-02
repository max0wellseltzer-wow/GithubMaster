"""loop.tail: a command's output that ends in the same failing block over and over is named as stuck.

    PostToolUse, PostToolUseFailure, UserPromptSubmit hook:  python -S -B .claude/hooks/loop_tail.py --hook
    python loop_tail.py FILE...      the same test on saved logs; exit 1 if one ends going round
    python loop_tail.py --selftest

A retry loop inside ONE command (a server that cannot reach its database, a script that tries forever) is one tool
call, so loop.repeat never sees it: the session reads the output, waits, and reads it again. This looks at the end of
what a command printed (Bash, PowerShell, Monitor, BashOutput, TaskOutput): when the last lines are one block of 1 to
8 lines, 6 times or more, and the block says something failed or is being retried, it says so once, with the block.
Blank lines are skipped; clock times, dates, "took 3s" durations and the number after "attempt", "retry" or "try" are
blanked first, so a loop that stamps or numbers its rounds is still one block. Every other number counts, so progress
(step 1, step 2) is not a loop. Up to 2 closing lines after the repeats ("Terminated", an exit code) are looked past.
It refuses nothing and stops no process.

Why: vLLM (Apache-2.0, vllm/v1/core/sched/utils.py) ends a model's answer whose tail repeats with any period; the same
test on lines, with loop.repeat's rule that a moving result is not a loop, fits a command stuck going round.
Cost every session: one hook process after each shell call; no tokens unless it speaks (about 100).
Not caught: a loop whose rounds differ by an id, a port or a count; one that prints nothing; one that says no failure
word (a wait that prints only "sleeping").
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

STATE = "loop-tail.json"
TOOLS = ("Bash", "PowerShell", "Monitor", "BashOutput", "TaskOutput")
TIMES, PERIOD, CLOSING, LOOK, SIZE = 6, 8, 2, 400, 100_000
BLUR = (
    re.compile(r"\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?:Z|[+-]\d\d:?\d\d)?)?|\b\d\d:\d\d:\d\d(?:[.,]\d+)?\b"),
    re.compile(r"(?i)(?<=\btook )\d+(?:\.\d+)?\s?(?:ms|s)\b|(?<=\bafter )\d+(?:\.\d+)?\s?(?:ms|s)\b"),
    re.compile(r"(?i)(?<=\battempt )#?\d+(?:\s?(?:/|of)\s?\d+)?|(?<=\bretry )#?\d+(?:\s?(?:/|of)\s?\d+)?|(?<=\btry )#?\d+(?:\s?(?:/|of)\s?\d+)?"),
)
NO_FAILURE = re.compile(r"""(?i)["']?\b(?:errors?|failures?|failed|exception)\b["']?\s*[:=]\s*(?:null|none|nil|0|false|\[\]|""|'')(?![\w.])""")
FAILING = re.compile(r"(?i)error|fail|refused|timed? ?out|retry|retrying|reconnect|unable|cannot|can't|could not|"
                     r"denied|unavailable|unreachable|not ready|exception|not found|no such|waiting for")


def blur(line: str) -> str:
    for pattern in BLUR:
        line = pattern.sub("#", line)
    return line.strip()


def going_round(text: str) -> tuple | None:
    """(block of lines, times) when `text` ends in a failing block repeated TIMES or more, else None."""
    raw = [line for line in text[-SIZE:].splitlines() if line.strip()][-LOOK:]
    lines = [blur(line) for line in raw]
    for closing in range(CLOSING + 1):
        end = len(lines) - closing
        for period in range(1, PERIOD + 1):
            start = end - period
            while start > 0 and lines[start - 1] == lines[start - 1 + period]:
                start -= 1
            times = (end - start) // period
            if times >= TIMES and any(FAILING.search(NO_FAILURE.sub("", x)) for x in lines[end - period:end]):
                return raw[end - period:end], times
    return None


def printed(ev: dict) -> str:
    """Every string a shell result or its error holds, output before errors."""
    got = ev.get("tool_response", ev.get("error"))
    if isinstance(got, dict):
        got = got.get("task", got)                      # TaskOutput wraps its job
        return "\n".join(str(got[k]) for k in ("stdout", "output", "stderr") if got.get(k))
    return got if isinstance(got, str) else ""


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    if name == "UserPromptSubmit":
        if kit.prompt(ev).strip():
            kit.save(kit.root(ev), STATE, [])           # the person spoke: a loop still there is said again
        return None
    if ev.get("tool_name") not in TOOLS:
        return None
    found = going_round(printed(ev))
    if not found:
        return None
    block, times = found
    top = kit.root(ev)
    said = kit.load(top, STATE, [])
    mark = hashlib.sha256(f"{ev.get('session_id')}|{ev.get('agent_id')}|{[blur(x) for x in block]}".encode("utf-8", "replace")).hexdigest()[:16]
    if mark in said:
        return None
    kit.save(top, STATE, (said + [mark])[-32:])
    shown = "\n".join("    " + line.strip()[:160] for line in block)
    return kit.context(name, f"[loop.tail] This output ends in the same {len(block)}-line block {times} times:\n{shown}\n"
                             "Whatever printed it is going round: waiting or reading it again will not change it. Stop it "
                             "if it still runs, and fix what the block names.")


def selftest() -> int:
    top = kit.sandbox()
    bad = []

    def say(out, sid="s", tool="Bash", event="PostToolUse", **more):
        got = reply({"hook_event_name": event, "cwd": str(top), "session_id": sid, "tool_name": tool,
                     **(more or {"tool_response": {"stdout": out, "stderr": ""}})})
        return got["hookSpecificOutput"]["additionalContext"] if got else ""

    stuck = "starting\n" + "".join(f"12:00:{i:02} connect attempt {i}: Connection refused\n" for i in range(9))
    bad += ["a numbered, timestamped retry loop was not named"] * ("9 times" not in say(stuck))
    bad += ["the same loop was said twice"] * bool(say(stuck))
    bad += ["another session did not hear it"] * (not say(stuck, sid="t"))
    reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "s", "prompt": "go on"})
    bad += ["not said again after the person spoke"] * (not say(stuck))
    bad += ["a two-line cycle was missed"] * ("2-line" not in say("ping db\nerror: no route\n" * 7, sid="u"))
    bad += ["closing lines hid the loop"] * (not say("retrying in 5s\n" * 8 + "Terminated\nexit code 143\n", sid="v"))
    bad += ["a failed command was not read"] * (not say("", sid="w", event="PostToolUseFailure", error="timeout, retrying\n" * 8))
    bad += ["a TaskOutput job was not read"] * (not say("", sid="x", tool="TaskOutput", tool_response={"task": {"output": "waiting for lock\n" * 8}}))
    bad += ["progress was called a loop"] * bool(say("".join(f"file {i}: error count 0\n" for i in range(20)), sid="p"))
    bad += ["an empty error field read as a failure"] * bool(say('{\n  "error": null\n},\n' * 10, sid="n"))
    bad += ["five rounds were enough"] * bool(say("connection refused\n" * 5, sid="q"))
    bad += ["repeated lines with no failure were called stuck"] * bool(say("ok\n" * 30 + "=" * 20, sid="r"))
    bad += ["a loop the output got past was called stuck"] * bool(say("refused\n" * 9 + "connected\nready\nserving\n", sid="y"))
    bad += ["a file read was judged"] * bool(say("refused\n" * 9, sid="z", tool="Read"))
    bad += ["a malformed event spoke"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_response": 3}) is not None)
    return kit.report("loop.tail", bad)


def main(paths: list) -> int:
    found = 0
    for path in paths:
        got = going_round(Path(path).read_text(encoding="utf-8", errors="replace"))
        if got:
            found = 1
            print(f"{path}: ends in the same {len(got[0])}-line block {got[1]} times: {got[0][0].strip()[:120]}")
    return found


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:] and sys.argv[1] != "--hook":
        sys.exit(main(sys.argv[1:]))
    kit.run(reply)
