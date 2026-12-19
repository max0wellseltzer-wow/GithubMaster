"""Every real compaction: when, why, how big before, how long it took, how big its summary is. Fast: only those lines are parsed.

    python walk5.py compactions.json            walk ~/.claude/projects and write every compaction, one a line
    python walk5.py --relay compactions.json    lay a file written before (one 58 KB line) out one a line, same data"""
import json
import sys
from pathlib import Path


def dump(rows: list) -> str:
    """One compaction a line: as one line the file was minified, and a Grep hit returned all 58 KB of it."""
    return "[\n" + ",\n".join(json.dumps(row) for row in rows) + "\n]\n"


if sys.argv[1] == "--relay":
    rows = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    assert json.loads(dump(rows)) == rows
    Path(sys.argv[2]).write_text(dump(rows), encoding="utf-8", newline="\n")
    print(len(rows), "compactions laid out one a line")
    sys.exit(0)
root, out, seen = Path.home() / ".claude" / "projects", [], set()
for path in root.rglob("*.jsonl"):
    last = None
    for line in path.open(encoding="utf-8", errors="replace"):
        if "compact_boundary" not in line and "isCompactSummary" not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") == "system" and row.get("subtype") == "compact_boundary":
            meta = row.get("compactMetadata") or {}
            if row.get("uuid") in seen:
                last = None
                continue
            seen.add(row.get("uuid"))
            last = {"where": "subagent" if "subagents" in path.parts else "main", "project": path.relative_to(root).parts[0],
                    "ts": row.get("timestamp"), "trigger": meta.get("trigger"), "pre": meta.get("preTokens"), "post": meta.get("postTokens"),
                    "ms": meta.get("durationMs"), "kept": len((meta.get("preservedMessages") or {}).get("uuids") or []), "summary": None}
            out.append(last)
        elif row.get("isCompactSummary") and last is not None and last["summary"] is None:
            content = (row.get("message") or {}).get("content")
            last["summary"] = len(content.encode("utf-8", "replace")) if isinstance(content, str) else sum(
                len((b.get("text") or "").encode("utf-8", "replace")) for b in content or [] if isinstance(b, dict))
Path(sys.argv[1]).write_text(dump(out), encoding="utf-8", newline="\n")
print(len(out), "compactions,", sum(1 for c in out if c["summary"]), "with a summary found")
