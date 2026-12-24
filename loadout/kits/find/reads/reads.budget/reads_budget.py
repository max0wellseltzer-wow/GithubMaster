"""reads.budget: a session may read files whole until it has spent a byte budget, then reads come back as outlines.

    PreToolUse hook, matcher Read:  python -S -B .claude/hooks/reads_budget.py --hook
    python -S -B .claude/hooks/reads_budget.py --selftest

The first FREE (40) reads of a task always pass whole. After that a read passes while the bytes passed so far plus
this file's size stay within BUDGET; past it the read is refused and the refusal carries the file's outline
(read_outline.py's outline function, trim.shell's helper, copied beside this script), so the next read can ask for the lines it needs. A
read with offset or limit is never counted or refused. The running total lives in scratch/reads_spent.json in the
git folder, never tracked. Silent when a read passes.
Why: card 222 of breed batch 03, bred from two pieces retired 2026-12-24, reads.outline (always shortens) x reads.once (skips repeats): the child
lets early work run whole and shortens only after a byte budget is spent, so early work loses nothing. Parents:
reads.outline, reads.once.
Cost every session: one hook run per Read; a small state read and write. Measured: not measured.
Carries the line cap on a whole-file Read from reads.limit (folded 2026-12-18): a read that passes the budget with no
offset or limit, of a file over 400 lines, goes on with limit 400 and a note of the lines left out.
Carries the tail read of a log from reads.logtail (folded 2026-12-18): a *.log read with no offset, over 120 lines,
goes on with offset and limit 120, so it starts at the tail. The budget counts the whole file either way (the safe side).
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = next((p for p in HERE.parents if p.name == "kits"), HERE)
sys.path[:0] = [str(KITS / "shrink" / "trim" / "trim.shell"), str(HERE), str(KITS)]   # beside it, or in the source tree
import hookkit as kit  # noqa: E402
from read_outline import outline  # noqa: E402

FREE, BUDGET, STATE = 40, 300_000, "scratch/reads_spent.json"
CAP, TAIL = 400, 120


def reads_shape(ask: dict, path: Path, text: str):
    """(changed tool input, note) for a passing whole-file read that should be cut, else None."""
    total = text.count("\n") + (not text.endswith("\n") and bool(text))
    if path.suffix == ".log" and total > TAIL:
        return ({**ask, "offset": total - TAIL + 1, "limit": TAIL},
                f"[reads.budget: {path.name} is a log of {total} lines; reading the tail, lines {total - TAIL + 1}-{total}.]")
    if total > CAP:
        return ({**ask, "limit": CAP},
                f"[reads.budget: {path.name} has {total} lines; the first {CAP} are read. {total - CAP} lines more: pass offset and limit.]")
    return None


def reads_decide(spent: dict, path: Path, text: str, budget: int = BUDGET) -> tuple:
    """(spent, refusal text or None). A refused read adds nothing to the running total."""
    spent["count"] = spent.get("count", 0) + 1
    size = len(text.encode("utf-8"))
    if spent["count"] <= FREE or spent.get("bytes", 0) + size <= budget:
        spent["bytes"] = spent.get("bytes", 0) + size
        return spent, None
    marks = outline(path, text)[:30]
    if len(marks) < 3:
        spent["bytes"] = spent.get("bytes", 0) + size
        return spent, None
    why = (f"[reads.budget: this task has read {spent['bytes']} bytes whole, over its {budget}-byte budget. "
           f"{path.name} ({size} bytes) comes back as its outline; read with offset and limit for the lines you need.]\n"
           + "\n".join(marks))
    return spent, why


def reply(ev: dict):
    ask = ev.get("tool_input") or {}
    path = Path(str(ask.get("file_path") or "")) if isinstance(ask, dict) else Path("")
    if ev.get("tool_name") != "Read" or ask.get("offset") or ask.get("limit") or not path.is_file():
        return None
    top = kit.root(ev)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    spent, why = reads_decide(kit.load(top, STATE, {}), path, text)
    kit.save(top, STATE, spent)
    if why:
        return kit.deny(why)
    shaped = reads_shape(ask, path, text)
    if not shaped:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                   "updatedInput": shaped[0], "additionalContext": shaped[1]}}


def selftest() -> int:
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    big = top / "big.md"
    big.write_text("# A\n" + "line\n" * 20 + "# B\n" + "line\n" * 20 + "# C\nend\n", encoding="utf-8")
    small = top / "small.md"
    small.write_text("# A\nx\n", encoding="utf-8")
    spent = {}
    for _ in range(FREE):
        spent, why = reads_decide(spent, big, big.read_text(encoding="utf-8"), budget=0)
    bad += ["a read inside the first 40 was refused"] * (why is not None)
    spent, why = reads_decide(spent, big, big.read_text(encoding="utf-8"), budget=0)
    bad += ["a read after the budget was spent passed whole"] * (why is None)
    bad += ["the refusal did not carry the outline"] * (why is not None and "# B" not in why)
    spent, why = reads_decide({"count": 5, "bytes": 10}, small, small.read_text(encoding="utf-8"), budget=100)
    bad += ["a read under the budget was refused"] * (why is not None)
    longf, log, shortlog = top / "long.txt", top / "run.log", top / "tiny.log"
    longf.write_text("".join(f"row {n}\n" for n in range(1000)), encoding="utf-8")
    log.write_text("".join(f"entry {n}\n" for n in range(500)), encoding="utf-8")
    shortlog.write_text("a\nb\n", encoding="utf-8")
    ask = lambda path, **more: {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Read",  # noqa: E731
                                "tool_input": {"file_path": str(path), **more}}
    got = reply(ask(longf))
    new = (got or {}).get("hookSpecificOutput", {}).get("updatedInput", {})
    bad += [f"a whole long file was not capped: {new}"] * (new.get("limit") != CAP or "offset" in new)
    bad += ["the cap carried no note"] * ("lines" not in (got or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))
    new = (reply(ask(log)) or {}).get("hookSpecificOutput", {}).get("updatedInput", {})
    bad += [f"a log was not read from the tail: {new}"] * (new.get("offset") != 500 - TAIL + 1 or new.get("limit") != TAIL)
    bad += ["a short log was changed"] * (reply(ask(shortlog)) is not None)
    bad += ["a read with a limit was changed"] * (reply(ask(longf, limit=10)) is not None)
    bad += ["a short file was changed"] * (reply(ask(small)) is not None)
    for item in bad:
        print("  " + item)
    print("reads.budget FAILED" if bad else "reads.budget OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
