"""compact.echo: after a compaction, re-injects the last user prompt word for word, capped at 600 bytes.

    SessionStart hook (compact):  python -S -B .claude/hooks/compact_echo.py --hook
    python compact_echo.py --selftest

The last prompt Max typed before the compaction summary is the last row whose content is a plain string and is not
the summary (the row that opens "This session is being continued", or that carries isCompactSummary). Tool results
are lists, so they are never taken. Silent when there is no such prompt.
Card 255. Bred from compact.young x cache.handoff (crossover): young keeps the recent turns, the cache piece keeps the
prefix; the child re-injects the last request word for word. Why: a summary rewords what the user asked. Cost every
session: up to 600 bytes after a compaction; one hook run. Floor: the bytes equal the original prompt (exact). Dies
if: the summary already quotes the last request. Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

OPENER, CAP = "This session is being continued", 600


def echo_prompt(rows: list) -> str:
    cut = next((rows[:n] for n, row in enumerate(rows) if row.get("isCompactSummary")), rows)
    for old in reversed(cut):
        msg = old.get("message") if isinstance(old.get("message"), dict) else {}
        text = msg.get("content")
        if old.get("type") == "user" and isinstance(text, str) and text and not text.startswith(OPENER):
            return text
    return ""


def reply(ev: dict) -> dict | None:
    prompt = echo_prompt(kit.transcript(ev))
    if not prompt:
        return None
    kept = prompt.encode("utf-8")[:CAP].decode("utf-8", "ignore")
    return kit.context("SessionStart", "[compact.echo] the last request, verbatim:\n" + kept)


def selftest() -> int:
    import json
    import tempfile
    log = Path(tempfile.mkdtemp()) / "t.jsonl"
    asked = "fix the parser, keep the tests green"
    rows = [{"type": "user", "message": {"role": "user", "content": "earlier question"}},
            {"type": "assistant", "message": {"role": "assistant", "content": "answer"}},
            {"type": "user", "message": {"role": "user", "content": asked}},
            {"type": "user", "isCompactSummary": True, "message": {"role": "user", "content": "summary of work"}}]
    log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    ev = {"hook_event_name": "SessionStart", "transcript_path": str(log)}
    got = reply(ev)
    bad = []
    bad += ["the prompt was not repeated word for word"] * (got is None or asked not in got["hookSpecificOutput"]
                                                            ["additionalContext"])
    bad += ["a tool result or the summary was taken as the request"] * (
        got is None or "summary of work" in got["hookSpecificOutput"]["additionalContext"])
    rows[2]["message"]["content"] = "x" * 2000
    log.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    long = reply(ev)
    bad += ["the echo ran past 600 bytes"] * (long is None or len(long["hookSpecificOutput"]
                                                                  ["additionalContext"].split("\n", 1)[1]) > CAP)
    log.write_text(json.dumps(rows[3]), encoding="utf-8")
    bad += ["the hook spoke with no request in the transcript"] * (reply(ev) is not None)
    return kit.report("compact.echo", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
