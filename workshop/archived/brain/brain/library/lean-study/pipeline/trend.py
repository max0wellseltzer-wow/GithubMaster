"""trend.py: first-reply context by agent type per day; main-session first replies per day; how much of output is thinking;
list-price dollars per day and per model. Reads only. usage: python -I trend.py <since-date>"""
import json, sys
from collections import defaultdict
from pathlib import Path
from datetime import datetime
root = Path.home() / ".claude" / "projects"
since = datetime.fromisoformat(sys.argv[1] + "T00:00:00+00:00").timestamp()
PR = {"claude-opus-5-5": (4, 8, 5, .2, 20), "claude-fable-5-1": (10, 20, 12.5, .25, 50), "claude-sonnet-5-5": (2, 4, 2.5, .1, 10), "claude-haiku-5-5": (1, 2, 1.25, .1, 5)}
starts = defaultdict(lambda: defaultdict(list))
money = defaultdict(float)
bymodel = defaultdict(lambda: [0, 0.0])
think = [0, 0]
for f in root.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    atype = "main"
    if sub:
        atype = "?"
        m = f.with_name(f.stem + ".meta.json")
        if m.exists():
            try:
                atype = json.loads(m.read_text(encoding="utf-8")).get("agentType", "?")
            except ValueError:
                pass
    seen, first = set(), True
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"usage"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            msg = row.get("message") or {}
            u, mid, t = msg.get("usage"), msg.get("id"), row.get("timestamp", "")
            if not isinstance(u, dict) or not mid or mid in seen or t[:10] < sys.argv[1]:
                continue
            seen.add(mid)
            cc = u.get("cache_creation") or {}
            w = u.get("cache_creation_input_tokens", 0) or 0
            w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
            r, i, o = u.get("cache_read_input_tokens", 0) or 0, u.get("input_tokens", 0) or 0, u.get("output_tokens", 0) or 0
            if first:
                starts[atype][t[:10]].append(i + w + r)
                first = False
            d = (u.get("output_tokens_details") or {}).get("thinking_tokens")
            if d is not None:
                think[0] += d
                think[1] += o
            p = PR.get(msg.get("model"))
            if p:
                usd = (i * p[0] + w1 * p[1] + (w - w1) * p[2] + r * p[3] + o * p[4]) / 1e6
                money[t[:10]] += usd
                b = bymodel[msg.get("model")]
                b[0] += 1
                b[1] += usd
for a in ("main", "general-purpose", "Explore", "lean-reader", "lean-worker", "numbers-auditor", "claude-code-guide"):
    if a in starts:
        print(f"{a:18}", " ".join(f"{d[5:]}:{sorted(v)[len(v)//2]//1000}k/{len(v)}" for d, v in sorted(starts[a].items())))
print("thinking share of output where reported:", think[0], "of", think[1], f"{100*think[0]/max(think[1],1):.0f}%")
print("list dollars per day:", " ".join(f"{d[5:]}:{v:.0f}" for d, v in sorted(money.items())))
tot = sum(v[1] for v in bymodel.values())
n = sum(v[0] for v in bymodel.values())
for m, (c, v) in sorted(bymodel.items(), key=lambda kv: -kv[1][1]):
    print(f"{m:22} replies {c:6} ({100*c/n:4.1f}%)  ${v:8.1f} ({100*v/tot:4.1f}%)  ${v/c:.3f} a reply")
