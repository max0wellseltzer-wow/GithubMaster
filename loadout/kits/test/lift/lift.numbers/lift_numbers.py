"""lift.numbers: at Stop, list the numbers in the last reply that no tool result of this session shows; send it back once.

    Stop hook:  python -S -B .claude/hooks/lift_numbers.py --hook
    python lift_numbers.py --selftest

Reads the transcript: every tool result and every user message is the source text; the last assistant reply is
judged. A number (commas and a % sign ignored) passes when it is in the source text, or on a line of the reply
that carries a citation (a URL, `[n]`, "source", "cited", "see", or path:line). Let through without a source: dates,
years 1900-2099, whole numbers under 10 (counts of listed items), list markers at a line's start. The others are
named (eight at most) and the session is sent back once; a sum or a ratio it worked out in its head is listed too,
for it must be computed by a tool or cited. Silent when nothing is untraced, inside a block, or with no transcript.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NUM = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?")
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}(?::\d{2})?\b")
CITED = re.compile(r"https?://|\[\d+\]|\b(?:source|cited|citation|see)\b|\S\.\w+:\d+", re.I)


def plain(text: str) -> str:
    return text.replace(",", "").rstrip(".")


def texts(path: str) -> tuple[str, str]:
    """(everything a tool or the user put in, the last assistant text) from a transcript."""
    seen, last = [], ""
    for raw in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            note = json.loads(raw)
        except ValueError:
            continue
        body = (note.get("message") or {}).get("content") if isinstance(note, dict) else None
        for part in [{"type": "text", "text": body}] if isinstance(body, str) else body or []:
            if not isinstance(part, dict):
                continue
            if note.get("type") == "assistant" and part.get("type") == "text":
                last = str(part.get("text", ""))
            elif part.get("type") == "tool_result":
                seen.append(json.dumps(part.get("content", "")))
            elif note.get("type") == "user" and part.get("type") == "text":
                seen.append(str(part.get("text", "")))
    return "\n".join(seen), last


def untraced(source: str, reply: str) -> list[str]:
    known = {plain(m) for m in NUM.findall(source.replace("\\n", " "))}
    out: list[str] = []
    for line in reply.splitlines():
        if CITED.search(line):
            continue
        line = re.sub(r"^\s*(?:\d+[.)]|[-*])\s+", "", DATE.sub(" ", line))
        for m in NUM.findall(line):
            n = plain(m)
            year = re.fullmatch(r"(?:19|20)\d\d", n)
            if n in known or year or (re.fullmatch(r"\d", n)) or n in out:
                continue
            out.append(n)
    return out


def reply(ev: dict) -> dict | None:
    top, path = kit.root(ev), str(ev.get("transcript_path") or "")
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active") or not Path(path).is_file():
        return None
    source, last = texts(path)
    loose = untraced(source, last)
    said = kit.load(top, "numbers-said.json")
    if not loose or said.get(str(ev.get("session_id", ""))):
        return None
    kit.save(top, "numbers-said.json", {**said, str(ev.get("session_id", "")): True})
    return kit.block("lift.numbers: no tool result of this session shows these numbers: " + ", ".join(loose[:8]) +
                     ". Compute each with a tool, cite it, or cut it, then send the report again.")


def selftest() -> int:
    top = kit.sandbox()
    note = top / "t.jsonl"

    def run(result: str, answer: str, sid: str) -> dict | None:
        rows = [{"type": "user", "message": {"content": "count the files"}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "content": result}]}},
                {"type": "assistant", "message": {"content": [{"type": "text", "text": answer}]}}]
        note.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        return reply({"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(note), "session_id": sid})

    bad = ["blocked a traced number"] * (run("found 1,234 files", "There are 1234 files.", "a") is not None)
    bad += ["blocked dates, years, small counts, a cited line"] * (run(
        "ok", "On 2026-11-30 (2026) three of 5 items: 1. one\nPer https://x.org it is 98.6%", "b") is not None)
    got = run("found 1,234 files", "There are 1234 files, 37.5% of 4096.", "c")
    bad += ["planted untraceable numbers passed"] * (not got or "37.5" not in got["reason"] or "4096" not in got["reason"])
    bad += ["named a traced number"] * bool(got and "1234" in got["reason"])
    bad += ["said it twice in a session"] * (run("x", "It is 999.", "c") is not None)
    bad += ["blocked inside a block"] * (reply({"hook_event_name": "Stop", "cwd": str(top), "stop_hook_active": True,
                                                "transcript_path": str(note)}) is not None)
    bad += ["spoke with no transcript"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("lift.numbers", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
