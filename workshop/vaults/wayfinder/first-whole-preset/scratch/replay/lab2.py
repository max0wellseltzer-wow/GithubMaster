"""Round two on table.pkl: fixes round one's double counting and answers what it raised. Units as in lab.py."""
import json
import pickle
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

table = pickle.loads(Path(sys.argv[1]).read_bytes())
fit = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["E4 fit, all models"]["tokens per unit"]
READ = {"claude-opus-5-5": 0.05, "claude-sonnet-5-5": 0.05, "claude-fable-5-1": 0.025, "claude-fable-5-2": 0.025}
rm = lambda r: READ.get(r["model"], 0.1)  # noqa: E731
wm = lambda r: 2.0 if r["cw1h"] else 1.25  # noqa: E731
prompt = lambda r: r["inp"] + r["cr"] + r["cw"]  # noqa: E731
inside = lambda r: r["inp"] + rm(r) * r["cr"] + 1.25 * (r["cw"] - r["cw1h"]) + 2.0 * r["cw1h"]  # noqa: E731
units = lambda r: inside(r) + 5.0 * r["out"]  # noqa: E731
pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731
ok = lambda r: r["fresh"] and "inp" in r  # noqa: E731
out = {}
total = sum(units(r) for c in table for r in c["requests"] if ok(r))
prompts = sum(prompt(r) for c in table for r in c["requests"] if ok(r))
last = max(r["ts"] for c in table for r in c["requests"] if r.get("ts"))
out["A total units, prompt tokens"] = [round(total), prompts]

# B cache misses, re-sent = what was written again -------------------------------------------------------------------
miss, recent, by_project, trig = defaultdict(lambda: [0, 0, 0.0]), defaultdict(float), defaultdict(float), Counter()
posts, summaries = [], []
for c in table:
    rs, marks = c["requests"], {n for n, _ in c["boundaries"]}
    for n, text in c["boundaries"]:
        found = re.search(r'"trigger": "(\w+)"', text)
        trig[found[1] if found else "?"] += 1
        if n < len(rs) and "inp" in rs[n] and rs and "inp" in rs[0]:
            posts.append(prompt(rs[n]))
            summaries.append(max(0, prompt(rs[n]) - prompt(rs[0])))
    ttl = 3600 if c["where"] == "main" else 300
    searched = {at for at, kind, label, *_ in c["items"] if kind == "tool" and label == "ToolSearch"}
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if not ok(r) or "inp" not in p:
            continue
        gone = prompt(p) - r["cr"]
        if gone <= max(2000, 0.05 * prompt(p)):
            continue
        sent = min(gone, r["cw"])
        gap = (r["ts"] - p["ts"]) if r["ts"] and p["ts"] else 0
        why = ("compaction" if i in marks else "model changed" if r["model"] != p["model"] else
               "idle past the cache lifetime" if gap > ttl else
               "effort changed" if r["effort"] != p["effort"] and r["effort"] and p["effort"] else
               "after a ToolSearch result" if i in searched else "other")
        lost = sent * (wm(r) - rm(r))
        cell = miss[(c["where"], why)]
        cell[0] += 1
        cell[1] += sent
        cell[2] += lost
        r["idle_return"] = c["where"] == "main" and why == "idle past the cache lifetime"
        if r["idle_return"]:
            by_project[c["project"]] += lost
            recent["last 14 days" if r["ts"] > last - 14 * 86400 else "before"] += lost
out["B cache misses: n, tokens written again, units lost, % of all units"] = {
    f"{w} | {why}": [v[0], v[1], round(v[2]), pct(v[2], total)] for (w, why), v in sorted(miss.items(), key=lambda kv: -kv[1][2])}
out["B compaction triggers"] = dict(trig)
out["B main idle returns, units lost by project folder"] = {k[:48]: round(v) for k, v in sorted(by_project.items(), key=lambda kv: -kv[1])[:6]}
out["B main idle returns, units lost by period"] = {k: round(v) for k, v in recent.items()}
sub_w = sum(1.25 * (r["cw"] - r["cw1h"]) for c in table if c["where"] == "subagent" for r in c["requests"] if ok(r))
sub_idle = miss[("subagent", "idle past the cache lifetime")][2]
out["B subagents on a 1-hour cache instead: extra units on every write, units of idle misses it could save, net"] = [
    round(sub_w / 1.25 * 0.75), round(sub_idle), round(sub_w / 1.25 * 0.75 - sub_idle)]

# C a context cap and an idle cut, simulated one context at a time ---------------------------------------------------
S, SUMMARY = statistics.median(posts), statistics.median(summaries)
out["C after a real compaction: median prompt, median prompt above the session's first prompt, n"] = [S, SUMMARY, len(posts)]


def simulate(cap, idle_at):
    real = sim = 0.0
    cuts = 0
    for c in table:
        if c["where"] != "main":
            continue
        marks, removed = {n for n, _ in c["boundaries"]}, 0
        for i, r in enumerate(c["requests"]):
            if not ok(r):
                continue
            if i in marks:
                removed = 0
            size, cost = prompt(r), inside(r)
            now = size - removed
            real += cost
            if now > S and ((cap and now > cap) or (idle_at and r.get("idle_return") and now > idle_at)):
                sim += now * rm(r) + SUMMARY * 5.0 + S * wm(r)        # summary call on a warm cache, its output, the new prefix
                removed, cuts = size - S, cuts + 1
            else:
                sim += cost * now / size if size else cost
    return [cuts, round(real), round(sim), pct(real - sim, total)]


