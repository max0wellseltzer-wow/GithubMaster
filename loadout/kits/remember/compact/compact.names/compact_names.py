"""compact.names: a PreCompact hook names the identifiers the summary must keep.

    PreCompact hook:      python -S -B .claude/hooks/compact_names.py --hook   the 30 most-used identifiers
    python compact_names.py --selftest

An identifier is a snake_case or camelCase word, or a file name with a code or note extension. It is listed when it
appears at least twice in the session's user and assistant text; the 30 most used come first, most used first.
Card 249. Bred from compact.window x compaction-loss-diff (heterosis): the window keeps the last turns, the diff checks
names, the child keeps every identifier seen, not only the recent ones. Why: a summary that drops a function or file
name sends the next session looking for it. Cost every session: about 300 bytes at compaction; one hook run. Floor:
after compaction at least 90 percent of the listed identifiers still appear. Dies if: the summary already keeps them.
Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

IDENT = re.compile(r"(?<![\w/.])(?:[A-Za-z_]\w*_\w+|[a-z]+[A-Z]\w*|[\w/.-]+\.(?:py|md|json|txt|sh|ts|js))(?!\w)")
TOP, MIN_COUNT = 30, 2


def row_text(row: dict) -> str:
    msg = row.get("message") if isinstance(row.get("message"), dict) else {}
    content = msg.get("content")
    if isinstance(content, list):
        content = " ".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    return content if isinstance(content, str) else ""


def keep_list(rows: list) -> list:
    counts = Counter(name for row in rows for name in IDENT.findall(row_text(row)) if len(name) >= 4)
    return [name for name, n in counts.most_common(TOP) if n >= MIN_COUNT]


def reply(ev: dict) -> dict | None:
    names = keep_list(kit.transcript(ev))
    if not names:
        return None
    return kit.context("PreCompact", "[compact.names] the summary must keep these identifiers: " + ", ".join(names))


def selftest() -> int:
    import json
    import tempfile
    rows = [{"type": "user", "message": {"role": "user", "content": "rename compact_window in parser.py"}}]
    rows += [{"type": "assistant", "message": {"role": "assistant",
              "content": [{"type": "text", "text": f"compact_window line {n}, parser.py ok"}]}} for n in range(2)]
    rows += [{"type": "user", "message": {"role": "user", "content": "once_only_name is unused"}}]
    log = Path(tempfile.mkdtemp()) / "t.jsonl"
    log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    listed = reply({"hook_event_name": "PreCompact", "transcript_path": str(log)})
    text = json.dumps(listed) if listed else ""
    bad = []
    bad += ["a repeated identifier was not kept"] * ("compact_window" not in text)
    bad += ["a file name used twice was not kept"] * ("parser.py" not in text)
    bad += ["an identifier used once was listed"] * ("once_only_name" in text)
    empty = Path(tempfile.mkdtemp()) / "none.jsonl"
    empty.write_text("", encoding="utf-8")
    bad += ["the hook spoke with no identifiers"] * (reply({"transcript_path": str(empty)}) is not None)
    return kit.report("compact.names", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
