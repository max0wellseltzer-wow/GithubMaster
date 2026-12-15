"""compact.budget: a PreCompact hook that says how big the summary may be: the bytes the next task is likely to read.

Card 258, bred from compact.base x handoff-loadout-size.

    python -S -B .claude/hooks/compact_budget.py --hook     PreCompact: prints one line of instructions for the summary
    python -S -B .claude/hooks/compact_budget.py --selftest

It looks at the last 20 assistant turns of the transcript, takes the files they read or edited (Read, Edit, Write,
MultiEdit, NotebookEdit), sums their sizes on disk, and adds a 25 percent margin. Silent when the turns name no file
that exists. Why: compact.base tells the summary what to keep but not how long it may be; a fixed size does as well
on a narrow task and badly on a wide one. Grafted from compact.base (the summary) and handoff-loadout-size (the load
the next task needs): the child states the size the summary should aim for. Install: install.py <repo>.
Cost every session: about 120 bytes, once, at compaction; nothing at start; one run per compaction.
Measured: not measured. Dies if a fixed size does as well on the wide task.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

TURNS, MARGIN = 20, 1.25
READS = ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit")


def named_files(ev: dict, top: Path) -> set:
    """Existing files the last TURNS assistant turns read or edited, as absolute paths."""
    rows = kit.transcript(ev)
    turns = [n for n, row in enumerate(rows) if (row.get("message") or {}).get("role") == "assistant"]
    if not turns:
        return set()
    cut = turns[-TURNS] if len(turns) >= TURNS else turns[0]
    found = set()
    for n, name, ask in kit.tool_uses(rows):
        raw = ask.get("file_path") or ask.get("notebook_path")
        if n >= cut and name in READS and raw:
            path = Path(str(raw)) if Path(str(raw)).is_absolute() else top / str(raw)
            if path.is_file():
                found.add(path.resolve())
    return found


def budget_line(ev: dict) -> str:
    """The instruction line, or "" when the last turns name no file that exists."""
    top = kit.root(ev)
    files = named_files(ev, top)
    if not files:
        return ""
    total = sum(os.path.getsize(p) for p in files)
    target = int(total * MARGIN)
    return (f"[compact.budget] keep the summary to about {target} bytes: the next task is likely to read "
            f"{len(files)} file(s), {total} bytes, named in the last {TURNS} turns, plus a 25 percent margin.")


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    (top / "a.txt").write_text("x" * 1000, encoding="utf-8")
    (top / "b.txt").write_text("y" * 200, encoding="utf-8")
    turn = lambda *paths: {"message": {"role": "assistant", "content": [
        {"type": "tool_use", "name": "Read", "input": {"file_path": p}} for p in paths]}}
    rows = [{"message": {"role": "user", "content": "go"}}, turn("a.txt"), turn("b.txt")]
    transcript = top / "t.jsonl"
    transcript.write_text("\n".join(map(str, [json.dumps(r) for r in rows])) + "\n", encoding="utf-8")
    ev = {"hook_event_name": "PreCompact", "cwd": str(top), "transcript_path": str(transcript)}
    said = budget_line(ev)
    bad += ["no target line"] * ("about 1500 bytes" not in said)
    bad += ["file count wrong"] * ("2 file(s)" not in said)
    silent = dict(ev, transcript_path=str(top / "none.jsonl"))
    bad += ["spoke with no transcript"] * (budget_line(silent) != "")
    transcript.write_text(json.dumps(rows[:1]) + "\n", encoding="utf-8")
    bad += ["spoke with no file named"] * (budget_line(ev) != "")
    return kit.report("COMPACT BUDGET", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        line = budget_line(kit.event())
    except Exception as err:
        kit.swallowed({}, err)
        line = ""
    if line:
        print(line)
    sys.exit(0)
