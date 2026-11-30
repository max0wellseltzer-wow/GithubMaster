"""The window search again, with every assumption that can be measured replaced by its measurement from real compactions.

    python lab5.py table.pkl compactions.json lab.json
"""
import json
import pickle
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime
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
med = lambda xs: round(statistics.median(xs)) if xs else None  # noqa: E731


def scant(n: int, what: str) -> None:
    """A corpus too small for the search: say so and stop cleanly, not with a ZeroDivisionError."""
    print(f"not enough data: n={n} ({what})")
    sys.exit(0)


for model in sorted({r["model"] for c in table for r in c["requests"] if r["model"] not in READ and "inp" in r}):
    print(f"FAULT: model {model!r} has no price in READ; priced at the general 0.1x read", file=sys.stderr)
total = sum(inside(r) + 5.0 * r["out"] for c in table for r in c["requests"] if ok(r))
stamps = [r["ts"] for c in table for r in c["requests"] if r.get("ts")]
if not total or not stamps:
    scant(0, "requests with usage and a time")
last = max(stamps)
mains = [c for c in table if c["where"] == "main"]

# 1 what the transcripts say about real compactions -----------------------------------------------------------------
main_c = [c for c in comps if c["where"] == "main" and c["pre"]]
auto = [c for c in main_c if c["trigger"] == "auto"]
hist = Counter()
for c in auto:
    day = datetime.fromisoformat(c["ts"].replace("Z", "+00:00")).strftime("%m-%d")[:4]
    bucket = "over 900k" if c["pre"] > 900000 else "400k-900k" if c["pre"] > 400000 else f"{c['pre'] // 10000 * 10}k" if c["pre"] < 200000 else "200k-400k"
    hist[(("11-1x on" if day >= "11-1" else "before 11-10"), bucket)] += 1
print("auto compactions by period and size before:", dict(sorted(hist.items())))
summ = [c["summary"] * fit["user text bytes"] for c in main_c if c["summary"]]
print("summary tokens (bytes x fitted user-text rate): n", len(summ), "median", med(summ), "p90", round(sorted(summ)[int(len(summ) * 0.9)]) if summ else None)
print("seconds a compaction took: median", med([c["ms"] / 1000 for c in main_c if c["ms"]]), "| messages kept verbatim: median", med([c["kept"] for c in main_c]))

# 2 from the table: the first request after a real compaction, and what was read again -----------------------------------
frac, after, above, redo_n, redo_tok, base = [], [], [], [], [], [0, 0]
for c in mains:
    rs, marks = c["requests"], sorted({n for n, _ in c["boundaries"]})
    reads = [(at, extra["read"][0], extra["read"][3]) for at, kind, label, n, fresh, extra in c["items"] if fresh and extra and "read" in extra]
    for k, n in enumerate(marks):
        if not (0 < n < len(rs)) or "inp" not in rs[n] or "inp" not in rs[0] or not prompt(rs[n]):
            continue
        frac.append(rs[n]["cw"] / prompt(rs[n]))
        after.append(prompt(rs[n]))
        above.append(prompt(rs[n]) - prompt(rs[0]))
        end = marks[k + 1] if k + 1 < len(marks) else len(rs)
        before = {p for at, p, _ in reads if at <= n}
        again = [(p, b) for at, p, b in reads if n < at <= end and p in before]
        redo_n.append(len(again))
        redo_tok.append(sum(b for _, b in again) * fit["tool result bytes"])
    for at, p, b in reads:                                                  # for scale: re-reads with no compaction between
        start = max([m for m in marks if m < at], default=-1)
        base[0] += 1
        base[1] += any(q == p and start < a < at for a, q, _ in reads)
if not frac:
    scant(0, "real compactions in main sessions with a request after them")
print("first request after a compaction: n", len(frac), "| share written again: median", round(statistics.median(frac), 3),
      "| prompt: median", med(after), "| above the session's first prompt: median", med(above))
print("files read again after a compaction that were read before it: mean per compaction", round(statistics.mean(redo_n), 2),
      "median", med(redo_n), "| tokens: mean", round(statistics.mean(redo_tok)), "| with no compaction between, share of reads that repeat a file:",
      round(100 * base[1] / base[0], 1) if base[0] else None, "%")

# 3 the search --------------------------------------------------------------------------------------------------------
WRITTEN, SUMMARY = statistics.median(frac), statistics.median(summ) if summ else 8000
KEPT = statistics.median(above)                      # tokens a compacted conversation holds above its own first prompt
REDO_N, REDO_TOK = statistics.mean(redo_n), statistics.mean(redo_tok)
for c in mains:
    rs, marks = c["requests"], {n for n, _ in c["boundaries"]}
    for i in range(1, len(rs)):
        r, p = rs[i], rs[i - 1]
        if ok(r) and "inp" in p and r["ts"] and p["ts"]:
            gone = prompt(p) - r["cr"]
            r["idle"] = gone > max(2000, 0.05 * prompt(p)) and i not in marks and r["model"] == p["model"] and r["ts"] - p["ts"] > 3600


