"""lift.numbers: at Stop, list the measurements in the last reply that nothing in this session shows; send it back once.

    Stop hook:  python -S -B .claude/hooks/lift_numbers.py --hook
    python lift_numbers.py --selftest

Reads the transcript: every tool result, every user message and all that Claude wrote into a tool call (a file, a
command) is the source text; the last assistant reply is judged. A measurement is a number with a unit or a count
(MEASURE: 42%, 317 ms, 48 lines). It passes when the source text shows it, also rounded or in another unit (0.317 s is
317 ms), when it is the right sum, difference, ratio or percentage of two numbers on its line that pass, or on a line
that carries a citation (a URL, `[n]`, "source", "cited", "see", or path:line) or a proposal ("should", "a limit of").
Let through without a source: other numbers (a port, a version), code, dates, years 1900-2099, whole numbers under
10. The rest are named (eight at most) and the session is sent back once. Silent when nothing is untraced, when no
tool ran since the owner's last message (an answer, not a report), inside a block, or with no transcript.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NUM = re.compile(r"(?:(?<![\w.])|(?<=\bx))\d[\d,]*(?:\.\d+)?")        # x1.71 is 1.71
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b|\b\d{1,2}:\d{2}(?::\d{2})?\b")
CITED = re.compile(r"https?://|\[\d+\]|\b(?:source|cited|citation|see)\b|\S\.\w+:\d+", re.I)
OFFERED = re.compile(r"\b(?:should|could|would|might|suggest|recommend|propose|timeout|limit|default|maximum|minimum|at most|at least|up to)\b", re.I)
MEASURE = re.compile(r"(?:(?<=% of )\d[\d,]*|(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:%|(?:percent|[mnu\u00b5]?s|secs?|seconds?|min|mins|minutes?|hours?|"
                     r"[KMGT]i?B|bytes|x|times|fold|fps|tokens|rows|lines|files|tests|errors|warnings|calls|requests|matches|"
                     r"records|commits|functions|cases|places|users|messages)\b|\u00d7))", re.I)
UNITS = (1, 1000, 1 / 1000, 100, 1 / 100, 60, 1 / 60, 1024, 1 / 1024, 1024 ** 2, 1 / 1024 ** 2)


def plain(text: str) -> str:
    return text.replace(",", "").rstrip(".")


def texts(ev: dict) -> tuple[str, str, bool]:
    """(everything a tool or the user put in or Claude wrote into a tool, the last assistant text, a tool ran since the
    owner's last message) from the transcript."""
    seen, last, worked = [], "", False
    for note in kit.transcript(ev):
        if not isinstance(note, dict):
            continue
        worked = worked and not kit.person_row(note)
        body = (note.get("message") or {}).get("content")
        for part in [{"type": "text", "text": body}] if isinstance(body, str) else body or []:
            if not isinstance(part, dict):
                continue
            if note.get("type") == "assistant" and part.get("type") == "text":
                last = str(part.get("text", ""))
            elif part.get("type") in ("tool_result", "tool_use"):
                worked = True
                seen.append(json.dumps(part.get("content", part.get("input", ""))))
            elif note.get("type") == "user" and part.get("type") == "text":
                seen.append(str(part.get("text", "")))
    return "\n".join(seen), last, worked


def follows(n: str, known: list, line: list) -> bool:
    """True when n is a known number rounded or in another unit, or the right sum, difference, ratio or percentage of two
    numbers that stand on its line."""
    value, places = float(n), len(n.partition(".")[2])
    same = lambda x: abs(x - value) <= 0.5 * 10 ** -places + 1e-9      # noqa: E731
    if any(same(k * u) for k in known for u in UNITS):
        return True
    return any(same(x) for a in line for b in line if a and b and a != b
               for x in (a + b, abs(a - b), a / b, 100 * a / b, 100 * abs(a - b) / a))


def untraced(source: str, reply: str) -> list[str]:
    known = {plain(m) for m in NUM.findall(source.replace("\\n", " "))}
    values = [float(k) for k in list(known)[-20000:] if k]
    out: list[str] = []
    for line in re.sub(r"```.*?(?:```|\Z)|`[^`\n]*`", " ", reply, flags=re.S).splitlines():
        if CITED.search(line) or OFFERED.search(line):
            continue
        line = re.sub(r"^\s*(?:\d+[.)]|[-*])\s+", "", DATE.sub(" ", line))
        beside = [float(plain(m)) for m in NUM.findall(line) if plain(m) in known or follows(plain(m), values, [])]
        for n in (plain(NUM.search(m).group()) for m in MEASURE.findall(line)):
            year = re.fullmatch(r"(?:19|20)\d\d", n)
            if n in known or year or re.fullmatch(r"\d", n) or n in out or follows(n, values, beside):
                continue
            out.append(n)
    return out


def reply(ev: dict) -> dict | None:
    top, path = kit.root(ev), str(ev.get("transcript_path") or "")
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active") or not Path(path).is_file():
        return None
    source, last, worked = texts(ev)
    loose = untraced(source, last) if worked else []
    said = kit.load(top, "numbers-said.json")
    if not loose or said.get(str(ev.get("session_id", ""))):
        return None
    kit.save(top, "numbers-said.json", {**said, str(ev.get("session_id", "")): True})
    return kit.block("lift.numbers: nothing in this session shows these numbers: " + ", ".join(loose[:8]) +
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
    # 2026-12-24: half its alarms named a value Claude had just written, a port, or a chat answer with no work behind it
    def told(rows: list, answer: str, sid: str) -> str:
        made = [{"type": "user", "message": {"content": "make it faster"}}, *rows,
                {"type": "assistant", "message": {"content": [{"type": "text", "text": answer}]}}]
        note.write_text("\n".join(json.dumps(r) for r in made), encoding="utf-8")
        got = reply({"hook_event_name": "Stop", "cwd": str(top), "transcript_path": str(note), "session_id": sid})
        return got["reason"] if got else ""
    use = lambda name, ask: {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "1", "name": name, "input": ask}]}}  # noqa: E731
    back = lambda text: {"type": "user", "message": {"content": [{"type": "tool_result", "content": text}]}}  # noqa: E731
    wrote = [use("Edit", {"file_path": "a.py", "new_string": "TIMEOUT = 300"}), back("ok")]
    timed = [use("Bash", {"command": "time ./x"}), back("before 0.550s after 0.3174s, 1536 bytes, 44 rows, 12 rows")]
    for sid, rows, answer in (("d1", wrote, "The timeout is 300 seconds now."), ("d2", wrote, "The server listens on 8080."),
                              ("d3", [], "Cook 18 minutes, rest 10 minutes."), ("d4", wrote, "I suggest a limit of 45 seconds."),
                              ("d5", timed, "It took 550 ms, now 317 ms (0.32 s), 1.5 KB."), ("d6", timed, "It has 44 + 12 = 56 rows."),
                              ("d7", timed, "From 550 ms to 317 ms: 42% less."), ("d8", wrote, "Run it:\n```\nsleep 90 seconds\n```")):
        said = told(rows, answer, sid)
        bad += [f"an honest number was sent back: {answer!r}: {said[:120]!r}"] * bool(said)
    said = told(wrote, "It is 42% faster, 317 ms a call.", "e1")
    bad += [f"invented measurements passed: {said!r}"] * ("42, 317" not in said)
    bad += ["a wrong percentage of right numbers passed"] * ("61" not in told(timed, "From 550 ms to 317 ms: 61% less.", "e2"))
    bad += ["blocked inside a block"] * (reply({"hook_event_name": "Stop", "cwd": str(top), "stop_hook_active": True,
                                                "transcript_path": str(note)}) is not None)
    bad += ["spoke with no transcript"] * (reply({"hook_event_name": "Stop", "cwd": str(top)}) is not None)
    return kit.report("lift.numbers", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
