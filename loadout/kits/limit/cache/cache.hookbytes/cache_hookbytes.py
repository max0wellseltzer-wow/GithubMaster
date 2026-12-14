"""cache.hookbytes: Adds up the bytes each hook injects into a session transcript, split into stable and changing.

    python -S -B cache_hookbytes.py <transcript.jsonl> ...     bytes per hook, and the share of them that changed
    python cache_hookbytes.py --selftest

Card 159, bred from cache.probe x budget.meter (heterosis: the probe sees the cache, the meter sees tokens; this gives
the bytes each hook adds per run). A transcript row with type "attachment" whose attachment type starts with "hook" is
one injection; its text is the attachment's content, or its stdout. Grouped by the hook's name when the row has one,
else by its attachment type. An injection whose text equals that group's previous one is stable; any other is changing.
Reads only the files named; writes nothing; prints nothing for a file that is missing or has no hook rows.
Builds the core only: the hook's name is read from a hookName field if the row has one, and the record shape is taken
from usageGHM.py (which reads the same rows); the totals are not checked against the transcript here, that check is
by hand (the card's dies-if). Cost every session: 0 at start; nothing runs unless asked. Measured: not measured.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


def injections(path: Path) -> list:
    rows = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return rows
    for line in lines:
        try:
            item = json.loads(line)
        except ValueError:
            continue
        att = item.get("attachment") if isinstance(item, dict) else None
        if not isinstance(att, dict) or not str(att.get("type", "")).startswith("hook"):
            continue
        text = str(att.get("content") or att.get("stdout") or "")
        rows.append((str(att.get("hookName") or att.get("type")), text))
    return rows


def tally(rows: list) -> dict:
    """{hook: [total bytes, changing bytes]} over the injections, in order."""
    out, last = {}, {}
    for hook, text in rows:
        size = len(text.encode("utf-8"))
        total = out.setdefault(hook, [0, 0])
        total[0] += size
        if last.get(hook) != text:
            total[1] += size
        last[hook] = text
    return out


def main(argv: list) -> int:
    rows = []
    for name in argv:
        rows += injections(Path(name))
    for hook, (total, changing) in sorted(tally(rows).items(), key=lambda kv: -kv[1][0]):
        print(f"{hook}: {total} bytes, {changing / total:.0%} changing" if total else f"{hook}: 0 bytes")
    return 0


def selftest() -> int:
    bad = []
    work = Path(tempfile.mkdtemp())
    def row(name, text):
        return json.dumps({"type": "attachment", "attachment": {"type": "hook_success", "hookName": name,
                                                              "content": text}})
    repeat, changing = "rules " * 10, "day "
    session = work / "s.jsonl"
    session.write_text("\n".join([row("brain", repeat), row("brain", repeat), row("brain", changing + "1"),
                                  row("meter", "x" * 40), json.dumps({"type": "user"})]) + "\n", encoding="utf-8")
    got = tally(injections(session))
    bad += [f"brain tallied {got.get('brain')}, not [125, 65]"] * (got.get("brain") != [125, 65])
    bad += [f"meter tallied {got.get('meter')}, not [40, 40]"] * (got.get("meter") != [40, 40])
    bad += ["a user row counted as a hook"] * ("user" in got)
    bad += ["a missing transcript was not silent"] * (main([str(work / "none.jsonl")]) != 0)
    print("cache.hookbytes " + ("FAILED" if bad else "OK"))
    for item in bad:
        print("  " + item)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
