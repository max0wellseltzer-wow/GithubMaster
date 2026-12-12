"""truth2.py: the open questions from cost_truth, tested. Reads only. usage: python truth2.py <scratchpad>"""
import json, re, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
sys.path.insert(0, r"C:\Autotrade\tools")
import numpy as np
from cost_truth import ROOT, TS, finish, prices, scan_file
sp = sys.argv[1]
since = TS("2026-10-24T00:00:00+00:00")
print("A. WHAT THE REAL REQUEST HOLDS (proxy, first request of a trivial session)")
d = json.load(open(sp + "/proxy/request1.json", encoding="utf-8"))
for b in (d.get("system") or []):
    print(f"  system {len(json.dumps(b)):6}  {str(b.get('text'))[:70]!r}")
for m in d["messages"]:
    for b in m["content"] if isinstance(m["content"], list) else [{"type": "text", "text": m["content"]}]:
        print(f"  {m['role']:9} {b.get('type'):12} {len(json.dumps(b)):6}  {str(b.get('text') or b.get('name') or '')[:80]!r}")
print("B. DOES THINKING GO BACK? (proxy, second request of a one-Bash session)")
d = json.load(open(sp + "/proxy/request3.json", encoding="utf-8"))
for m in d["messages"][-3:]:
    for b in m["content"] if isinstance(m["content"], list) else []:
        print(f"  {m['role']:9} {b.get('type'):12} {len(json.dumps(b)):6}")
files, errs, args, atypes = [], defaultdict(lambda: [0, 0, 0.0]), defaultdict(int), defaultdict(lambda: [0, 0, 0.0])
ERR = [("hook blocked", r"hook error|PreToolUse|blocked"), ("permission refused", r"denied|doesn't want|rejected|not allowed|Permission"), ("edit text not found", r"String to replace|old_string|not found in file"),
       ("file not read first / changed", r"has not been read|modified since|changed on disk"), ("file too big / limit", r"exceeds|too large|maximum allowed|token limit"), ("no such file", r"does not exist|No such file|not found|cannot find"),
       ("timeout", r"timed out|timeout"), ("command exit nonzero", r"Exit code|exit code"), ("input invalid", r"InputValidation|invalid|Invalid"), ("other", r".")]
for f in ROOT.rglob("*.jsonl"):
    if f.stat().st_mtime < since:
        continue
    sub = "subagents" in str(f)
    reps = scan_file(f, since, 1e12)
    if not reps:
        continue
    finish(reps, sub)
    atype = "main"
    if sub:
        m = f.with_name(f.stem + ".meta.json")
        atype = "?"
        if m.exists():
            try:
                atype = json.loads(m.read_text(encoding="utf-8")).get("agentType", "?")
            except ValueError:
                pass
    v = atypes[atype]
    v[0] += 1
    v[1] += len(reps)
    v[2] += sum(r.cost for r in reps)
    files.append({"reps": reps, "sub": sub, "atype": atype})
    costs = {r.ts: r.cost for r in reps}
    order = sorted(costs)
    names = {}
    with f.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if '"tool_use"' in line and '"assistant"' in line:
                try:
                    for b in json.loads(line)["message"]["content"]:
                        if isinstance(b, dict) and b.get("type") == "tool_use":
                            names[b["id"]] = b["name"]
                            args[b["name"]] += len(json.dumps(b.get("input") or {}))
                except (ValueError, KeyError, TypeError):
                    pass
            if '"is_error":true' in line or '"is_error": true' in line:
                try:
                    row = json.loads(line)
                    t = TS(row["timestamp"])
                except (ValueError, KeyError):
                    continue
                if t < since:
                    continue
                for b in (row.get("message") or {}).get("content") or []:
                    if isinstance(b, dict) and b.get("is_error"):
                        txt = json.dumps(b.get("content"))[:400]
                        cls = next(c for c, p in ERR if re.search(p, txt))
                        nxt = next((costs[x] for x in order if x >= t), 0.0)
                        e = errs[(cls, names.get(b.get("tool_use_id"), "?"))]
                        e[0] += 1
                        e[2] += nxt
print("C. FAILED TOOL CALLS: class, tool, count, cost of the reply right after")
tot_c = defaultdict(lambda: [0, 0.0])
for (c, t), v in errs.items():
    tot_c[c][0] += v[0]
    tot_c[c][1] += v[2]
for c, (n, u) in sorted(tot_c.items(), key=lambda x: -x[1][1]):
    tops = sorted(((v[0], t) for (cc, t), v in errs.items() if cc == c), reverse=True)[:3]
    print(f"  {c:30} {n:5}  ${u:6.1f}  {tops}")
print("D. VISIBLE OUTPUT BY TOOL ARGUMENT, characters (rough share of the output bill)")
ta = sum(args.values())
for k, v in sorted(args.items(), key=lambda x: -x[1])[:9]:
    print(f"  {k:14} {v/1e6:7.2f}M chars {100*v/ta:5.1f}%")
print("E. SPEND BY AGENT TYPE")
total = sum(v[2] for v in atypes.values())
for k, (n, rr, c) in sorted(atypes.items(), key=lambda x: -x[1][2])[:9]:
    print(f"  {k:22} runs {n:5} replies {rr:6} ${c:7.0f} {100*c/total:5.1f}%  ${c/max(n,1):6.2f} a run  {rr//max(n,1)} replies a run")
print("F. THINKING: does it stay? growth vs last visible output and last thinking, by what triggered the reply")
for trig in ("tool", "typed"):
    X, y = [], []
    for f in files:
        if f["sub"]:
            continue
        rs = f["reps"]
        for i in range(1, len(rs)):
            r, q = rs[i], rs[i - 1]
            if r.first or r.trig != trig or r.new > 40000:
                continue
            X.append([max(q.o - q.th, 0), q.th, sum(x[1] for x in r.items) / 4])
            y.append(r.new)
    co, *_ = np.linalg.lstsq(np.array(X, float), np.array(y, float), rcond=None)
    print(f"  {trig:6} n {len(y):5}  visible {co[0]:.2f}  thinking {co[1]:.2f}  items {co[2]:.2f}")
drop = sum(1 for f in files if not f["sub"] for i, r in enumerate(f["reps"]) if i and r.trig == "typed" and r.ctx < f["reps"][i-1].ctx and not r.first)
print(f"  replies after a typed message where the context shrank a little (not a compaction): {drop}")
print("G. PLAN LIMIT, marginal rate")
reset = TS("2026-10-29T13:00:00+00:00")
m = defaultdict(float)
for f in files:
    for r in f["reps"]:
        if r.ts >= reset:
            m[r.model] += r.cost
now = sum(m.values())
print(f"  since reset, list ${now:.0f}: " + " ".join(f"{k[7:]}:{v:.0f}" for k, v in sorted(m.items(), key=lambda x: -x[1])))
print(f"  10-30 20:50Z 20% at $77; now 38%: {(now-77)/18:.1f} $ per 1% over that stretch; whole week at that rate ${100*(now-77)/18:.0f}; 16% or so was on the meter with no transcript here")
print(f"  Fable weekly bucket 3%: Fable list ${m['claude-fable-5-1']:.0f} since reset")
print("H. CONTEXTS THAT GOT LONG, main sessions, tokens of history re-read")
for lim in (150e3, 200e3, 300e3):
    v = sum((r.ctx - lim) * prices(r)[3] / 1e6 for f in files if not f["sub"] for r in f["reps"] if r.ctx > lim)
    print(f"  re-read cost of everything above {int(lim/1000)}k: ${v:.0f} ({100*v/total:.1f}%)")
