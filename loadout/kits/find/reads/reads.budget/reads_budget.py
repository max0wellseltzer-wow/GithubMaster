"""reads.budget: a session may read files whole until it has spent a byte budget, then reads come back as outlines.

    PreToolUse hook, matcher Read:  python -S -B .claude/hooks/reads_budget.py --hook
    python -S -B .claude/hooks/reads_budget.py --selftest

The first FREE (40) reads of a task always pass whole. After that a read passes while the bytes passed so far plus
this file's size stay within BUDGET; past it the read is refused and the refusal carries the file's outline
(reads.outline's outline function, copied beside this script), so the next read can ask for the lines it needs. A
read with offset or limit is never counted or refused. The running total lives in scratch/reads_spent.json in the
git folder, never tracked. Silent when a read passes.
Why: card 222 of breed batch 03, bred from reads.outline (always shortens) x reads.once (skips repeats): the child
lets early work run whole and shortens only after a byte budget is spent, so early work loses nothing. Parents:
reads.outline, reads.once.
Cost every session: one hook run per Read; a small state read and write. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KITS = next((p for p in HERE.parents if p.name == "kits"), HERE)
sys.path[:0] = [str(HERE.parent / "reads.outline"), str(HERE), str(KITS)]   # beside it, or in the source tree
import hookkit as kit  # noqa: E402
from read_outline import outline  # noqa: E402

FREE, BUDGET, STATE = 40, 300_000, "scratch/reads_spent.json"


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
    return kit.deny(why) if why else None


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
    for item in bad:
        print("  " + item)
    print("reads.budget FAILED" if bad else "reads.budget OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
