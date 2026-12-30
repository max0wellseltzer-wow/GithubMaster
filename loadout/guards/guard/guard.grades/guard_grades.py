"""guard.grades: a session may not write a grade of its own work. Bench results.jsonl rows are written by code
(benchGHM.py and the tools it calls) or by Max, never typed in by an Edit, a Write or a shell redirect.

    PreToolUse hook:  python -S -B .claude/hooks/guard_grades.py --hook
    python guard_grades.py --selftest

Why: born in the primordial soup (2026-12-14, child 13 "dor", deck handoff/route x a child): deck's router takes
outcomes only from Max or from code, "never by a session about its own work" (autotrade's gate). GithubMaster had
nothing that stopped a session hand-writing the row that grades it.
Refuses: Edit, Write, MultiEdit or NotebookEdit of a file named results.jsonl; a Bash command that writes one with
`>`, `>>` or `tee`. Silent on everything else, reading a results.jsonl included, and on code that writes rows
(`python -B workshop/bench/benchGHM.py ...`). Not caught: a script that opens the file itself.
Cost: no output when clean, so no tokens. Measured: not measured (no bench row says a session ever forged a grade).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

LEDGER = "results.jsonl"
WRITERS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
REDIRECT = re.compile(r"(?:>>?|\btee\b(?:\s+-a)?)\s*['\"]?[^\s'\";|&]*" + re.escape(LEDGER) + r"\b")

FIXTURES = {"fixtures", "testdata", "__fixtures__"}         # a sample row for a test grades nobody
PROGRAM = re.compile(r"\s*(?:python[\d.]*|py|node|ruby)\s+(?:-[A-Za-z]\s+)*(?!-)[\w./\\-]+\.\w+")   # a program's own output is code's row


def target(ev: dict) -> str:
    """The results.jsonl this tool call would write, or ""."""
    ti = ev.get("tool_input")
    ti = ti if isinstance(ti, dict) else {}
    if ev.get("tool_name") in WRITERS:
        path = str(ti.get("file_path") or ti.get("notebook_path") or "")
        parts = Path(path.replace("\\", "/")).parts
        return path if parts[-1:] == (LEDGER,) and not FIXTURES & set(parts) else ""
    if ev.get("tool_name") == "Bash":
        return next((found.group(0) for part in re.split(r"[;\n]|&&|\|\|", str(ti.get("command") or ""))
                     if (found := REDIRECT.search(part)) and not PROGRAM.match(part)), "")
    return ""


def reply(ev: dict) -> dict | None:
    where = target(kit.as_bash(ev))
    if not where:
        return None
    return kit.deny(f"guard.grades: {where} holds graded runs. Rows are written by code (benchGHM.py) or by Max, "
                    "never by a session about its own work. Run the bench to make a row; ask Max to correct one.")


def selftest() -> int:
    ev = lambda tool, **ti: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti}  # noqa: E731
    refused = [ev("Write", file_path="workshop/research/x/results.jsonl", content="{}"),
               ev("Edit", file_path="C:\\GHM\\workshop\\research\\x\\results.jsonl", old_string="a", new_string="b"),
               ev("MultiEdit", file_path="/r/results.jsonl", edits=[]),
               ev("Bash", command="echo '{\"right\": 1}' >> workshop/research/x/results.jsonl"),
               ev("Bash", command="printf x > results.jsonl"), ev("PowerShell", command="Add-Content results.jsonl '{}'"),
               ev("Bash", command="python -c 'print(1)' >> results.jsonl"), ev("Bash", command="python x.py; echo 1 >> results.jsonl"),
               ev("Bash", command="echo x | tee -a 'workshop/research/y/results.jsonl'")]
    allowed = [ev("Read", file_path="workshop/research/x/results.jsonl"),
               ev("Write", file_path="workshop/research/x/results.md", content="notes"),
               ev("Write", file_path="workshop/research/x/my-results.jsonl.bak", content=""),
               ev("Bash", command="python -B workshop/bench/benchGHM.py --exam . --arm bare"),
               ev("Bash", command="tail -5 workshop/research/x/results.jsonl > /tmp/last.txt"),
               ev("Bash", command="grep right workshop/research/x/results.jsonl"),
               ev("Bash", command="python bench.py >> results.jsonl"), ev("Write", file_path="tests/fixtures/results.jsonl", content="{}"),
               ev("Bash", command=""), {"tool_name": "Bash", "tool_input": [1]}, {}]
    bad = [f"not refused: {e['tool_name']} {e['tool_input']}" for e in refused if reply(e) is None]
    bad += [f"refused: {e.get('tool_name')} {e.get('tool_input')}" for e in allowed if reply(e) is not None]
    said = reply(refused[0]) or {}
    bad += ["the refusal does not say who writes rows"] * ("benchGHM" not in str(said))
    return kit.report("guard.grades", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
