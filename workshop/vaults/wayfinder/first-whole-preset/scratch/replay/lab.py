"""Experiments on table.pkl. Every number printed is computed here. Units: 1 unit = the price of one uncached input
token of the request's own model (cache read 0.05x on opus-5-5 and sonnet-5-5, 0.025x on fable-5-1/5-2;
5-minute write 1.25x; 1-hour write 2x; output 5x: platform.claude.com pricing and prompt-caching pages, read 2026-11-23).
A model not in READ is priced at the general 0.1x and printed as a FAULT (and listed under "faults"): its units are a guess."""
import json
import pickle
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

table = pickle.loads(Path(sys.argv[1]).read_bytes())
out = {}
READ = {"claude-opus-5-5": 0.05, "claude-sonnet-5-5": 0.05, "claude-fable-5-1": 0.025, "claude-fable-5-2": 0.025}
USD = {"claude-opus-5-5": 4.0, "claude-sonnet-5-5": 2.0}                       # $ per million input tokens, list
unpriced = Counter()


def rm(r) -> float:
    if r["model"] not in READ:
        unpriced[r["model"]] += 1
    return READ.get(r["model"], 0.1)


prompt = lambda r: r["inp"] + r["cr"] + r["cw"]  # noqa: E731
wm = lambda r: 2.0 if r["cw1h"] else 1.25  # noqa: E731


def parts(r) -> dict:
    return {"input": r["inp"], "cache read": rm(r) * r["cr"], "cache write 5m": 1.25 * (r["cw"] - r["cw1h"]),
            "cache write 1h": 2.0 * r["cw1h"], "output": 5.0 * r["out"]}


units = lambda r: sum(parts(r).values())  # noqa: E731
pct = lambda a, b: round(100 * a / b, 1) if b else None  # noqa: E731

# E1 cost ledger ------------------------------------------------------------------------------------------------
kinds, by_group, usd, total = Counter(), defaultdict(float), defaultdict(float), 0.0
for c in table:
    for r in c["requests"]:
        if not r["fresh"] or "inp" not in r:
            continue
        for k, v in parts(r).items():
            kinds[(c["where"], k)] += v
        by_group[(c["where"], r["model"])] += units(r)
        total += units(r)
        if r["model"] in USD:
            usd[(c["where"], r["model"])] += units(r) * USD[r["model"]] / 1e6
out["E1 units total"] = round(total)
out["E1 share by kind"] = {f"{w} | {k}": pct(v, total) for (w, k), v in sorted(kinds.items(), key=lambda kv: -kv[1])}
out["E1 share by model"] = {f"{w} | {m}": pct(v, total) for (w, m), v in sorted(by_group.items(), key=lambda kv: -kv[1])[:10]}
out["E1 list price usd (models with a listed price)"] = {f"{w} | {m}": round(v) for (w, m), v in sorted(usd.items(), key=lambda kv: -kv[1])}

# E2 cache misses, E3 idle returns ------------------------------------------------------------------------------
miss, after_compact, ret = defaultdict(lambda: [0, 0, 0.0]), [], defaultdict(lambda: [0, 0, 0.0, 0.0])
triggers, versions = Counter(), Counter()
for c in table:
    marks = {n for n, _ in c["boundaries"]}
    for _, text in c["boundaries"]:
        triggers[text[:60]] += 1
    rs = c["requests"]
    for n in marks:
        if n < len(rs) and "inp" in rs[n]:
            after_compact.append(prompt(rs[n]))
for c in table:
    rs, marks = c["requests"], sorted({n for n, _ in c["boundaries"]})
    searched = {at for at, kind, label, *_ in c["items"] if kind == "tool" and label == "ToolSearch"}
    ttl = 3600 if c["where"] == "main" else 300
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if not r["fresh"] or "inp" not in r or "inp" not in p:
            continue
        gone = prompt(p) - r["cr"]
        if gone <= max(2000, 0.05 * prompt(p)):
            continue
        gap = (r["ts"] - p["ts"]) if r["ts"] and p["ts"] else 0
        why = ("compaction" if i in marks else "model changed" if r["model"] != p["model"] else
               "idle past the cache lifetime" if gap > ttl else
               "effort changed" if r["effort"] != p["effort"] and r["effort"] and p["effort"] else
               "after a ToolSearch result" if i in searched else "idle 5 to 60 min (main)" if c["where"] == "main" and gap > 300 else "other")
        lost = gone * (wm(r) - rm(r))
        cell = miss[(c["where"], why)]
        cell[0] += 1
        cell[1] += gone
        cell[2] += lost
        if c["where"] == "main" and why == "idle past the cache lifetime":
            size = prompt(r)
            bucket = "under 100k" if size < 100000 else "100k to 200k" if size < 200000 else "200k and over"
            end = next((m for m in marks if m > i), len(rs))
            later = [x for x in rs[i + 1:end] if x["fresh"] and "inp" in x]
            versions[(bucket, (r.get("version") or "?")[:7])] += 1
            ret[bucket][0] += 1
            ret[bucket][1] += size
            ret[bucket][2] += lost
            ret[bucket][3] += sum(rm(x) for x in later)             # read-units one token costs over the rest of the context
            ret[bucket].append((size, wm(r) - rm(r), sum(rm(x) for x in later)))
