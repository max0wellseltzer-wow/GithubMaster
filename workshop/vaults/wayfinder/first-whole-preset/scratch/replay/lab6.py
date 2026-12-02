"""Idle returns priced four ways on the real main sessions: as they were, compacted while idle, kept warm by a small
request before each hour runs out, and ended with a handoff written while the cache was warm and resumed fresh.

    python lab6.py table.pkl compactions.json lab.json
"""
import json
import pickle
import statistics
import sys
from pathlib import Path

table = pickle.loads(Path(sys.argv[1]).read_bytes())
comps = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
fit = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))["E4 fit, all models"]["tokens per unit"]
READ = {"claude-opus-5-5": 0.05, "claude-sonnet-5-5": 0.05, "claude-fable-5-1": 0.025, "claude-fable-5-2": 0.025}
rm = lambda r: READ.get(r["model"], 0.1)  # noqa: E731
wm = lambda r: 2.0 if r["cw1h"] else 1.25  # noqa: E731
prompt = lambda r: r["inp"] + r["cr"] + r["cw"]  # noqa: E731
inside = lambda r: r["inp"] + rm(r) * r["cr"] + 1.25 * (r["cw"] - r["cw1h"]) + 2.0 * r["cw1h"]  # noqa: E731
ok = lambda r: r["fresh"] and "inp" in r  # noqa: E731


def scant(n: int, what: str) -> None:
    """A corpus too small to price: say so and stop cleanly, not with a StatisticsError."""
    print(f"not enough data: n={n} ({what})")
    sys.exit(0)


for model in sorted({r["model"] for c in table for r in c["requests"] if r["model"] not in READ and "inp" in r}):
    print(f"FAULT: model {model!r} has no price in READ; priced at the general 0.1x read", file=sys.stderr)
total = sum(inside(r) + 5.0 * r["out"] for c in table for r in c["requests"] if ok(r))
summ = [c["summary"] * fit["user text bytes"] for c in comps if c["where"] == "main" and c["summary"]]
if not total:
    scant(0, "requests with usage")
if not summ:
    scant(0, "compaction summaries in main sessions")
SUMMARY = statistics.median(summ)
mains = [c for c in table if c["where"] == "main"]
written, above = [], []
for c in mains:
    rs = c["requests"]
    for n in {n for n, _ in c["boundaries"]}:
        if 0 < n < len(rs) and "inp" in rs[n] and "inp" in rs[0] and prompt(rs[n]):
            written.append(rs[n]["cw"] / prompt(rs[n]))
            above.append(prompt(rs[n]) - prompt(rs[0]))
if not written:
    scant(0, "real compactions in main sessions with a request after them")
WRITTEN, KEPT = statistics.median(written), statistics.median(above)


def run(policy, handoff_tokens=4000, floor=100000):
    """policy: 'as it was' | 'idle compaction' | 'keep warm' | 'handoff, fresh session'. Returns units, events, extra requests."""
    sim, events, extra = 0.0, 0, 0
    for c in mains:
        rs, marks, removed = c["requests"], {n for n, _ in c["boundaries"]}, 0
        if not rs or "inp" not in rs[0]:
            continue
        first = prompt(rs[0])
        for i, r in enumerate(rs):
            if not ok(r):
                continue
            if i in marks:
                removed = 0
            size, cost = prompt(r), inside(r)
            now = size - removed
            p = rs[i - 1] if i else None
            idle = bool(p and "inp" in p and r["ts"] and p["ts"] and r["ts"] - p["ts"] > 3600 and i not in marks and r["model"] == p["model"]
                        and prompt(p) - r["cr"] > max(2000, 0.05 * prompt(p)))
            if not idle or policy == "as it was" or now < floor:
                sim += cost * now / size if size else cost
                continue
            events += 1
            hours = (r["ts"] - p["ts"]) / 3600
            if policy == "keep warm":                               # one small request every 55 minutes; the return then reads, not writes
                pings = int(hours * 60 // 55)
                extra += pings
                sim += pings * (now * rm(r) + 5.0 * 20) + now * rm(r)
            elif policy == "idle compaction":                      # summary call on the warm cache, then a smaller prompt part written again
                small = first + KEPT
                sim += now * rm(r) + SUMMARY * 5.0 + small * (WRITTEN * wm(r) + (1 - WRITTEN) * rm(r))
                removed = size - small
            else:                                                   # one request writes the handoff while warm; the return starts fresh and reads it
                extra += 1
                small = first + handoff_tokens
                sim += now * rm(r) + handoff_tokens * 5.0 + first * rm(r) + handoff_tokens * wm(r)
                removed = size - small
    return sim, events, extra


base = run("as it was")[0]
pct = lambda v: round(100 * (base - v) / total, 1)  # noqa: E731
print("measured: summary tokens", round(SUMMARY), "| kept above the first prompt after a compaction", round(KEPT), "| share written again", round(WRITTEN, 3))
for floor in (100000, 0):
    print(f"idle returns with a conversation of {floor:,} tokens or more; saving as % of all cost:")
    for policy in ("idle compaction", "keep warm", "handoff, fresh session"):
        v, events, extra = run(policy, floor=floor)
        print(f"  {policy:24} {pct(v):>5}%  | returns acted on {events} | requests added {extra}")
for tokens in (2000, 4000, 8000, 16000):
    print(f"  handoff of {tokens:,} tokens, fresh session, floor 100,000: {pct(run('handoff, fresh session', handoff_tokens=tokens)[0])}%")
gaps = sorted((r["ts"] - c["requests"][i - 1]["ts"]) / 3600 for c in mains for i, r in enumerate(c["requests"])
              if i and ok(r) and r["ts"] and c["requests"][i - 1].get("ts") and r["ts"] - c["requests"][i - 1]["ts"] > 3600)
if not gaps:
    print("gaps over an hour between requests of one main session: not enough data: n=0")
else:
    print("gaps over an hour between requests of one main session: n", len(gaps), "median hours", round(statistics.median(gaps), 1),
          "p90", round(gaps[int(len(gaps) * 0.9)], 1), "| over 24 h:", sum(g > 24 for g in gaps))
