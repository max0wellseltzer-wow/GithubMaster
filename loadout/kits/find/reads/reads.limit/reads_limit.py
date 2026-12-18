"""reads.limit: a Read of a long file with no limit gets a 400-line limit and a note of the lines left out.

    PreToolUse hook (Read):  python -S -B .claude/hooks/reads_limit.py --hook
    python reads_limit.py --selftest

Card 238, bred from `reads.outline` x `context-audit` (heterosis: reads.outline works only when a file has a parser;
the child adds a `limit` to any Read that has none, so no file enters whole by accident). A Read with no `limit`
of a file over 400 lines gets `limit` 400 in its input, and a note says how many lines are left out and that
`offset` and `limit` reach the rest. A Read that already has a limit is untouched. The allow decision is only the
one that carries the changed input; a deny rule in the settings still refuses the read.
Floor (card): a Read with a limit is untouched (0 changes in 200); not re-run here.
Cost every session: one hook run per Read; the file is counted once, the note is about 120 bytes when it acts.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 400


def count_lines(path: Path) -> int:
    with path.open("rb") as handle:
        return sum(1 for _ in handle)


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input")
    if ev.get("hook_event_name") != "PreToolUse" or ev.get("tool_name") != "Read" or not isinstance(ask, dict):
        return None
    if ask.get("limit") or not ask.get("file_path"):
        return None
    path = Path(str(ev.get("cwd") or ".")) / str(ask["file_path"])
    if not path.is_file():
        return None
    total = count_lines(path)
    if total <= CAP:
        return None
    note = (f"[reads.limit: {path.name} has {total} lines; the first {CAP} are read. "
            f"{total - CAP} lines more: pass offset and limit for them.]")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                   "updatedInput": {**ask, "limit": CAP}, "additionalContext": note}}


def selftest() -> int:
    top = kit.sandbox()
    big, small = top / "long.txt", top / "short.txt"
    big.write_text("".join(f"row {n}\n" for n in range(1000)), encoding="utf-8")
    small.write_text("a\nb\n", encoding="utf-8")
    ask = lambda path, **more: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Read",  # noqa: E731
                                "tool_input": {"file_path": str(path), **more}}
    bad = []
    got = (reply(ask(big)) or {}).get("hookSpecificOutput", {})
    bad += ["a long Read got no 400 limit"] * (got.get("updatedInput", {}).get("limit") != 400)
    bad += ["the lines left out were not counted"] * ("600 lines more" not in got.get("additionalContext", ""))
    bad += ["a short file was limited"] * (reply(ask(small)) is not None)
    bad += ["a Read with its own limit was changed"] * (reply(ask(big, limit=50)) is not None)
    bad += ["another tool was changed"] * (reply({**ask(big), "tool_name": "Bash"}) is not None)
    return kit.report("READS LIMIT", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
