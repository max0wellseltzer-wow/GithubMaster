"""ttl.py: from the transcripts, per main/subagent and per model: replies, tokens by kind, and how often a gap went cold.
Also what tonight's reader agents started with and what the whole reading job cost. Reads only.
usage: python -I ttl.py <since-date> <job-start-iso>"""
import json, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
root = Path.home() / ".claude" / "projects"
ts = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
since, job = ts(sys.argv[1] + "T00:00:00+00:00"), ts(sys.argv[2] + "+00:00")
tab = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
gaps = defaultdict(lambda: [0, 0])
readers, reader_tot = [], [0, 0, 0, 0, 0, 0]
for f in root.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    atype = None
    if sub:
        m = f.with_name(f.stem + ".meta.json")
        if m.exists():
            try:
                atype = json.loads(m.read_text(encoding="utf-8")).get("agentType")
            except ValueError:
                pass
    seen, prev, first = set(), None, None
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"usage"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") or {}
            u, mid, t = msg.get("usage"), msg.get("id"), row.get("timestamp")
            if not isinstance(u, dict) or not mid or mid in seen or not t:
                continue
            seen.add(mid)
            tt = ts(t)
            if tt < since:
                continue
            cc = u.get("cache_creation") or {}
            w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
            w = u.get("cache_creation_input_tokens", 0) or 0
            w5 = max(w - w1, 0)
            r, i, o = u.get("cache_read_input_tokens", 0) or 0, u.get("input_tokens", 0) or 0, u.get("output_tokens", 0) or 0
            ctx = i + w + r
            if first is None:
                first = ctx
            if atype == "lean-reader":
                for k, v in enumerate((1, i, w5, w1, r, o)):
                    reader_tot[k] += v
            if tt < job:
                key = ("sub" if sub else "main", msg.get("model", "?"))
                for k, v in enumerate((1, i, w5, w1, r, o)):
                    tab[key][k] += v
                if prev is not None and ctx > 15000:
                    g = tt - prev
                    b = "<=5m" if g <= 300 else "5m-1h" if g <= 3600 else ">1h"
                    g0 = gaps[("sub" if sub else "main", b)]
                    g0[0] += 1
                    if r < 0.5 * ctx:
                        g0[1] += 1
            prev = tt
    if atype == "lean-reader" and first:
        readers.append(first)
print(f"{'who':5}{'model':26}{'replies':>8}{'input':>8}{'w5m M':>8}{'w1h M':>8}{'read M':>8}{'out M':>8}")
for (who, model), v in sorted(tab.items(), key=lambda kv: -(kv[1][3] + kv[1][2])):
    if v[0] >= 20:
        print(f"{who:5}{model[:25]:26}{v[0]:8}{v[1]/1e6:8.2f}{v[2]/1e6:8.2f}{v[3]/1e6:8.2f}{v[4]/1e6:8.1f}{v[5]/1e6:8.2f}")
print("GAPS: replies after a gap, and how many of them re-wrote most of their context (ctx > 15k)")
for k, (n, cold) in sorted(gaps.items()):
    print(f"  {k[0]:5}{k[1]:7} replies {n:6}  cold {cold:5}  {100*cold/max(n,1):5.1f}%")
readers.sort()
print("READERS runs", len(readers), "first-reply context median", readers[len(readers)//2] if readers else None, "min", readers[0] if readers else None, "max", readers[-1] if readers else None)
n, i, w5, w1, r, o = reader_tot
print(f"READER JOB replies {n} input {i} w5m {w5/1e6:.2f}M w1h {w1/1e6:.2f}M read {r/1e6:.2f}M out {o/1e6:.3f}M")
