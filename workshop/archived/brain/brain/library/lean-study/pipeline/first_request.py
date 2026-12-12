"""first_request.py: real size of the first request of main sessions by day, split by what opened them, and the attachments on the newest sessions' opening rows.
usage: python -B first_request.py > ../evidence/first_request.txt"""
import collections, glob, json, os, statistics, time
from datetime import datetime

CUT = time.time() - 14 * 86400
rows = []
for path in glob.glob(os.path.expanduser("~/.claude/projects/*/*.jsonl")):
    if os.path.getmtime(path) < CUT or "Temp" in path:
        continue
    first, att, first_user, n = None, collections.Counter(), "", 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            a = r.get("attachment")
            if isinstance(a, dict) and first is None:
                att[a.get("type", "?")] += len(json.dumps(a))
            m = r.get("message")
            if not isinstance(m, dict):
                continue
            if r.get("type") == "user" and not first_user and first is None:
                c = m.get("content")
                first_user = c if isinstance(c, str) else " ".join(b.get("text", "") for b in c if isinstance(b, dict)) if isinstance(c, list) else ""
            if r.get("type") == "assistant" and m.get("usage") and first is None:
                u = m["usage"]
                first = (r["timestamp"], u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0), m.get("model"))
                n = len(first_user)
    if first:
        rows.append((first[0][:10], first[1], n, first[2], att, os.path.basename(path)[:8], first[0][11:16]))
rows.sort(key=lambda x: (x[0], x[6]))
by = collections.defaultdict(list)
for r in rows:
    by[r[0]].append(r[1])
print("day, sessions, median first request, min, max")
for d, v in sorted(by.items()):
    print(d, len(v), int(statistics.median(v)), min(v), max(v))
print("\nnewest 15: day, time, session, tokens, first-user chars, model, biggest opening attachments in characters")
for r in rows[-15:]:
    print(r[0], r[6], r[5], r[1], r[2], r[3], r[4].most_common(5))
