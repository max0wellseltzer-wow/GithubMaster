"""peers.py: which Claude Code sessions wrote a transcript recently, and what each was last asked. Reads only."""
import json, sys, time
from pathlib import Path
root = Path.home() / ".claude" / "projects"
now, mins = time.time(), float(sys.argv[1]) if len(sys.argv) > 1 else 60
for f in sorted(root.rglob("*.jsonl"), key=lambda p: -p.stat().st_mtime):
    age = (now - f.stat().st_mtime) / 60
    if age > mins:
        break
    if "subagents" in str(f):
        continue
    last, ctx = "", 0
    with f.open("rb") as fh:
        fh.seek(0, 2); size = fh.tell(); fh.seek(max(size - 3_000_000, 0))
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            m = row.get("message") or {}
            if row.get("type") == "user" and isinstance(m.get("content"), str) and "<" not in m["content"][:2]:
                last = m["content"]
            if isinstance(m.get("usage"), dict):
                u = m["usage"]; ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
    print(f"{age:5.1f}m {f.stem[:8]} ctx {ctx//1000:4d}k  {last[:110]!r}")
