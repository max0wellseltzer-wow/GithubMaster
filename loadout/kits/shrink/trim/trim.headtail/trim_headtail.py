"""trim.headtail: keeps the head, the tail and every error line of a long Bash output, so the cause of a failure survives.

    PostToolUse (Bash) hook:  python -S -B .claude/hooks/trim_headtail.py --hook
    python trim_headtail.py --selftest

Card 227, bred from trim.shell x trim.checkline (crossover). trim.shell cuts the middle blindly and trim.checkline keeps
only the pass/fail lines; this keeps the first 20 lines, the last 20 lines and every line with an error word, each with
its line number, so the failing test's name is in the text the model reads. Output of 4,000 bytes or less is left alone.
Carries row folding from trim.rows (folded 2026-12-18): a run of 4 or more alike kept rows (the same directory, or the
same first 12 characters) shows as the first row and `x n`; paths are compared by directory, not by their first 12 characters.
Cost every session: one hook run per Bash call, nothing read at start, nothing written.
Measured: Replayed 2026-12-19 (trim_bench.py, 147 transcripts, workshop/research/2026-12-18_burst-control/trim-tournament.md):
saves 182,530 to 282,230 B over trim.pointer but keeps no copy of what it cuts and hid an
error line nothing later showed; not installed.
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
RUN, KEY = 4, 12
ERROR_WORD = re.compile(r"error|fail|traceback|warning", re.IGNORECASE)


def alike(a: str, b: str) -> bool:
    """Two rows of a listing: the same directory for a path, else the same first KEY characters. The shared start of
    absolute paths (/home/user/) is not enough, which is what folded a whole `find` into one row."""
    def key(row: str) -> str:
        word = row.split(None, 1)[0] if row.strip() else ""
        return word.rsplit("/", 1)[0] if "/" in word else row[:KEY]
    return bool(a.strip()) and key(a) == key(b)


def cut_output(text: str) -> str | None:
    """The shortened output, or None when the text is short enough to pass through."""
    if len(text.encode("utf-8")) <= LIMIT:
        return None
    lines = text.splitlines()
    last = len(lines) - 1
    keep = {n for n in range(len(lines)) if n < EDGE or n > last - EDGE or ERROR_WORD.search(lines[n])}
    out = [f"[trim.headtail] {len(lines)} lines; kept the head, the tail and the error lines:"]
    cut, n = 0, 0
    while n < len(lines):
        if n not in keep:
            cut += 1
            n += 1
            continue
        if cut:
            out.append(f"... {cut} lines cut ...")
            cut = 0
        m = n                                                # a run of alike kept rows folds to the first and a count
        while m + 1 in keep and not ERROR_WORD.search(lines[m + 1]) and not ERROR_WORD.search(lines[n]) and alike(lines[n], lines[m + 1]):
            m += 1
        out.append(f"{n + 1}: {lines[n]}" + (f" x {m - n + 1}" if m - n + 1 >= RUN else ""))
        n = m + 1 if m - n + 1 >= RUN else n + 1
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
    same = "\n".join(f"build/output/part-{n:04d}.log: ok" for n in range(300))
    folded = cut_output(same) or ""
    bad += ["a run of 20 alike rows in the head was not folded"] * ("1: build/output/part-0000.log: ok x 20" not in folded)
    find = "\n".join(f"/home/user/proj/pkg{n:03d}/mod.py" for n in range(300))   # shared /home/user/ prefix, a dir per row
    kept_find = cut_output(find) or ""
    bad += ["a shared path prefix folded a whole find listing"] * (" x 20" in kept_find or "/home/user/proj/pkg019/mod.py" not in kept_find)
    return kit.report("TRIM HEADTAIL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
