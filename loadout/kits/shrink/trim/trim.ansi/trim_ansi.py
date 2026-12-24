"""trim.ansi: strips terminal colour and cursor escapes from Bash output and keeps the last state of each carriage-return line.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/trim_ansi.py --hook
    python trim_ansi.py --selftest

Card 231, bred from trim.quiet x trim.echo (crossover). Those two drop banners and echoed input; neither removes colour
codes or progress bars, which this does. Text outside the escapes is unchanged byte for byte, and an output with
nothing to strip passes untouched. Saved bytes are added up in the git folder (trim-ansi.json) for the 2 percent test.
Cost every session: one hook run per Bash call, nothing read at start.
Measured: Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 5,147 B net of trim.pointer and hides no error line; installed here, before trim.pointer.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "trim-ansi.json"
ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-Z\\-_]")


def plain(text: str) -> str:
    out = []
    for line in text.split("\n"):
        body = line[:-1] if line.endswith("\r") else line
        body = ESCAPE.sub("", body)
        out.append(body.rsplit("\r", 1)[-1])
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    if not isinstance(response, dict) or not isinstance(response.get("stdout"), str):
        return None
    text = response["stdout"]
    clean = plain(text)
    if clean == text:
        return None
    top = kit.root(ev)
    state = kit.load(top, STATE)
    state["saved"] = int(state.get("saved", 0)) + len(text.encode()) - len(clean.encode())
    kit.save(top, STATE, state)
    return kit.replace(response, clean)


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text: {"cwd": str(top), "tool_response": {"stdout": text, "stderr": ""}}
    bad = []
    colour = reply(ev("\x1b[31mred\x1b[0m plain"))
    bad += ["colour codes were kept"] * (colour is None or colour["hookSpecificOutput"]["updatedToolOutput"]["stdout"] != "red plain")
    progress = reply(ev("10%\r50%\r100%"))
    bad += ["carriage-return line kept an old state"] * (progress is None or progress["hookSpecificOutput"]["updatedToolOutput"]["stdout"] != "100%")
    bad += ["text outside the escapes changed"] * (plain("\x1b[1m✓ ok\x1b[0m\nline two") != "✓ ok\nline two")
    bad += ["a clean output was rewritten"] * (reply(ev("hello\nworld")) is not None)
    bad += ["the saved bytes were not counted"] * (kit.load(top, STATE).get("saved", 0) <= 0)
    return kit.report("TRIM ANSI", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