def simulate(cap, idle_at, recent=False, redo=1.0):
    real, sim, cuts = defaultdict(float), defaultdict(float), 0
    for c in mains:
        rs = c["requests"]
        if "inp" not in rs[0] if rs else True:
            continue
        marks, removed, small = {n for n, _ in c["boundaries"]}, 0, prompt(rs[0]) + KEPT
        for i, r in enumerate(rs):
            if not ok(r) or (recent and (r["ts"] or 0) < last - 14 * 86400):
                continue
            if i in marks:
                removed = 0
            size, cost, m = prompt(r), inside(r), r["model"]
            now = size - removed
            real[m] += cost
            if now > small * 1.15 and ((cap and now > cap) or (idle_at and r.get("idle") and now > idle_at)):
                sim[m] += (now * rm(r) + SUMMARY * 5.0                                         # the summary call, cache warm
                           + small * (WRITTEN * wm(r) + (1 - WRITTEN) * rm(r))                 # the next request, part written again
                           + redo * (REDO_TOK * wm(r) + REDO_N * (small * rm(r) + 5.0 * r["out"])))   # files read again, a request each
                removed, cuts = size - small, cuts + 1
            else:
                sim[m] += cost * now / size if size else cost
    return real, sim, cuts


def row(name, **kw):
    runs = [simulate(cap, 100000, **kw) for cap in CAPS]
    whole = total if not kw.get("recent") else None
    out = []
    for real, sim, cuts in runs:
        denom = whole or sum(real.values())
        out.append(round(100 * (sum(real.values()) - sum(sim.values())) / denom, 1))
    print(f"  {name:44}", out, "cuts", [n for *_, n in runs])
    return runs


CAPS = (100000, 120000, 140000, 160000, 180000, 200000, 225000, 250000, 275000, 300000, 350000, 400000, 500000)
print("measured inputs: written-again share", round(WRITTEN, 3), "| summary tokens", round(SUMMARY), "| kept above first prompt", round(KEPT),
      "| files read again per compaction", round(REDO_N, 2), "at", round(REDO_TOK), "tokens")
print("saving, idle cut at 100,000 in every column; trigger points:", CAPS)
runs = row("all sessions, % of all cost")
row("last 14 days, % of that period's input cost", recent=True)
row("all sessions, read-again cost x3", redo=3.0)
row("all sessions, read-again cost x0", redo=0.0)
print("per model, % of that model's own input-side cost:")
for model in sorted(runs[0][0], key=lambda m: -runs[0][0][m])[:5]:
    real = runs[0][0][model]
    print(f"  {model:20} read {rm({'model': model})}", [round(100 * (real - sim[model]) / real, 1) for _, sim, _ in runs])
recent_mix = Counter()
for c in mains:
    for r in c["requests"]:
        if ok(r) and (r["ts"] or 0) > last - 14 * 86400:
            recent_mix[r["model"]] += inside(r) + 5.0 * r["out"]
real0, sim0, cuts0 = simulate(None, None)
print("check, no window and no idle cut: cuts", cuts0, "difference", round(sum(real0.values()) - sum(sim0.values()), 6))
views = {"all sessions": [100 * (sum(r.values()) - sum(s.values())) / total for r, s, _ in runs]}
for name, kw in (("last 14 days", {"recent": True}), ("read-again x3", {"redo": 3.0}), ("read-again x0", {"redo": 0.0})):
    rs_ = [simulate(cap, 100000, **kw) for cap in CAPS]
    views[name] = [100 * (sum(r.values()) - sum(s.values())) / (sum(r.values()) if kw.get("recent") else total) for r, s, _ in rs_]
for model in [m for m in ("claude-opus-5-5", "claude-fable-5-2") if runs[0][0].get(m)]:
    views[model] = [100 * (runs[0][0][model] - s[model]) / runs[0][0][model] for _, s, _ in runs]
print("points below the best trigger of each view (0 = best), and the worst of them, per trigger:")
for i, cap in enumerate(CAPS):
    lost = {name: round(max(v) - v[i], 1) for name, v in views.items()}
    print(f"  {cap:>7,}", lost, "worst", max(lost.values()))
for window in (280000, 300000, 320000, 340000, 360000):
    print(f"  window {window:,}: trigger {window - 32000:,} if a 32,000 reserve applies (as the real compactions show), {round(window * 0.7):,} if the 70% override applies")
print("main-session cost by model, last 14 days %:", {m: round(100 * v / sum(recent_mix.values()), 1) for m, v in recent_mix.most_common(5)} if recent_mix else "none")