small = statistics.median(after_compact) if after_compact else 0
out["E2 cache misses (n, tokens re-sent, units lost, % of all units)"] = {
    f"{w} | {why}": [v[0], v[1], round(v[2]), pct(v[2], total)] for (w, why), v in sorted(miss.items(), key=lambda kv: -kv[1][2])}
out["E3 prompt after a real compaction: median, n"] = [small, len(after_compact)]
out["E3 compaction triggers"] = dict(triggers.most_common(6))
e3 = {}
for bucket, v in ret.items():
    events = v[4:]
    gain = sum(max(0, size - small) * (w + later) for size, w, later in events)
    e3[bucket] = {"returns": v[0], "mean prompt": round(v[1] / v[0]), "units lost to the rewrite": round(v[2]),
                  "units a cut to the post-compaction size would have saved, summary call not charged": round(gain),
                  "% of all units": pct(gain, total)}
out["E3 idle returns, main sessions, by prompt size"] = e3
out["E3 idle returns by size and Claude Code version"] = {f"{b} | {ver}": n for (b, ver), n in sorted(versions.items())}

# E4 tokens per byte, by least squares ----------------------------------------------------------------------------
rows, shrank = [], [0, 0]
ATT = ["att:deferred_tools_delta", "att:nested_memory", "att:output_style", "att:file", "att:queued_command", "att:skill_listing"]
for c in table:
    rs, marks = c["requests"], {n for n, _ in c["boundaries"]}
    arrived = defaultdict(lambda: defaultdict(float))
    for at, kind, label, n, fresh, extra in c["items"]:
        key = ("tool" if kind == "tool" else "image" if label == "image" else "user" if kind == "user" else
               "hook" if label.startswith("hook:") else label if label in ATT else "att other")
        arrived[at][key] += n
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if not r["fresh"] or "inp" not in r or "inp" not in p or i in marks or r["model"] != p["model"]:
            continue
        delta = prompt(r) - prompt(p)
        if delta < 0:
            shrank[0] += 1
            shrank[1] -= delta
            continue
        a = arrived[i]
        rows.append((r["model"], delta, [p["out"] - p["think"], p["think"], a["tool"], a["user"], a["hook"], a["image"],
                                         *[a[k] for k in ATT], a["att other"], 1.0]))
names = ["visible output tokens", "thinking tokens", "tool result bytes", "user text bytes", "hook text bytes", "images",
         *ATT, "att other bytes", "per request (constant)"]


def fit(sample):
    if len(sample) <= len(names):                   # fewer requests than unknowns: no fit
        return {"n": len(sample), "not enough data": f"n={len(sample)}", "r2": None, "tokens per unit": {n: None for n in names},
                "bytes per token, tool results": None}
    y, x = np.array([d for _, d, _ in sample], float), np.array([v for *_, v in sample], float)
    keep = np.ones(len(y), bool)
    for _ in range(3):
        beta, *_ = np.linalg.lstsq(x[keep], y[keep], rcond=None)
        resid = y - x @ beta
        keep = np.abs(resid) <= 3 * resid[keep].std()
    r2 = 1 - (resid[keep] ** 2).sum() / ((y[keep] - y[keep].mean()) ** 2).sum()
    return {"n": int(keep.sum()), "dropped": int((~keep).sum()), "r2": round(float(r2), 4),
            "tokens per unit": {n: round(float(b), 4) for n, b in zip(names, beta)},
            "bytes per token, tool results": round(1 / beta[2], 2) if beta[2] > 0 else None}


out["E4 fit, all models"] = fit(rows)
for model, n in Counter(m for m, *_ in rows).most_common(4):
    got = fit([row for row in rows if row[0] == model])
    out[f"E4 fit, {model}"] = {k: got[k] for k in ("n", "r2", "bytes per token, tool results")} | {
        "visible output": got["tokens per unit"]["visible output tokens"], "thinking": got["tokens per unit"]["thinking tokens"],
        "constant": got["tokens per unit"]["per request (constant)"], "hook text": got["tokens per unit"]["hook text bytes"]}
out["E4 prompts that shrank with no compaction: n, tokens"] = shrank

