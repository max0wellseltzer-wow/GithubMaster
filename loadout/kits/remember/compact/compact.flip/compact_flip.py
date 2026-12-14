"""compact.flip: names a decision whose value changed between two compaction summaries, with no line saying so.

    SessionStart hook (matcher compact):  python -S -B .claude/hooks/compact_flip.py --hook
    python compact_flip.py --selftest

Card 244, bred from `summary-flip-cadence` x `compact.probe` (grafting: probe tests what a summary kept; flip cadence
finds a decision that reversed across summaries). A summary is read from the transcript (the entry marked
isCompactSummary). Each line `decision: NAME = VALUE` in it is a row; the last row per NAME is that summary's value.
The values are kept in the git folder (flip.json). After a compaction, a NAME whose value differs from the one kept
before is printed as `NAME: old -> new`, capped at 300 bytes. Silent when no value changed, and at the first summary,
which has nothing to compare with. The card's cadence file is kept in the git folder, not in scratch/, so it is never
tracked.
Floor (card): finds all 10 planted flips in 10 chains; no flag on 10 unchanged chains; not re-run here.
Cost every session: under 300 bytes, only when a flip exists; one hook run after each compaction.
Measured: not measured. Standard library only; helpers in loadout/kits/hookkit.py.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE, CAP = "flip.json", 300
ROW = re.compile(r"^\s*decision:\s*([^=\n]+?)\s*=\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def strings_of(node) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, dict):
        return [text for value in node.values() for text in strings_of(value)]
    if isinstance(node, list):
        return [text for value in node for text in strings_of(value)]
    return []


def last_summary(path: str) -> str:
    target, found = Path(path), ""
    for line in target.read_text(encoding="utf-8", errors="replace").splitlines() if target.is_file() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("isCompactSummary"):
            found = "\n".join(strings_of(row))
    return found


def summary_rows(summary: str) -> dict[str, str]:
    return {name.strip(): value for name, value in ROW.findall(summary)}


def flips_of(before: dict[str, str], now: dict[str, str]) -> list[str]:
    out, size = [], 0
    for name in sorted(now):
        if name in before and before[name] != now[name]:
            line = f"{name}: {before[name]} -> {now[name]}"
            if size + len(line) + 2 > CAP - 60:
                break
            out.append(line)
            size += len(line) + 2
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") != "compact":
        return None
    top = kit.root(ev)
    now = summary_rows(last_summary(str(ev.get("transcript_path") or "")))
    before = kit.load(top, STATE, {}).get("values") or {}
    kit.save(top, STATE, {"values": {**before, **now}})
    flips = flips_of(before, now)
    if not flips:
        return None
    return kit.context("SessionStart", "[compact.flip: a decision changed between summaries with no line saying "
                                        "so: " + "; ".join(flips) + "]")


def selftest() -> int:
    top = kit.sandbox()
    transcript = top / "t.jsonl"
    ev = lambda: {"hook_event_name": "SessionStart", "source": "compact", "cwd": str(top),  # noqa: E731
                  "transcript_path": str(transcript)}

    def summary(*lines: str) -> None:
        transcript.write_text(json.dumps({"isCompactSummary": True, "text": "\n".join(lines)}) + "\n", encoding="utf-8")

    bad = []
    summary("decision: db = sqlite")
    bad += ["the first summary spoke"] * (reply(ev()) is not None)
    summary("Decision: db = postgres")
    got = (reply(ev()) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["a planted flip was not named"] * ("db: sqlite -> postgres" not in got)
    summary("decision: db = postgres")
    bad += ["an unchanged value spoke"] * (reply(ev()) is not None)
    summary("decision: db = postgres", "decision: db = mysql")
    got = (reply(ev()) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["the last row of a summary did not win"] * ("db: postgres -> mysql" not in got)
    bad += ["a start that is not a compaction spoke"] * (
        reply({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(top)}) is not None)
    return kit.report("COMPACT FLIP", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
