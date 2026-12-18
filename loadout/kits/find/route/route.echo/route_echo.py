"""route.echo: says one line when a subagent's report has more lines than its brief allowed.

    SubagentStop hook:  python -S -B .claude/hooks/route_echo.py --hook
    python route_echo.py --selftest

Card 167, bred from route.reader x subagent-preamble (crossover): the reader makes the parent read a report cheaply;
the preamble tells the worker its format; this child checks the report kept to that format. The brief's `at most N
lines` is read from the subagent's transcript (its first user row); the report is its last assistant text. One line
when the report has more non-empty lines than N. Silent when the brief names no limit, when the report is within it,
or when the transcript is missing. Standard library only; never calls a model or the network. Cost every session:
one hook run per subagent stop; 0 at start. Measured: not measured.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LIMIT = re.compile(r"at most (\d+) lines", re.IGNORECASE)


def words(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SubagentStop":
        return None
    rows = kit.transcript(ev)
    msgs = [r.get("message") for r in rows if isinstance(r.get("message"), dict)]
    asked = [words(m.get("content")) for m in msgs if m.get("role") == "user"][:1]
    said = [words(m.get("content")) for m in msgs if m.get("role") == "assistant"][-1:]
    if not asked or not said:
        return None
    found = LIMIT.search(asked[0])
    if not found:
        return None
    limit = int(found.group(1))
    lines = [x for x in said[0].splitlines() if x.strip()]
    if len(lines) <= limit:
        return None
    return kit.context("SubagentStop", f"[echo] the report has {len(lines)} lines; its brief allowed at most {limit}.")


def selftest() -> int:
    top = kit.sandbox()
    log = top / "agent.jsonl"
    bad = []

    def ended(brief: str, report: str) -> dict:
        rows = [{"message": {"role": "user", "content": brief}},
                {"message": {"role": "assistant", "content": [{"type": "text", "text": report}]}}]
        log.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        return {"hook_event_name": "SubagentStop", "cwd": str(top), "transcript_path": str(log)}

    many = "\n".join(f"line {n}" for n in range(9))
    bad += ["an over-long report was not flagged"] * (reply(ended("Answer. at most 5 lines.", many)) is None)
    bad += ["a report within its limit was flagged"] * (reply(ended("Answer. at most 5 lines.", "one\ntwo")) is not None)
    bad += ["a brief with no limit was judged"] * (reply(ended("Answer freely.", many)) is not None)
    gone = {"hook_event_name": "SubagentStop", "cwd": str(top), "transcript_path": str(top / "none.jsonl")}
    bad += ["a missing transcript spoke"] * (reply(gone) is not None)
    return kit.report("route.echo", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
