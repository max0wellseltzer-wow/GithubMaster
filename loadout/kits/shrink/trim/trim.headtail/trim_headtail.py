"""trim.headtail: keeps the head, the tail and every error line of a long Bash output, so the cause of a failure survives.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/trim_headtail.py --hook
    python trim_headtail.py --selftest

Card 227, bred from trim.shell x trim.checkline (crossover). trim.shell cuts the middle blindly and trim.checkline keeps
only the pass/fail lines; this keeps the first 20 lines, the last 20 lines and every line with an error word, each with
its line number, so the failing test's name is in the text the model reads. Output of 4,000 bytes or less is left alone.
Cost every session: one hook run per Bash call, nothing read at start, nothing written.
Measured: not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

LIMIT = 4000
EDGE = 20
ERROR_WORD = re.compile(r"error|fail|traceback|warning", re.IGNORECASE)


def cut_output(text: str) -> str | None:
    """The shortened output, or None when the text is short enough to pass through."""
    if len(text.encode("utf-8")) <= LIMIT:
        return None
    lines = text.splitlines()
    last = len(lines) - 1
    keep = {n for n in range(len(lines)) if n < EDGE or n > last - EDGE or ERROR_WORD.search(lines[n])}
    out = [f"[trim.headtail] {len(lines)} lines; kept the head, the tail and the error lines:"]
    cut = 0
    for n, line in enumerate(lines):
        if n not in keep:
            cut += 1
            continue
        if cut:
            out.append(f"... {cut} lines cut ...")
            cut = 0
        out.append(f"{n + 1}: {line}")
    return "\n".join(out)


def reply(ev: dict) -> dict | None:
    response = ev.get("tool_response")
    if not isinstance(response, dict):
        return None
    text = cut_output(str(response.get("stdout") or ""))
    return None if text is None else kit.replace(response, text)


def selftest() -> int:
    lines = [f"step {n} passed with some padding text here" for n in range(300)]
    lines[150] = "test_parse_empty FAILED: expected 0 got 1"
    big = "\n".join(lines)
    kept = cut_output(big) or ""
    bad = ["the failing test name was lost"] * ("151: test_parse_empty FAILED" not in kept)
    bad += ["the head or the tail was lost"] * ("1: step 0 passed" not in kept or "300: step 299 passed" not in kept)
    bad += ["the output did not get shorter"] * (len(kept) >= len(big))
    bad += ["a short output was cut"] * (cut_output("ok\nfine") is not None)
    bad += ["a long Bash output was not replaced"] * (reply({"tool_response": {"stdout": big}}) is None)
    bad += ["a silent Bash output spoke"] * (reply({"tool_response": {"stdout": "ok"}}) is not None)
    return kit.report("TRIM HEADTAIL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
