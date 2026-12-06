"""deny.widesearch: refuses a Grep or Glob that would return more than 200 hits, and gives the count.

    PreToolUse (Grep|Glob) hook:  python -S -B .claude/hooks/deny_widesearch.py --hook
    python deny_widesearch.py --selftest

Card 230, bred from deny.base x reads.fence (crossover). deny.base blocks named paths and reads.fence blocks big files;
this counts a search before it runs, with a stdlib walk of the search path capped at 2 seconds. Grep counts matching
files (or matching lines in content mode), Glob counts matching paths. Over 200 is refused with the count in the reason,
so the model can narrow it. Under 200 is silent, and so is a count that runs out of time. The walk skips .git and
any path that does not read as UTF-8 text.
Cost every session: one hook run per Grep or Glob, which walks the path once; nothing read at start.
Measured: not measured.
"""

from __future__ import annotations

import fnmatch
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LIMIT, BUDGET = 200, 2.0


def count_hits(ev: dict) -> int | None:
    ask = ev.get("tool_input") or {}
    ask = ask if isinstance(ask, dict) else {}
    base = Path(str(ask.get("path") or ev.get("cwd") or "."))
    stop = time.monotonic() + BUDGET
    count = 0
    if ev.get("tool_name") == "Glob":
        try:
            for _ in base.glob(str(ask.get("pattern") or "")):
                count += 1
                if count > LIMIT or time.monotonic() > stop:
                    return count if count > LIMIT else None
        except (NotImplementedError, ValueError):
            return None
        return count
    try:
        rx = re.compile(str(ask.get("pattern") or ""))
    except re.error:
        return None
    files = [base] if base.is_file() else (p for p in base.rglob("*") if p.is_file() and ".git" not in p.parts)
    content = ask.get("output_mode") == "content"
    for path in files:
        if time.monotonic() > stop:
            return None
        if ask.get("glob") and not fnmatch.fnmatch(path.name, str(ask["glob"])):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        count += sum(1 for line in text.splitlines() if rx.search(line)) if content else bool(rx.search(text))
        if count > LIMIT:
            return count
    return count


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Grep", "Glob"):
        return None
    count = count_hits(ev)
    if count is None or count <= LIMIT:
        return None
    return kit.deny(f"[deny.widesearch] over {LIMIT} hits ({count} counted before the stop). "
                    "Narrow the path, the glob or the pattern and search again.")


def selftest() -> int:
    top = kit.sandbox()
    for n in range(3):
        (top / f"few{n}.txt").write_text("needle here\n", encoding="utf-8")
    ev = lambda tool, **ask: {"cwd": str(top), "tool_name": tool, "tool_input": {"path": str(top), **ask}}
    bad = ["a search under the limit was denied"] * (reply(ev("Grep", pattern="needle")) is not None)
    bad += ["a search with no hits was denied"] * (reply(ev("Grep", pattern="zzz")) is not None)
    bad += ["a bad regex was denied"] * (reply(ev("Grep", pattern="(")) is not None)
    for n in range(250):
        (top / f"wide{n}.txt").write_text("needle needle\n", encoding="utf-8")
    denied = reply(ev("Grep", pattern="needle"))
    bad += ["a wide Grep was not denied"] * (denied is None)
    bad += ["the count is missing from the refusal"] * ("over 200 hits" not in str(denied))
    bad += ["a wide Glob was not denied"] * (reply(ev("Glob", pattern="wide*.txt")) is None)
    bad += ["a narrow Glob was denied"] * (reply(ev("Glob", pattern="few*.txt")) is not None)
    return kit.report("DENY WIDESEARCH", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
