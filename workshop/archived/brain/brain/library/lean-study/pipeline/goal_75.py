"""Goal 75: repeated failed tool calls ranked by cost = count x average request price of the session (file)."""
import re, collections
from ls_common import *
d = load()
agg = collections.defaultdict(lambda: dict(n=0, usd=0.0, files=set(), sample=None, cmd=None))
tot_err = 0; tot_res = 0; tot_cost_err = 0.0
BS = chr(92)
def norm(t):
    t = t.strip().replace(BS, "/")
    t = re.sub(r"<tool_use_error>|</tool_use_error>", "", t)
    t = re.sub(r"[A-Za-z]:/[^\s'\"]+|/[\w./-]{3,}", "PATH", t)
    t = re.sub(r"toolu_\w+|[0-9a-f]{7,}", "ID", t)
    t = re.sub(r"\d+", "N", t)
    return re.sub(r"\s+", " ", t)[:90]
for s in d:
    rq = [e for e in s["ev"] if e["k"] == "req" and e["ts"] >= SINCE]
    if not rq: continue
    avg = sum(e["cost"] for e in rq) / len(rq)
    tools = {}
    for e in s["ev"]:
        if e["k"] == "req":
            for tid, nm, brief in e["tools"]: tools[tid] = (nm, brief)
    for e in s["ev"]:
        if e["k"] != "res" or e["ts"] < SINCE: continue
        tot_res += 1
        if not e["err"]: continue
        tot_err += 1; tot_cost_err += avg
        nm, brief = tools.get(e["id"], ("?", ""))
        if nm.startswith("mcp"): nm = "mcp"
        key = (nm, (brief.split() or [""])[0] if nm == "Bash" else "", norm(e["text"]))
        a = agg[key]; a["n"] += 1; a["usd"] += avg; a["files"].add(s["path"])
        if a["sample"] is None: a["sample"] = e["text"][:300].replace("\n", " "); a["cmd"] = brief[:200].replace("\n", " ")
L = [f"Goal 75. Window 14d. tool results={tot_res}, is_error={tot_err} ({100*tot_err/max(tot_res,1):.1f}%), cost at one extra avg turn each = ${tot_cost_err:,.2f}",
     "Cost model: each failed call costs one extra turn at that transcript's average request price (main or subagent file). Real failure cost (retry reasoning, bigger context) is not measured.",
     "Key = tool, first word of Bash command, error text normalised (paths, digits, ids masked) to 90 chars. 'Repeated' = count >= 2.", ""]
ranked = sorted(agg.items(), key=lambda kv: -kv[1]["usd"])
rep = [kv for kv in ranked if kv[1]["n"] >= 2]
L.append(f"distinct keys={len(agg)}, repeated keys={len(rep)}, repeated errors cost ${sum(v['usd'] for k,v in rep):,.2f}")
L.append("TOP 10 (repeated):")
for n, (k, v) in enumerate(rep[:10], 1):
    L.append(f"{n}. n={v['n']} ${v['usd']:.2f} files={len(v['files'])} tool={k[0]} cmd0={k[1]!r}\n     err: {v['sample'][:260]}\n     call: {v['cmd'][:200]}")
open("C:/Autotrade/brain/library/lean-study/evidence/goal_75.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
