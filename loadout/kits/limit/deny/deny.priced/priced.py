"""deny.priced: ranks the tools a repo's sessions were offered by schema bytes per call made, and lists the ones to deny.

    python -S -B .claude/hooks/priced.py <folder of transcripts>                 the table, one row a tool
    python -S -B .claude/hooks/priced.py <folder of transcripts> --write FILE    also writes the deny names, one a line
    python -S -B .claude/hooks/priced.py --selftest                              proves it on a temp folder; exit 0 means it works

The window is the newest 20 transcripts (.jsonl, found at any depth). A tool's calls are its tool_use rows in the window.
Its bytes are the size of its schema where a transcript carries one (an "input_schema" row with a "name"); where none
does, the bytes column says "name" and counts only the name, which is a floor, not the schema. The deny list is every
tool called fewer than 3 times in the window, except the core tools (Read, Edit, Write, Bash, Grep, Glob, Task, Skill,
ToolSearch), which are never denied. Read only, except the --write file. The list is for a person or deny.tools to
merge into the repo's permissions; nothing here edits settings.
Why: card 224 of breed batch 03, bred from tools.unused (counts calls only) x hook-cost-ledger (prices hooks only); the
child prices each tool by its schema bytes per call. Parents: tools.unused, hook-cost-ledger; deny.tools installs the
denies it names.
Cost every session: 0 at start; the deny list shrinks the start. Measured: not measured.
"""

from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

WINDOW, FLOOR = 20, 3
CORE = {"Read", "Edit", "Write", "Bash", "Grep", "Glob", "Task", "Skill", "ToolSearch"}


def window(folder: Path) -> list:
    return sorted(folder.rglob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-WINDOW:]


def transcript_rows(path: Path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        yield row


def tally(files: list) -> tuple:
    """(calls per tool name, schema bytes per tool name where a transcript carries the schema)."""
    calls, sizes = collections.Counter(), {}
    for file in files:
        for row in transcript_rows(file):
            message = row.get("message") if isinstance(row, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            for part in content if isinstance(content, list) else []:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    calls[str(part.get("name"))] += 1
            if isinstance(row, dict) and isinstance(row.get("input_schema"), dict) and row.get("name"):
                sizes[str(row["name"])] = len(json.dumps(row, separators=(",", ":")).encode())
    return calls, sizes


def price(folder: Path) -> list:
    """(bytes per call, name, calls, bytes, bytes known?) for every tool seen, costliest per call first."""
    calls, sizes = tally(window(folder))
    out = []
    for name in set(calls) | set(sizes):
        size = sizes.get(name, len(name))
        out.append((size / max(calls[name], 1), name, calls[name], size, name in sizes))
    return sorted(out, reverse=True)


def deny_names(rows: list) -> list:
    return [name for _, name, calls, _, _ in rows if calls < FLOOR and name not in CORE]


def main(argv: list) -> int:
    rows = price(Path(argv[1]))
    for per_call, name, calls, size, known in rows:
        mark = "DENY" if name in deny_names(rows) else ""
        shown = f"{size} bytes" if known else "name only"
        print(f"{name:32} calls {calls:4}  {shown:>12}  {per_call:10.1f} per call  {mark}")
    names = deny_names(rows)
    if "--write" in argv:
        Path(argv[argv.index("--write") + 1]).write_text("".join(f"{name}\n" for name in names), encoding="utf-8")
    print(f"deny.priced: {len(names)} tool(s) with fewer than {FLOOR} calls in the last {WINDOW} sessions")
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, top = [], Path(tempfile.mkdtemp())
    folder = top / "transcripts"
    folder.mkdir()
    schema = {"input_schema": {"type": "object", "properties": {"q": {"type": "string", "description": "x" * 300}}}}
    rows = [{"name": "CronCreate", **schema}, {"name": "WebSearch", **schema}, {"name": "WebFetch", **schema}]
    rows += [{"message": {"content": [{"type": "tool_use", "name": "Read"}]}}] * 5
    rows += [{"message": {"content": [{"type": "tool_use", "name": "Bash"}]}}]
    rows += [{"message": {"content": [{"type": "tool_use", "name": "WebSearch"}]}}]
    rows += [{"message": {"content": [{"type": "tool_use", "name": "WebFetch"}]}}] * 3
    rows += [{"message": {"content": [{"type": "tool_use", "name": "ToolSearch"}]}}]
    (folder / "s1.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n{cut short\n", encoding="utf-8")
    got = deny_names(price(folder))
    bad += [f"the deny list was {got}, want CronCreate and WebSearch"] * (sorted(got) != ["CronCreate", "WebSearch"])
    bad += ["a tool called 3 or more times was denied"] * ("WebFetch" in got)
    bad += ["a core tool was denied"] * any(name in got for name in ("Read", "Bash", "ToolSearch"))
    write = top / "deny.txt"
    shown = io.StringIO()
    with contextlib.redirect_stdout(shown):
        main(["priced.py", str(folder), "--write", str(write)])
    bad += ["the file does not hold the deny names"] * (sorted(write.read_text(encoding="utf-8").split()) != ["CronCreate", "WebSearch"])
    bad += ["the table does not mark the denies"] * (shown.getvalue().count("DENY") != 2)
    for item in bad:
        print("  " + item)
    print("deny.priced FAILED" if bad else "deny.priced OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv))
