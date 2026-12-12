"""b13_meter.py: what moves the plan meter? Fit the status line's logged percentages against list dollars by model and the count of shell commands (the actions auto mode reviews), from transcripts."""
import json, sys
from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
sys.path.insert(0, r"C:\Autotrade\tools")
from cost_truth import ROOT, TS, finish, scan_file
H = Path.home()
log = H / ".claude/mods-data/limit_log.jsonl"
rows = [json.loads(l) for l in open(log, encoding="utf-8") if l.strip()]
print("log fields:", list(rows[-1].keys()), "readings", len(rows))
print("first", rows[0], "\nlast", rows[-1])
def ts(r):
    v = r.get("t") or r.get("at") or r.get("ts") or r.get("time")
    return float(v) if isinstance(v, (int, float)) else TS(str(v))
keyw, key5 = "seven_day", "five_hour"
print("week key", keyw, "five-hour key", key5)
since = min(ts(r) for r in rows) - 86400
ev = []
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    if not reps:
        continue
    finish(reps, sub)
    for r in reps:
        ev.append((r.ts, r.cost, r.model, sum(1 for t in r.tools if t == "Bash"), sub))
ev.sort()
T = [e[0] for e in ev]
def cum(col):
    v = np.cumsum([col(e) for e in ev])
    return lambda t: (lambda i: float(v[i - 1]) if i else 0.0)(bisect_right(T, t))
op, so, fa, ba = cum(lambda e: e[1] if "opus" in e[2] else 0), cum(lambda e: e[1] if "sonnet" in e[2] else 0), cum(lambda e: e[1] if "fable" in e[2] else 0), cum(lambda e: e[3])
def fit(pairs, label):
    """Between successive readings inside one meter window where the percent rose: delta percent against delta dollars and delta commands."""
    X, y = [], []
    for a, b in pairs:
        d = b[1] - a[1]
        if d < 0:
            continue
        X.append([op(b[0]) - op(a[0]), so(b[0]) - so(a[0]), fa(b[0]) - fa(a[0]), ba(b[0]) - ba(a[0])])
        y.append(d)
    X, y = np.array(X), np.array(y, float)
    if len(y) < 8:
        print(label, "too few", len(y))
        return
    names = ["opus $", "sonnet $", "fable $", "shell cmds"]
    print(f"{label}: {len(y)} steps, total +{y.sum():.0f} pct, opus ${X[:,0].sum():.0f} sonnet ${X[:,1].sum():.0f} fable ${X[:,2].sum():.0f} shell cmds {X[:,3].sum():.0f}")
    for cols in ([0, 1, 2], [0, 1, 2, 3], [3]):
        c, *_ = np.linalg.lstsq(X[:, cols], y, rcond=None)
        p = X[:, cols] @ c
        r2 = 1 - ((y - p) ** 2).sum() / max(((y - y.mean()) ** 2).sum(), 1e-9)
        print("   ", {names[i]: round(float(v), 4) for i, v in zip(cols, c)}, f"R2 {r2:.3f}; unexplained pct {y.sum()-p.sum():+.1f}")
for key, label in ((keyw, "WEEK"), (key5, "FIVE HOUR")):
    if not key:
        continue
    seq = sorted((ts(r), float(r[key])) for r in rows if r.get(key) is not None)
    fit(list(zip(seq, seq[1:])), label)
