"""Every real compaction: when, why, how big before, how long it took, how big its summary is. Fast: only those lines are parsed."""
import json
import sys
from pathlib import Path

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
Path(sys.argv[1]).write_text(json.dumps(out), encoding="utf-8")
print(len(out), "compactions,", sum(1 for c in out if c["summary"]), "with a summary found")
