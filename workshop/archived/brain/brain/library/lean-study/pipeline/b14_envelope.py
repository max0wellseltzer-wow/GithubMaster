"""b14_envelope.py: the plan meter's real climbs. Keep only readings where the week percent reaches a new high within the current week. Dollars by model between climbs, from transcripts, to see whether dollars per 1% hold steady."""
import json, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, r"C:\Autotrade\tools")
from cost_truth import ROOT, TS, finish, scan_file
rows = [json.loads(l) for l in open(Path.home() / ".claude/mods-data/limit_log.jsonl", encoding="utf-8") if l.strip()]
rows.sort(key=lambda r: r["t"])
env, hi = [], -1
for r in rows:
    v = r.get("seven_day")
    if v is not None and v > hi:
        hi = v
        env.append((r["t"], v))
ev = []
since = rows[0]["t"] - 3600
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    finish(reps, sub) if reps else None
    for r in reps:
        ev.append((r.ts, r.cost, r.model, sum(1 for t in r.tools if t == "Bash")))
ev.sort()
print("time(UTC)  week%   $ since last climb   opus sonnet fable  shell cmds")
a, tot = env[0], defaultdict(float)
for b in env[1:]:
    m = defaultdict(float)
    n = 0
    for t, c, model, sh in ev:
        if a[0] < t <= b[0]:
            m[model] += c
            n += sh
    d = sum(m.values())
    print(f"{datetime.fromtimestamp(b[0], timezone.utc).strftime('%m-%d %H:%M')}  {b[1]:3}  +{b[1]-a[1]}  ${d:6.1f}  {m['claude-opus-5-5']:6.1f} {m['claude-sonnet-5-5']:6.1f} {m['claude-fable-5-1']:6.1f}  {n:4}")
    tot["d"] += d
    tot["p"] += b[1] - a[1]
    a = b
print(f"over {tot['p']:.0f} points: ${tot['d']:.0f}, ${tot['d']/max(tot['p'],1):.1f} list per 1%")
