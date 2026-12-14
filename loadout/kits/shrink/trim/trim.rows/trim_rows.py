"""trim.rows: folds a run of alike rows in a long shell output into one row and a count.

    PostToolUse hook (Bash):  python -S -B .claude/hooks/trim_rows.py --hook
    python trim_rows.py --selftest

Card 237, bred from `trim.chunkptr` x `trim.blob` (crossover: chunkptr works on repeated blocks, blob on one big
block; the child folds consecutive rows with the same first 12 characters into one row and a count). A Bash output
over 3,000 bytes gets every run of 4 or more consecutive rows that share their first 12 characters replaced by
`<first row> x n`. The whole text is kept in the git folder (trim_rows/), named in the note under the fold, so the
original is one Read away. Floor (card): unfolding gives the original text in 100 of 100 outputs; not re-run here.
Cost every session: one hook run per Bash output over 3,000 bytes; no bytes unless a run folds. Silent otherwise.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BIG, RUN, KEY = 3000, 4, 12
DIR = "trim_rows"


def fold_rows(text: str) -> str:
    rows, out, i = text.split("\n"), [], 0
    while i < len(rows):
        j = i
        while j + 1 < len(rows) and rows[i].strip() and rows[j + 1][:KEY] == rows[i][:KEY]:
            j += 1
        if j - i + 1 >= RUN:
            out.append(f"{rows[i]} x {j - i + 1}")
            i = j + 1
        else:
            out.append(rows[i])
            i += 1
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    out = ev.get("tool_response")
    if ev.get("tool_name") != "Bash" or not isinstance(out, dict) or not isinstance(out.get("stdout"), str):
        return None
    text = out["stdout"]
    if len(text.encode("utf-8")) <= BIG:
        return None
    folded = fold_rows(text)
    if folded == text:
        return None
    top = kit.root(ev)
    where = kit.home(top) / DIR / (hashlib.sha1(text.encode("utf-8")).hexdigest()[:12] + ".txt")
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(text, encoding="utf-8")
    note = f"[trim.rows: runs folded; whole text at {where.as_posix()}]"
    return kit.replace(out, folded + "\n" + note)


def selftest() -> int:
    top = kit.sandbox()
    ask = lambda text, tool="Bash": {"hook_event_name": "PostToolUse", "cwd": str(top), "tool_name": tool,  # noqa: E731
                                     "tool_response": {"stdout": text, "stderr": ""}}
    listing = "\n".join(f"build/output/part-{n:04d}.log: ok" for n in range(300)) + "\nREADME.md"
    bad = []
    got = reply(ask(listing))
    new = got["hookSpecificOutput"]["updatedToolOutput"]["stdout"] if got else ""
    bad += ["a 300-row run was not folded"] * (" x 300" not in new)
    bad += ["the fold is not shorter"] * (len(new) >= len(listing))
    bad += ["a short output was changed"] * (reply(ask("a\na\na\na\na")) is not None)
    three = "\n".join(["same-start-line one", "same-start-line two", "same-start-line three"]
                      + [f"item {n:03d} " + "z" * 40 for n in range(120)])
    bad += ["a run of three was folded"] * (reply(ask(three)) is not None)
    bad += ["another tool's output was changed"] * (reply(ask(listing, "Read")) is not None)
    return kit.report("TRIM ROWS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
