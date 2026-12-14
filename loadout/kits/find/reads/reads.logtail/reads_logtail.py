"""reads.logtail: a Read of a big log gives its last 120 lines, and the line numbers that match the last prompt's words.

    PreToolUse (Read) hook:  python -S -B .claude/hooks/reads_logtail.py --hook
    python reads_logtail.py --selftest

Card 228, bred from reads.fence x reads.search (grafting). reads.fence only stops big reads; this turns a big log
(over 200 KB, .log or .out) into a Read with offset and limit at the tail, and lists up to 30 lines before the tail
that contain a word of the last prompt (words of 4+ letters, minus a short stop list), so the model can ask for them.
A Read that already names an offset or a limit passes untouched.
Cost every session: one hook run per Read, which reads the file once; nothing read at start.
Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BIG, TAIL, HITS = 200_000, 120, 30
LOG_SUFFIXES = (".log", ".out")
STOP = {"that", "this", "with", "from", "what", "when", "where", "which", "into", "file", "line", "about", "there"}


def last_prompt(ev: dict) -> str:
    said = []
    for row in kit.transcript(ev):
        message = row.get("message")
        if row.get("type") == "user" and isinstance(message, dict) and isinstance(message.get("content"), str):
            said.append(message["content"])
    return said[-1] if said else ""


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    if not isinstance(ask, dict) or "offset" in ask or "limit" in ask:
        return None
    path = Path(str(ask.get("file_path") or ""))
    if path.suffix not in LOG_SUFFIXES or not path.is_file() or path.stat().st_size <= BIG:
        return None
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    start = max(0, len(lines) - TAIL)
    words = {w for w in re.findall(r"[a-z]{4,}", last_prompt(ev).lower()) if w not in STOP}
    hits = [n + 1 for n, line in enumerate(lines[:start]) if any(w in line.lower() for w in words)][:HITS]
    note = (f"[reads.logtail] {path.name}: {len(lines)} lines; reading lines {start + 1}-{len(lines)}. "
            f"Lines before the tail that match the task words: {', '.join(map(str, hits)) or 'none'}.")
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                                   "updatedInput": {**ask, "offset": start + 1, "limit": TAIL},
                                   "additionalContext": note}}


def selftest() -> int:
    top = kit.sandbox()
    log = top / "run.log"
    log.write_text("\n".join(("timeout in worker" if n == 4 else f"step {n} " + "x" * 990) for n in range(300)),
                   encoding="utf-8")
    small = top / "small.log"
    small.write_text("one\ntwo\n", encoding="utf-8")
    transcript = top / "session.jsonl"
    transcript.write_text('{"type": "user", "message": {"role": "user", "content": "why does the timeout happen"}}\n',
                          encoding="utf-8")
    ev = lambda path, **extra: {"cwd": str(top), "transcript_path": str(transcript), "tool_name": "Read",
                                "tool_input": {"file_path": str(path), **extra}}
    out = reply(ev(log))
    ask = out["hookSpecificOutput"]["updatedInput"] if out else {}
    bad = ["the tail was not read with offset and limit"] * (ask.get("offset") != 181 or ask.get("limit") != TAIL)
    bad += ["the task word hit was not listed"] * ("task words: 5." not in (out or {}).get("hookSpecificOutput", {}).get("additionalContext", ""))
    bad += ["a small log was rewritten"] * (reply(ev(small)) is not None)
    bad += ["a log with an offset was rewritten"] * (reply(ev(log, offset=3)) is not None)
    bad += ["a big file that is not a log was rewritten"] * (reply(ev(top / "README.md")) is not None)
    return kit.report("READS LOGTAIL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