# E5 what rides in context: byte-turns by label; E6 trim sweep; E7 reads -------------------------------------------
rent, sweep, real, reads = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0]), [0, 0, 0], Counter()
cut_persisted = [0, 0]
read_sizes, all_turns = [], 0
for c in table:
    rs, marks = c["requests"], sorted({n for n, _ in c["boundaries"]})
    fresh_before = [0]
    for r in rs:
        fresh_before.append(fresh_before[-1] + (1 if r["fresh"] else 0))
    for at, kind, label, n, fresh, extra in c["items"]:
        end = next((m for m in marks if m > at), len(rs))
        later = fresh_before[end] - fresh_before[min(at, end)]
        key = label if kind != "tool" else "tool:" + label
        if kind == "user":
            key = "user:" + label
        cell = rent[key]
        if fresh:
            cell[0] += 1
            cell[1] += n
        cell[2] += n * later
        all_turns += n * later
        if not extra or not fresh:
            continue
        if "sweep" in extra and label == "Bash":
            for cfg, gain in extra["sweep"].items():
                if gain > 0:
                    sweep[cfg][0] += 1
                    sweep[cfg][1] += gain
                    sweep[cfg][2] += gain * later
        if "real" in extra:
            real[0] += 1
            real[1] += extra["real"]
            real[2] += 1 if extra.get("readback") else 0
        if extra.get("persisted") and "cuts" in extra:   # cut, then persisted by the CLI anyway: saved nothing in context
            cut_persisted[0] += 1
            cut_persisted[1] += sum(extra["cuts"].values())
        if "read" in extra:
            _, offset, limit, size, lines, total_lines = extra["read"]
            read_sizes.append((size, later))
            reads["reads"] += 1
            reads["whole file (no offset, no limit)"] += offset is None and limit is None
            reads["bytes"] += size
            for cap in (10000, 20000, 40000):
                reads[f"bytes above {cap} per read"] += max(0, size - cap)
                reads[f"reads above {cap}"] += size > cap
out["E5 byte-turns in all"] = all_turns
out["E5 what rides in context, top by byte-turns (n, bytes, byte-turns, %)"] = {
    k: [v[0], v[1], v[2], pct(v[2], all_turns)] for k, v in sorted(rent.items(), key=lambda kv: -kv[1][2])[:34]}
out["E6 trim.pointer sweep on Bash (LIMIT, KEEP): results cut, bytes, byte-turns"] = {
    str(cfg): v for cfg, v in sorted(sweep.items(), key=lambda kv: -kv[1][1])}
out["E6 real cuts: n, bytes saved, whole output read back later"] = real
out["E6 cuts the CLI then persisted anyway (the model saw a preview either way): n, whole bytes"] = cut_persisted
out["E7 reads"] = dict(reads)

# E8 subagents by type ---------------------------------------------------------------------------------------------
agents = defaultdict(lambda: [0, 0, 0.0, 0.0])
for c in table:
    if c["where"] != "subagent":
        continue
    for r in c["requests"]:
        if r["fresh"] and "inp" in r:
            cell = agents[(c["agent"] or "?", r["model"])]
            cell[0] += 1
            cell[1] += r["cw"]
            cell[2] += units(r)
            cell[3] += units(r) * USD.get(r["model"], 0) / 1e6
files = Counter((c["agent"] or "?") for c in table if c["where"] == "subagent")
out["E8 subagent files by type"] = dict(files.most_common(12))
out["E8 subagents by type and model: requests, cache write tokens, units, % of all units, list usd"] = {
    f"{a} | {m}": [v[0], v[1], round(v[2]), pct(v[2], total), round(v[3])] for (a, m), v in sorted(agents.items(), key=lambda kv: -kv[1][2])[:16]}
subs = defaultdict(list)                                 # the subagent column: one row per subagent context
for c in table:
    if c.get("sub"):
        subs[f'{c["agent"] or "?"} | {c["sub"]["model"]}'].append(c["sub"])
med = lambda xs: round(statistics.median(xs)) if xs else None  # noqa: E731
out["E8 subagent contexts by type and model: n, median first-request base, median requests, median return bytes"] = {
    k: [len(v), med([s["base"] for s in v]), med([s["requests"] for s in v]), med([s["return_bytes"] for s in v])]
    for k, v in sorted(subs.items(), key=lambda kv: -len(kv[1]))[:16]}

# E9 context edits the API applied (context_management.applied_edits) ------------------------------------------------
cleared = [(c["where"], r.get("cleared", (0, 0))) for c in table for r in c["requests"] if r["fresh"] and any(r.get("cleared", (0, 0)))]
out["E9 replies with applied context edits: n, most tool uses cleared at once, most input tokens cleared at once"] = [
    len(cleared), max((u for _, (u, _t) in cleared), default=0), max((tk for _, (_u, tk) in cleared), default=0)]
out["faults"] = [f"model {m!r} has no price in READ: {n} requests priced at the general 0.1x read" for m, n in unpriced.most_common()]
for line in out["faults"]:
    print("FAULT:", line, file=sys.stderr)
Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
