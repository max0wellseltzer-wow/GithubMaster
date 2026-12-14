"""index.lookup: Trims a Grep result longer than 40 lines to path:line for every match, the first 20 lines in full.

    PostToolUse (Grep) hook:  python -S -B .claude/hooks/index_lookup.py --hook
    python index_lookup.py --selftest

A Grep result of 40 lines or fewer, and every other tool, passes silently. A longer one is answered as its first 20
lines unchanged, then "index.lookup: N more matches as path:line:" and one path:line for each remaining match, so
where every match is still stated, one line each. The text of matches past the 20th is dropped; a session asks for
it by name if it wants it.
Why: card 196 (trim.search x index.finder, mediant): a path-and-line answer first, context only on request. Parents:
trim.search (the cut at a fixed size) and index.finder (the path:line form of a match).
Cost every session: one hook process after each Grep, under 15 ms (not measured); no tokens added.
Quality floor (card 196): the wanted line is still in the output on 30 greps (not measured). The cut drops the text
of matches past the 20th, so a wanted match past line 20 shows as path:line only.
Kill test: output bytes not under 30% of trim.search alone.
Measured: not measured.
Builds the core only: the Grep tool_response is read as a string, or a dict's stdout/content/text/output; its shape
is not checked against a live Grep call in this build.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LIMIT, FULL = 40, 20
WHERE = re.compile(r"^([^:\s]+):(\d+)[:-]")


def lookup_text(resp) -> str:
    if isinstance(resp, str):
        return resp
    if not isinstance(resp, dict):
        return ""
    for key in ("stdout", "content", "text", "output"):
        value = resp.get(key)
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            return "\n".join(str(item.get("text", "")) if isinstance(item, dict) else str(item) for item in value)
    return ""


def lookup_where(line: str) -> str:
    found = WHERE.match(line)
    return f"{found.group(1)}:{found.group(2)}" if found else line


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Grep":
        return None
    resp = ev.get("tool_response")
    lines = lookup_text(resp).splitlines()
    if len(lines) <= LIMIT:
        return None
    rest = [lookup_where(line) for line in lines[FULL:]]
    body = "\n".join(lines[:FULL] + [f"index.lookup: {len(rest)} more matches as path:line:"] + rest)
    return kit.replace(resp if isinstance(resp, dict) else {}, body)


def lookup_event(name: str, lines: list) -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": name, "tool_response": {"stdout": "\n".join(lines)}}


def selftest() -> int:
    bad = []
    if reply(lookup_event("Grep", [f"a.py:{n}:row {n}" for n in range(1, 11)])) is not None:
        bad.append("a short result was trimmed")
    many = [f"a.py:{n}:row {n}" for n in range(1, 101)]
    got = reply(lookup_event("Grep", many)) or {}
    body = got.get("hookSpecificOutput", {}).get("updatedToolOutput", {}).get("stdout", "")
    if "a.py:100" not in body or "row 5" not in body:
        bad.append("the first 20 lines or the last path:line is missing")
    if "row 50" in body or "a.py:21:" in body:
        bad.append("matches past the 20th kept their text")
    if reply(lookup_event("Bash", many)) is not None:
        bad.append("a Bash result was trimmed")
    if len(body) >= sum(len(line) for line in many):
        bad.append("the trimmed result is not shorter than the original")
    return kit.report("index.lookup", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
