"""How much real sessions used Graphify, the fractal cards and Obsidian, against plain Read and Grep. Counts tool calls."""
import json
import re
from collections import Counter
from pathlib import Path

root = Path.home() / ".claude" / "projects"
calls, by_project, seen, sessions = Counter(), Counter(), set(), Counter()
KINDS = [("graphify MCP", lambda n, c: n.startswith("mcp__graphify")), ("graphify CLI", lambda n, c: n in ("Bash", "PowerShell") and re.search(r"\bgraphify\s+(query|explain|affected|section|path)", c)),
         ("fractal cards", lambda n, c: n in ("Bash", "PowerShell") and "fractal.py" in c), ("obsidian", lambda n, c: "obsidian" in n.lower() or (n in ("Bash", "PowerShell") and re.search(r"\bobsidian\b", c, re.I))),
         ("Read", lambda n, c: n == "Read"), ("Grep", lambda n, c: n == "Grep"), ("Glob", lambda n, c: n == "Glob"),
         ("shell grep or find", lambda n, c: n in ("Bash", "PowerShell") and re.search(r"(^|[\s|;&])(grep|rg|find|Select-String|findstr)\s", c))]
for path in root.rglob("*.jsonl"):
    project = path.relative_to(root).parts[0]
    used = set()
    for line in path.open(encoding="utf-8", errors="replace"):
        if '"tool_use"' not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        for b in (row.get("message") or {}).get("content") or [] if isinstance((row.get("message") or {}).get("content"), list) else []:
            if not isinstance(b, dict) or b.get("type") != "tool_use" or b.get("id") in seen:
                continue
            seen.add(b.get("id"))
            name, command = str(b.get("name")), str((b.get("input") or {}).get("command") or "")
            for kind, test in KINDS:
                if test(name, command):
                    calls[kind] += 1
                    used.add(kind)
                    if kind in ("graphify MCP", "graphify CLI", "fractal cards", "obsidian"):
                        by_project[(kind, project[:44])] += 1
    for kind in used:
        sessions[kind] += 1
print("tool calls:", dict(calls.most_common()))
print("transcripts that used it at least once:", dict(sessions.most_common()))
print("by project:", {f"{k} | {p}": n for (k, p), n in by_project.most_common(12)})
