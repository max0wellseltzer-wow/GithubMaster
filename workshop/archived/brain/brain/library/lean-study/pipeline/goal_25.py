"""Goal 25: cache re-writes after a gap. Join gap length x previous stop_reason x TTL of the write."""
import collections
from ls_common import *
d = load()
tot = 0; rows = collections.defaultdict(lambda: [0, 0.0, 0.0, 0])   # key -> n, premium$, total write$ of those reqs, rewritten tokens
all_rewrite = 0.0; first_writes = 0.0; n_req = 0
def bucket(g):
    return "<5m" if g < 300 else "5m-1h" if g < 3600 else "1h-6h" if g < 21600 else ">6h"
for s in d:
    rs = reqs(s)
    ev = s["ev"]
    # next-trigger lookup: was the gap ended by a typed human message?
    prev = None; typed_between = False
    seq = [e for e in ev if e["k"] in ("req", "user")]
    prevreq = None; sawtyped = False; sawnotice = False
    for e in seq:
        if e["k"] == "user":
            if e["typed"]: sawtyped = True
            elif "task-notification" in e["text"]: sawnotice = True
            continue
        if e["ts"] < SINCE: prevreq = e; sawtyped = sawnotice = False; continue
        tot += e["cost"]; n_req += 1
        ctx = e["i"] + e["w5"] + e["w1"] + e["r"]; w = e["w5"] + e["w1"]
        p = PRICE.get(e["model"], PRICE["claude-opus-5-5"])
        wprice = (e["w5"] * p[1] + e["w1"] * p[2]) / max(w, 1)
        if prevreq is not None:
            pctx = prevreq["i"] + prevreq["w5"] + prevreq["w1"] + prevreq["r"]
            cold = ctx > 5000 and e["r"] < 0.2 * ctx and ctx >= 0.7 * pctx
            if cold:
                rew_tok = min(w, pctx)
                prem = rew_tok * (wprice - p[3]) / 1e6          # extra paid vs reading the same tokens
                gap = e["ts"] - prevreq["ts"]
                trig = "typed" if sawtyped else "notice" if sawnotice else "tool/auto"
                ttl = "1h" if e["w1"] >= e["w5"] else "5m"
                key = (("sub" if s["sub"] else "main"), bucket(gap), prevreq["stop"], trig, ttl)
                r = rows[key]; r[0] += 1; r[1] += prem; r[2] += w * wprice / 1e6; r[3] += rew_tok
                all_rewrite += prem
        prevreq = e; sawtyped = sawnotice = False
L = [f"Goal 25. Window 14d to 2026-11-01. Requests (dedup requestId) = {n_req}, total spend ${tot:,.2f}",
     "Definition: a request is a re-write if ctx>5000, cache_read<20% of ctx, and ctx>=70% of previous request ctx (so not a fresh/compacted context).",
     "Rewrite cost = premium: min(written, prev ctx) tokens x (write price - read price). Sum = $%.2f = %.1f%% of spend." % (all_rewrite, 100 * all_rewrite / tot),
     "Columns: agent, gap bucket, prev stop_reason, what arrived before this request (typed=Max typed, notice=background task, tool/auto=tool result), write TTL.", ""]
L.append("%-5s %-6s %-11s %-10s %-4s %6s %10s %12s %12s" % ("who", "gap", "prev_stop", "trigger", "ttl", "n", "premium$", "writes$all", "tokens"))
for k, v in sorted(rows.items(), key=lambda kv: -kv[1][1])[:25]:
    L.append("%-5s %-6s %-11s %-10s %-4s %6d %10.2f %12.2f %12d" % (*[str(x) for x in k], v[0], v[1], v[2], v[3]))
# marginals
for name, idx in (("gap bucket", 1), ("prev stop", 2), ("trigger", 3), ("ttl", 4), ("who", 0)):
    m = collections.defaultdict(lambda: [0, 0.0])
    for k, v in rows.items(): m[k[idx]][0] += v[0]; m[k[idx]][1] += v[1]
    L.append(""); L.append("By " + name + ": " + "; ".join(f"{a}: n={b[0]} ${b[1]:.2f}" for a, b in sorted(m.items(), key=lambda kv: -kv[1][1])))
L.append("")
L.append("Limits: request ts is the first block's log time, so gap includes the model's own generation/tool time. Cache misses with short gap (<5m) are busts (edit of prefix, TTL 5m vs 1h), not idle gaps. The task's 5.3% figure uses another definition; compare above share.")
open("C:/Autotrade/brain/library/lean-study/evidence/goal_25.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
