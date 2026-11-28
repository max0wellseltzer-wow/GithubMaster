"""Round three: is idle compaction ever seen; how small-window compactions behave; idle gaps; the settings in force."""
import json
import pickle
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

table = pickle.loads(Path(sys.argv[1]).read_bytes())
READ = {"claude-opus-5-5": 0.05, "claude-sonnet-5-5": 0.05, "claude-fable-5-1": 0.025, "claude-fable-5-2": 0.025}
rm = lambda r: READ.get(r["model"], 0.1)  # noqa: E731
wm = lambda r: 2.0 if r["cw1h"] else 1.25  # noqa: E731
prompt = lambda r: r["inp"] + r["cr"] + r["cw"]  # noqa: E731
units = lambda r: r["inp"] + rm(r) * r["cr"] + 1.25 * (r["cw"] - r["cw1h"]) + 2.0 * r["cw1h"] + 5.0 * r["out"]  # noqa: E731
ok = lambda r: r["fresh"] and "inp" in r  # noqa: E731
pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
total = sum(units(r) for c in table for r in c["requests"] if ok(r))
last = max(r["ts"] for c in table for r in c["requests"] if r.get("ts"))
out = {}

small, big, idle_compactions, between = [], [], Counter(), {"small": [], "big": []}
gaps = defaultdict(lambda: [0, 0.0])
window_units = defaultdict(lambda: [0.0, 0.0, 0])           # contexts that compacted under 200k: all units, rewrite units, requests
for c in table:
    if c["where"] != "main":
        continue
    rs, marks = c["requests"], sorted(c["boundaries"])
    kinds = []
    for n, text in marks:
        pre = re.search(r'"preTokens": (\d+)', text)
        pre = int(pre[1]) if pre else None
        if not (0 < n < len(rs)) or "inp" not in rs[n] or "inp" not in rs[n - 1]:
            continue
        gap = (rs[n]["ts"] - rs[n - 1]["ts"]) / 60 if rs[n]["ts"] and rs[n - 1]["ts"] else 0
        idle_compactions["compaction with 50+ min since the request before it" if gap >= 50 else "compaction with under 50 min"] += 1
        kind = "small" if pre and pre < 200000 else "big"
        kinds.append((n, kind))
        (small if kind == "small" else big).append((pre, prompt(rs[n])))
    for (a, kind), (b, _) in zip(kinds, kinds[1:]):
        between[kind].append(b - a)
    if any(k == "small" for _, k in kinds):
        cell = window_units[c["project"][:40]]
        for i, r in enumerate(rs):
            if ok(r):
                cell[0] += units(r)
                cell[2] += 1
                if any(i == n for n, _ in kinds):
                    cell[1] += r["cw"] * (wm(r) - rm(r))
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if not ok(r) or "inp" not in p or not (r["ts"] and p["ts"]):
            continue
        gone = prompt(p) - r["cr"]
        gap = (r["ts"] - p["ts"]) / 3600
        if gone > max(2000, 0.05 * prompt(p)) and gap > 1 and r["model"] == p["model"] and not any(i == n for n, _ in marks):
            bucket = "1 to 2 hours" if gap < 2 else "2 to 8 hours" if gap < 8 else "8 hours and more"
            when = "last 14 days" if r["ts"] > last - 14 * 86400 else "before"
            gaps[(when, bucket)][0] += 1
            gaps[(when, bucket)][1] += min(gone, r["cw"]) * (wm(r) - rm(r))
out["compactions in main sessions by time since the request before"] = dict(idle_compactions)
for name, rows in (("under 200k before", small), ("200k and over before", big)):
    if rows:
        out[f"compactions, {name}: n, median before, median prompt after, median requests to the next one"] = [
            len(rows), statistics.median(p for p, _ in rows if p), statistics.median(a for _, a in rows),
            statistics.median(between["small" if name.startswith("under") else "big"]) if between["small" if name.startswith("under") else "big"] else None]
out["contexts that compacted under 200k, by project: units, units rewriting after compactions, %, requests"] = {
    k: [round(v[0]), round(v[1]), pct(v[1], v[0]), v[2]] for k, v in sorted(window_units.items(), key=lambda kv: -kv[1][0])[:6]}
out["idle returns by gap: n, units lost, % of that period's units"] = {}
period = Counter()
for c in table:
    for r in c["requests"]:
        if ok(r):
            period["last 14 days" if (r["ts"] or 0) > last - 14 * 86400 else "before"] += units(r)
for (when, bucket), v in sorted(gaps.items()):
    out["idle returns by gap: n, units lost, % of that period's units"][f"{when} | {bucket}"] = [v[0], round(v[1]), pct(v[1], period[when])]
out["units by period"] = {k: round(v) for k, v in period.items()}

found = {}
places = sorted({c["cwd"] for c in table if c.get("cwd")})          # the folders the walked sessions ran in
for path in [Path.home() / ".claude" / "settings.json", Path.home() / ".claude" / "settings.local.json",
             *[Path(cwd) / ".claude" / name for cwd in places for name in ("settings.json", "settings.local.json")]]:
    try:
        s = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        continue
    keep = {k: s[k] for k in ("autoCompactEnabled", "autoCompactWindow", "idleCompaction", "promptCacheTtl", "subagentPromptCacheTtl") if k in s}
    keep.update({k: v for k, v in (s.get("env") or {}).items() if re.search(r"COMPACT|CACHE|SUBAGENT_MODEL", k)})
    found[str(path)] = keep
out["settings in force (compaction and cache keys only)"] = found
print(json.dumps(out, indent=1))
