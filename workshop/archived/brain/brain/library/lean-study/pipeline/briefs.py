"""briefs.py: how long are the briefs sessions give their subagents, against what the subagent starts with? Reads only.
usage: python -I briefs.py <date>"""
import json, sys
from collections import defaultdict
from pathlib import Path
root = Path.home() / ".claude" / "projects"
day = sys.argv[1]
rows = defaultdict(list)
for f in root.rglob("subagents/*.jsonl"):
    m = f.with_name(f.stem + ".meta.json")
    atype = "?"
    if m.exists():
        try:
            atype = json.loads(m.read_text(encoding="utf-8")).get("agentType", "?")
        except ValueError:
            pass
    brief, ctx, ts = None, None, ""
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") or {}
            if brief is None and row.get("type") == "user":
                c = msg.get("content")
                brief = len(c) if isinstance(c, str) else sum(len(b.get("text", "")) for b in c if isinstance(b, dict)) if isinstance(c, list) else 0
                ts = row.get("timestamp", "")
            u = msg.get("usage")
            if isinstance(u, dict):
                ctx = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                break
    if ctx and brief is not None and ts[:10] >= day:
        rows[atype].append((brief // 4, ctx))
print(f"{'type':20}{'n':>5}{'brief med':>11}{'brief p90':>11}{'start med':>11}{'start - brief':>15}")
for a, v in sorted(rows.items(), key=lambda kv: -len(kv[1])):
    b, c = sorted(x[0] for x in v), sorted(x[1] for x in v)
    d = sorted(x[1] - x[0] for x in v)
    print(f"{a[:19]:20}{len(v):5}{b[len(b)//2]:11}{b[int(len(b)*.9)]:11}{c[len(c)//2]:11}{d[len(d)//2]:15}")