out["C simulated (cuts, input-side units as they were, as simulated, saving as % of all units)"] = {
    f"cap {cap or 'none'}, idle cut at {idle or 'none'}": simulate(cap, idle)
    for cap, idle in [(None, 200000), (None, 100000), (500000, None), (300000, None), (200000, None), (150000, None),
                      (100000, None), (300000, 100000), (200000, 100000), (150000, 100000)]}

# D what a prompt grows from ---------------------------------------------------------------------------------------------
grow = Counter()
for c in table:
    rs, marks = c["requests"], {n for n, _ in c["boundaries"]}
    arrived = defaultdict(lambda: defaultdict(float))
    for at, kind, label, n, fresh, extra in c["items"]:
        key = ("tool result bytes" if kind == "tool" else "images" if label == "image" else "user text bytes" if kind == "user" else
               "hook text bytes" if label.startswith("hook:") else label if label in fit else "att other bytes")
        arrived[at][key] += n
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if not ok(r) or "inp" not in p or i in marks or r["model"] != p["model"] or prompt(r) < prompt(p):
            continue
        grow["measured growth"] += prompt(r) - prompt(p)
        grow["visible output tokens"] += fit["visible output tokens"] * (p["out"] - p["think"])
        grow["thinking tokens"] += fit["thinking tokens"] * p["think"]
        grow["per request (constant)"] += fit["per request (constant)"]
        for key, n in arrived[i].items():
            grow[key] += fit.get(key, 0) * n
out["D growth of a prompt between requests, share by source (fitted)"] = {
    k: pct(v, grow["measured growth"]) for k, v in sorted(grow.items(), key=lambda kv: -kv[1]) if k != "measured growth"}

# E riders: what the fit certified as entering context, in token-turns ----------------------------------------------------
rate = {"tool": fit["tool result bytes"], "user": fit["user text bytes"], "hook": fit["hook text bytes"]}
ride, hooks = defaultdict(lambda: [0, 0.0, 0.0]), defaultdict(lambda: [0, 0, 0])
trim_gain = defaultdict(lambda: [0, 0.0, 0.0])
back_cost = 0.0
for c in table:
    rs, marks = c["requests"], sorted({n for n, _ in c["boundaries"]})
    for at, kind, label, n, fresh, extra in c["items"]:
        end = next((m for m in marks if m > at), len(rs))
        later = [x for x in rs[at:end] if ok(x)]
        k = rate["tool"] if kind == "tool" else rate["user"] if kind == "user" and label == "text" else rate["hook"] if label.startswith("hook:") else fit.get(label)
        if not k or k <= 0.05:
            continue
        name = ("tool:" + label if kind == "tool" else "user text" if kind == "user" else
                "hook:" + label.split(":")[1] if label.startswith("hook:") else label)
        cell = ride[name]
        cell[0] += fresh
        cell[1] += k * n * fresh
        cell[2] += k * n * len(later)
        if label.startswith("hook:"):
            h = hooks[label[5:]]
            h[0] += fresh
            h[1] += n * fresh
            h[2] += n * len(later)
        if fresh and extra and "sweep" in extra and label == "Bash" and later:
            arrive = later[0]
            for cfg, gain in extra["sweep"].items():
                if gain > 0:
                    t = trim_gain[cfg]
                    t[0] += 1
                    t[1] += k * gain
                    t[2] += k * gain * ((wm(arrive) - rm(arrive)) + sum(rm(x) for x in later))
                    if cfg == (6000, 40, 40):
                        back_cost += units(arrive)                    # one more request of that size, if the cut were read back
out["E riders, certified kinds: n, tokens, token-turns, % of all prompt tokens"] = {
    k: [v[0], round(v[1]), round(v[2]), pct(v[2], prompts)] for k, v in sorted(ride.items(), key=lambda kv: -kv[1][2])[:16]}
out["E hook texts by event and opening words: n, bytes, byte-turns"] = {
    k: v for k, v in sorted(hooks.items(), key=lambda kv: -kv[1][2])[:12]}
out["F trim.pointer on Bash (limit, head, tail): cuts, tokens, units saved, % of all units"] = {
    str(cfg): [v[0], round(v[1]), round(v[2]), pct(v[2], total)] for cfg, v in sorted(trim_gain.items(), key=lambda kv: -kv[1][2])}
now = trim_gain[(6000, 40, 40)]
out["F as installed: units saved, units if every cut were read back with one more request, break-even read-back rate %"] = [
    round(now[2]), round(back_cost), pct(now[2], back_cost)]

# G subagents, last 14 days against before ---------------------------------------------------------------------------------
sub = defaultdict(lambda: [0.0, 0.0])
for c in table:
    if c["where"] == "subagent":
        for r in c["requests"]:
            if ok(r):
                sub[(c["agent"] or "?", r["model"])][0 if (r["ts"] or 0) > last - 14 * 86400 else 1] += units(r)
out["G subagents by type and model: units in the last 14 days, units before"] = {
    f"{a} | {m}": [round(v[0]), round(v[1])] for (a, m), v in sorted(sub.items(), key=lambda kv: -(kv[1][0] + kv[1][1]))[:8]}
period = [0.0, 0.0]
for c in table:
    for r in c["requests"]:
        if ok(r):
            period[0 if (r["ts"] or 0) > last - 14 * 86400 else 1] += units(r)
out["G all units: last 14 days, before"] = [round(period[0]), round(period[1])]
Path(sys.argv[3]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out))
