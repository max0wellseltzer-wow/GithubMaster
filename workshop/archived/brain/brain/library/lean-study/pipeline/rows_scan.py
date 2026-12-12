"""Read only, one line at a time. Rows 8, 9 (version), 16 from 14 days of transcripts."""
import collections
import json
import os
import time
from pathlib import Path

ROOT = Path.home() / ".claude/projects/C--Autotrade"
CUT = time.time() - 14 * 86400
# silenced reminders went live with the second trim, 2026-11-01; compare sessions after against before
AFTER = "2026-11-01T15:00"

workers = collections.Counter()
worker_first = []
vers = collections.defaultdict(lambda: [0, 0, 0, 0])  # requests, input carried, failed calls, sessions
sess_ver = set()
long_rows = []

for path in ROOT.rglob("*.jsonl"):
    if path.stat().st_mtime < CUT:
        continue
    meta = path.with_suffix(".meta.json")
    kind = "main"
    if "subagents" in path.parts:
        kind = "helper"
        if meta.exists():
            try:
                kind = json.loads(meta.read_text(encoding="utf-8")).get("agentType", "helper")
            except ValueError:
                pass
    seen = set()
    first = None
    peak = reqs = fails = compacts = 0
    start = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"usage"' not in line and '"is_error":true' not in line and "compact_boundary" not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            start = start or r.get("timestamp")
            if r.get("subtype") == "compact_boundary":
                compacts += 1
            msg = r.get("message") or {}
            ver = r.get("version", "?")
            if isinstance(msg.get("content"), list):
                for c in msg["content"]:
                    if isinstance(c, dict) and c.get("is_error"):
                        fails += 1
                        vers[ver][2] += 1
            u = msg.get("usage")
            mid = msg.get("id")
            if not u or mid in seen:
                continue
            seen.add(mid)
            carried = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
            first = first if first is not None else carried
            peak = max(peak, carried)
            reqs += 1
            vers[ver][0] += 1
            vers[ver][1] += carried
            if (path.stem, ver) not in sess_ver:
                sess_ver.add((path.stem, ver))
                vers[ver][3] += 1
    if kind == "lean-worker":
        workers["spawns"] += 1
        workers["requests"] += reqs
        if first:
            worker_first.append(first)
    if kind == "main" and peak > 100000 and start:
        long_rows.append((start[:16], path.stem[:8], reqs, peak, fails, compacts))

print("ROW 8 lean-worker", dict(workers), "first request median",
      sorted(worker_first)[len(worker_first) // 2] if worker_first else None, "n", len(worker_first))
print("ROW 9 version: requests, mean carried, failed per 100 requests, session pieces")
for v, (n, c, f, s) in sorted(vers.items()):
    if n >= 200:
        print(f"  {v:10} {n:6} {c // max(n, 1):8} {100 * f / n:5.1f} {s:4}")
print("ROW 16 main sessions past 100k since", AFTER, ": start, id, requests, peak, failed, compactions")
new = [x for x in long_rows if x[0] >= AFTER]
old = [x for x in long_rows if x[0] < AFTER]
for x in sorted(new):
    print(" ", *x)


def rate(rows):
    req = sum(x[2] for x in rows) or 1
    return f"n={len(rows)} requests={req} failed/100={100 * sum(x[4] for x in rows) / req:.1f} compactions/1000={1000 * sum(x[5] for x in rows) / req:.2f}"


print("  before", rate(old))
print("  after ", rate(new))
print("free check, pid", os.getpid())
