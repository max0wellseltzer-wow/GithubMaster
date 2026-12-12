"""long_sessions.py: how much context-carrying traffic comes after a main session passes a size. Top-level transcripts changed in the last 14 days, once per request.
usage: python -B long_sessions.py > ../evidence/long_sessions.txt"""
import glob, json, os, time
from datetime import datetime

CUT = time.time() - 14 * 86400
sessions = []
for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(path) < CUT:
        continue
    seen, sizes = set(), []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"usage"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get("message")
            if r.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage"):
                continue
            key = r.get("requestId") or m.get("id")
            if key in seen:
                continue
            seen.add(key)
            ts = r.get("timestamp", "")
            if ts and datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp() < CUT:
                continue
            u = m["usage"]
            sizes.append(u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0))
    if sizes:
        sessions.append(sizes)

total = sum(sum(s) for s in sessions)
print(f"sessions {len(sessions)}, requests {sum(map(len, sessions))}, input tokens carried {total:,}")
for limit in (100_000, 150_000, 180_000, 200_000, 300_000):
    past = [s for s in sessions if max(s) > limit]
    after = [s[next(i for i, x in enumerate(s) if x > limit) + 1:] for s in past]
    reqs, toks = sum(map(len, after)), sum(sum(a) for a in after)
    above = sum(x for a in after for x in a if x > limit)
    print(f"past {limit:>7,}: {len(past)} sessions, requests after {reqs} (mean {reqs / max(len(past), 1):.0f}), tokens carried after {toks:,} ({100 * toks / max(total, 1):.1f}% of all), of which still above the size {above:,}")
p100 = [s for s in sessions if max(s) > 100_000]
print(f"of {len(p100)} sessions past 100k, {sum(max(s) > 180_000 for s in p100)} also pass 180k")
