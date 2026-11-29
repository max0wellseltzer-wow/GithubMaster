"""diag.py: check the backtest's weak spots against raw transcripts. Reads only.
1 attachments by type, and whether estimates match the real context growth. 2 what subagents start with.
3 cache busts: a reply soon after the last one that re-writes most of its context; clusters across sessions in the
same two minutes point at something global (a settings edit, an upgrade), not at any one session.

usage: python -I diag.py <since-date> <traces.pkl>
"""
import json, pickle, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
root = Path.home() / ".claude" / "projects"
since = datetime.fromisoformat(sys.argv[1] + "T00:00:00+00:00").timestamp()
kinds = defaultdict(lambda: [0, 0])
metas = defaultdict(list)
for f in root.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    first = None
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"attachment"' in line[:400] or '"type":"attachment"' in line:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if row.get("type") == "attachment":
                    a = row.get("attachment") or {}
                    k = a.get("type", "?")
                    if k.startswith("hook"):
                        k += ":" + str(a.get("hookEvent") or a.get("hookName") or "")[:18]
                    kinds[k][0] += 1
                    kinds[k][1] += len(line) // 4
            if first is None and '"usage"' in line:
                try:
                    u = (json.loads(line).get("message") or {}).get("usage") or {}
                    first = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                except ValueError:
                    pass
    if "subagents" in str(f) and first is not None:
        m = f.with_name(f.stem + ".meta.json")
        t = "?"
        if m.exists():
            try:
                t = json.loads(m.read_text(encoding="utf-8")).get("agentType", "?")
            except ValueError:
                pass
        metas[t].append(first)
print("ATTACHMENTS by type (chars/4 of the whole JSON line, so an upper bound)")
for k, (c, t) in sorted(kinds.items(), key=lambda kv: -kv[1][1])[:14]:
    print(f"  {k[:44]:45}{c:7}{t/1e6:8.2f} M  avg {t//max(c,1)}")
print("SUBAGENT first-reply context by type")
for t, v in sorted(metas.items(), key=lambda kv: -sum(kv[1])):
    v = sorted(v)
    print(f"  {t[:26]:27} n {len(v):4}  median {v[len(v)//2]//1000:4d}k  max {v[-1]//1000:4d}k  total {sum(v)/1e6:6.2f} M")
tr = pickle.load(open(sys.argv[2], "rb"))
grow = est = 0
busts = []
for t in tr:
    reps = t["reps"]
    for i in range(1, len(reps)):
        a, b = reps[i - 1], reps[i]
        if b[1] >= a[1]:
            grow += b[1] - a[1] - a[5]
            est += sum(x[1] for x in b[6])
        gap = b[0] - a[0]
        if gap < 3300 and b[1] > 15000 and b[1] >= 0.7 * a[1] and b[3] < 0.5 * b[1]:
            busts.append((b[0], t["file"][:8], t["sub"], b[2], gap))
print(f"CALIBRATION real growth minus output {grow/1e6:.1f} M vs estimated items {est/1e6:.1f} M (ratio est/real {est/max(grow,1):.2f})")
print(f"BUSTS (no 1 h gap, most of the context re-written): {len(busts)}, written {sum(b[3] for b in busts)/1e6:.2f} M tok = {sum(b[3] for b in busts)*2/1e6:.1f} M weighted")
busts.sort()
clusters, cur = [], []
for b in busts:
    if cur and b[0] - cur[-1][0] > 120:
        clusters.append(cur); cur = []
    cur.append(b)
if cur:
    clusters.append(cur)
for c in clusters:
    ids = {b[1] for b in c}
    if len(ids) >= 2:
        when = datetime.fromtimestamp(c[0][0], tz=timezone.utc).strftime("%m-%d %H:%M")
        print(f"  cluster {when}Z sessions {len(ids)} written {sum(b[3] for b in c)/1e6:.2f} M")
for b in busts[-8:]:
    print("  last", datetime.fromtimestamp(b[0], tz=timezone.utc).strftime("%m-%d %H:%M"), b[1], "sub" if b[2] else "main", f"{b[3]//1000}k gap {int(b[4])}s")
