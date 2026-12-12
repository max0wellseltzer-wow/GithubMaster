"""Our exposure to hidden agent_summary calls, modelled the way #86879 does: replay each helper transcript with a 30 s timer that
fires only when the message count changed. 14 days. Read only. MODEL, not a measurement: these calls are not in transcripts."""
import collections
import json
import time
from datetime import datetime
from pathlib import Path

ROOT = Path.home() / ".claude/projects/C--Autotrade"
CUT = time.time() - 14 * 86400
# $ per million: input, output, cache read (the 5.5 list prices used across this study)
PRICE = {"opus": (5, 25, 0.5), "sonnet": (3, 15, 0.3), "haiku": (0.1, 0.5, 0.01), "fable": (12.5, 62.5, 1.25)}


def fam(model):
    for k in PRICE:
        if k in (model or ""):
            return k
    return "sonnet"


def stamp(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


tot = collections.Counter()
by = collections.Counter()
for path in ROOT.rglob("subagents/*.jsonl"):
    if path.stat().st_mtime < CUT:
        continue
    times = []
    carried = []
    model = None
    seen = set()
    visible = 0.0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            ts = r.get("timestamp")
            if not ts or r.get("type") not in ("user", "assistant"):
                continue
            times.append(stamp(ts))
            msg = r.get("message") or {}
            u = msg.get("usage")
            if u and msg.get("id") not in seen:
                seen.add(msg.get("id"))
                model = msg.get("model") or model
                c = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
                carried.append((times[-1], c))
                p = PRICE[fam(model)]
                visible += (u.get("input_tokens", 0) * p[0] + u.get("cache_creation_input_tokens", 0) * p[0] * 1.25
                            + u.get("cache_read_input_tokens", 0) * p[2] + u.get("output_tokens", 0) * p[1]) / 1e6
    if len(times) < 2 or not carried:
        continue
    times.sort()
    # timer: every 30 s from the first message, fires if new messages arrived since the last fire
    i = 0
    last_n = 0
    calls = 0
    cost_low = cost_mid = 0.0
    p = PRICE[fam(model)]
    t = times[0] + 30
    j = 0
    while t <= times[-1]:
        while i < len(times) and times[i] <= t:
            i += 1
        if i != last_n:
            last_n = i
            calls += 1
            while j + 1 < len(carried) and carried[j + 1][0] <= t:
                j += 1
            ctx = carried[j][1]
            cost_low += (ctx * p[2] + 65 * p[1]) / 1e6
            cost_mid += (max(ctx - 2800, 0) * p[2] + 2800 * p[0] + 200 * p[1]) / 1e6
        t += 30
    tot["agents"] += 1
    tot["calls"] += calls
    tot["low"] += cost_low
    tot["mid"] += cost_mid
    tot["visible"] += visible
    by[fam(model)] += calls
print({k: round(v, 2) for k, v in tot.items()})
print("calls by model", dict(by))
