"""compact.numbers: after a compaction, prints the numbers, paths and hashes the summary lost (at most 10).

    SessionStart hook (compact):  python -S -B .claude/hooks/compact_numbers.py --hook
    python compact_numbers.py --selftest

The session's transcript keeps the rows before the compaction summary (the row that opens "This session is being
continued", or that carries isCompactSummary). Figures are numbers of two or more digits, paths with a slash or a code
extension, and hex hashes of 7 to 40 characters. Each figure seen before the summary and absent from it is listed,
in order of first appearance, at most 10. Silent when there is no summary or none is missing.
Card 252. Bred from compact.probe x compaction-loss-diff (mediant): the probe asks whether facts survive, the diff
lists what was lost; this checks only figures. Why: a lost number or path is cheap to re-read and costly to guess.
Cost every session: under 250 bytes after a compaction; one hook run. Floor: no false miss on a number the summary
holds (0 in 100). Dies if: the numbers lost are not used again later in the session. Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

OPENER = "This session is being continued"
FIGURE = re.compile(r"\b\d{2,}(?:\.\d+)?\b|[\w.-]+(?:/[\w.-]+)+|\b[\w-]+\.(?:py|md|json|txt|sh)\b|\b[0-9a-f]{7,40}\b")
CAP, CAP_BYTES = 10, 250


def figure_text(row: dict) -> str:
    parts = (row.get("message") or {}).get("content", "")
    if not isinstance(parts, list):
        return parts if isinstance(parts, str) else ""
    return "\n".join(x["text"] for x in parts if isinstance(x, dict) and "text" in x)


def summary_index(rows: list) -> int:
    for n in range(len(rows) - 1, -1, -1):
        if rows[n].get("isCompactSummary") or figure_text(rows[n]).startswith(OPENER):
            return n
    return -1


def missing_figures(rows: list) -> list:
    at = summary_index(rows)
    if at < 0:
        return []
    kept = set(FIGURE.findall(figure_text(rows[at])))
    seen = []
    for row in rows[:at]:
        for figure in FIGURE.findall(figure_text(row)):
            if figure not in kept and figure not in seen:
                seen.append(figure)
    return seen


def reply(ev: dict) -> dict | None:
    lost = missing_figures(kit.transcript(ev))[:CAP]
    if not lost:
        return None
    text = "[compact.numbers] the summary lost these: " + ", ".join(lost)
    return kit.context("SessionStart", text.encode("utf-8")[:CAP_BYTES].decode("utf-8", "ignore"))


def selftest() -> int:
    import json
    import tempfile
    before = ["fix src/parser.py at line 42", "tests: 117 pass, commit abc1234f"]
    rows = [{"type": "user", "message": {"role": "user", "content": before[0]}},
            {"type": "assistant", "message": {"role": "assistant", "content": before[1]}}]
    summary = {"type": "user", "isCompactSummary": True,
               "message": {"role": "user", "content": "We fixed src/parser.py at 42; 117 pass."}}
    bad = []
    log = Path(tempfile.mkdtemp()) / "t.jsonl"

    def run_with(extra: list) -> dict | None:
        log.write_text("\n".join(json.dumps(r) for r in rows + extra), encoding="utf-8")
        return reply({"hook_event_name": "SessionStart", "transcript_path": str(log)})

    told = run_with([summary])
    bad += ["a hash the summary lost was not named"] * ("abc1234f" not in json.dumps(told))
    bad += ["a path the summary kept was named as lost"] * ("src/parser.py" in json.dumps(told))
    full = {"type": "user", "isCompactSummary": True, "message": {"role": "user",
            "content": "We fixed src/parser.py at 42; 117 pass; commit abc1234f."}}
    bad += ["the hook spoke when the summary held every figure"] * (run_with([full]) is not None)
    many = [{"type": "user", "message": {"role": "user", "content": " ".join(f"{n}{n}" for n in range(10, 30))}}]
    capped = run_with(many + [summary])
    bad += ["more than 10 figures were listed"] * (capped is not None and capped["hookSpecificOutput"]
                                                   ["additionalContext"].count(",") > CAP - 1)
    return kit.report("compact.numbers", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
