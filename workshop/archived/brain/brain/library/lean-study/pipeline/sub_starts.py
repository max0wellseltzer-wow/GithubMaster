"""sub_starts.py: ranked tests 7: do helpers start cold, and do siblings started together each pay the write? 14 days, once per request.
usage: python -B sub_starts.py > ../evidence/sub_starts.txt"""
import glob, json, os, sys, time
from datetime import datetime

sys.path.insert(0, r"C:\Autotrade\tools")
PRICE = {"claude-opus-5-5": (4, 5, 8, .2, 20), "claude-fable-5-1": (10, 12.5, 20, .25, 50), "claude-sonnet-5-5": (2, 2.5, 4, .1, 10), "claude-haiku-5-5": (1, 1.25, 2, .1, 5)}  # same table as tools/cost_truth.py
CUT = time.time() - 14 * 86400
TS = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def requests(path):
    seen, out = set(), []
    for line in open(path, encoding="utf-8", errors="replace"):
        if '"usage"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        m = r.get("message")
        if r.get("type") != "assistant" or not isinstance(m, dict) or not m.get("usage"):
            continue
        k = r.get("requestId") or m.get("id")
        if k in seen or TS(r["timestamp"]) < CUT:
            continue
        seen.add(k)
        out.append((TS(r["timestamp"]), m.get("model"), m["usage"]))
    return out


subs = []
for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*/subagents/*.jsonl")):
    if os.path.getmtime(path) >= CUT and "Temp" not in path:
        rs = requests(path)
        if rs:
            subs.append((path.split(os.sep)[-3], rs))
wr = lambda u: u.get("cache_creation_input_tokens", 0)
rd = lambda u: u.get("cache_read_input_tokens", 0)
fw = sum(wr(s[1][0][2]) for s in subs)
fr = sum(rd(s[1][0][2]) for s in subs)
allw = sum(wr(x[2]) for s in subs for x in s[1])
allr = sum(rd(x[2]) for s in subs for x in s[1])
print(f"helpers {len(subs)}, first requests: write {fw:,} read {fr:,}, cold share {100 * fw / max(fw + fr, 1):.1f}%; all requests: write {allw:,} read {allr:,}, read share {100 * allr / max(allw + allr, 1):.1f}%")
first_usd = sum(wr(s[1][0][2]) * PRICE.get(s[1][0][1], PRICE["claude-sonnet-5-5"])[1] / 1e6 for s in subs)
print(f"first-request write bill, 5 min price: ${first_usd:.2f}")
# siblings: same parent, first requests within 10 s of the previous one; a later sibling could have read what the first wrote if staggered
by = {}
for parent, rs in subs:
    by.setdefault(parent, []).append(rs[0])
late = save = 0
for parent, firsts in by.items():
    firsts.sort(key=lambda x: x[0])
    for a, b in zip(firsts, firsts[1:]):
        if b[0] - a[0] < 10 and wr(b[2]) > 1000:
            p = PRICE.get(b[1], PRICE["claude-sonnet-5-5"])
            late += 1
            save += wr(b[2]) * (p[1] - p[3]) / 1e6
print(f"siblings starting within 10 s of another and writing over 1,000 tokens: {late}; upper bound if each read instead of writing: ${save:.2f} in 14 days (assumes the whole write is shared, which it is not: briefs differ)")
