"""receipts.census: Counts failed tool steps by kind, from a ledger that gets one row per failed call.

    PostToolUse hook, matcher Bash|Edit|Write:  python -S -B .claude/hooks/receipts_census.py --hook
        fires on a non-zero result only; appends {tool, exit, error} (error: the first 80 bytes) to census.jsonl
    python -S -B .claude/hooks/receipts_census.py --counts     prints counts by tool, then by error start
    python receipts_census.py --selftest

The ledger is in the git folder (hookkit's home), never tracked. Silent always: the hook answers nothing, so the session
sees no change. A result is failed when its exit code is non-zero, or its is_error flag is true; the exit code is read
from exit_code or exitCode, whichever the tool gives, and a result with neither is taken as a success.
Why: card 110 (bred from `failed-step-census` x `ledger.record`, crossover): census counts failed steps by kind; record
writes a row; this child writes a row for each failed call and prints counts by kind, to show which failures a workspace
meets most. The top kind may be one the user already knows; then no rule follows, which is the card's own kill test.
Cost every session: 0 at start; one append a failed call, no slower than 20 ms on a long task. Stdlib only.
Measured: not measured (the 20 ms floor is not timed).
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LEDGER = "census.jsonl"


def failed(response) -> tuple:
    """(failed?, exit code or None, error text) for one tool response."""
    if not isinstance(response, dict):
        return False, None, ""
    code = response.get("exit_code", response.get("exitCode"))
    bad = (code not in (None, 0)) or response.get("is_error") is True
    text = str(response.get("stderr") or response.get("error") or response.get("stdout") or "")
    return bool(bad), code, text.encode("utf-8")[:80].decode("utf-8", errors="ignore")


def rows(top: Path) -> list:
    path = kit.home(top) / LEDGER
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PostToolUse":
        return None
    bad, code, text = failed(ev.get("tool_response"))
    if not bad:
        return None
    top = kit.root(ev)
    path = kit.home(top) / LEDGER
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as ledger:
        ledger.write(json.dumps({"tool": str(ev.get("tool_name") or ""), "exit": code, "error": text}) + "\n")
    return None


def counts(top: Path) -> str:
    got = rows(top)
    by_tool = collections.Counter(row["tool"] for row in got)
    by_error = collections.Counter(row["error"][:40] for row in got)
    lines = [f"{n} failed {tool}" for tool, n in by_tool.most_common()]
    lines += [f"{n} error starting {text!r}" for text, n in by_error.most_common(5)]
    return "\n".join(lines) or "no failed steps in the ledger"


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}   # noqa: E731
    bad = []
    bad += ["a successful call was recorded"] * (reply(ev("PostToolUse", tool_name="Bash",
                                                          tool_response={"exit_code": 0, "stdout": "ok"})) is not None)
    bad += ["a successful call wrote a row"] * (rows(top) != [])
    bad += ["the hook answered on a failure"] * (reply(ev("PostToolUse", tool_name="Bash",
                                                          tool_response={"exit_code": 1, "stderr": "boom"})) is not None)
    reply(ev("PostToolUse", tool_name="Edit", tool_response={"is_error": True, "error": "old_string not found"}))
    bad += [f"rows were {rows(top)}, want 2"] * (len(rows(top)) != 2)
    bad += ["the error text was not kept"] * (not rows(top) or rows(top)[0]["error"] != "boom")
    bad += ["counts did not name Bash"] * ("1 failed Bash" not in counts(top))
    bad += ["an empty ledger was not reported"] * (counts(kit.sandbox()) != "no failed steps in the ledger")
    return kit.report("receipts.census", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--counts"]:
        print(counts(kit.root({"cwd": "."})))
        sys.exit(0)
    kit.run(reply)
