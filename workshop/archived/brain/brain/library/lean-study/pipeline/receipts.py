"""receipts.py: write the headless run receipts and price check; print this session's own bill. usage: python -I receipts.py <scratchpad> <out.txt> <session-id>"""
import glob, json, os, sys
sp, out, sid = sys.argv[1], sys.argv[2], sys.argv[3]
PR = {"claude-opus-5-5": (4, 5, 8, .2, 20), "claude-fable-5-1": (10, 12.5, 20, .25, 50), "claude-sonnet-5-5": (2, 2.5, 4, .1, 10), "claude-haiku-5-5": (1, 1.25, 2, .1, 5)}
L = ["RUN RECEIPTS: the same six-transcript digest job. Effort test: compare 'seeds' (high) with 'seeds_om' (medium), both Opus 5.5.",
     "name, model, input, 1 h write, read, output, thinking n/a, receipt $, recomputed from the price list $, seconds"]
for f in sorted(glob.glob(os.path.join(sp, "runs", "*.json"))):
    try:
        r = json.load(open(f, encoding="utf-8"))
    except ValueError:
        continue
    u = r.get("usage") or {}
    m = list((r.get("modelUsage") or {}).keys())
    p = PR.get(m[0]) if m else None
    i, w, rd, o = u.get("input_tokens", 0), u.get("cache_creation_input_tokens", 0), u.get("cache_read_input_tokens", 0), u.get("output_tokens", 0)
    calc = (i * p[0] + w * p[2] + rd * p[3] + o * p[4]) / 1e6 if p else 0
    L.append(f"{os.path.basename(f)[:-5]:14} {m} {i} {w} {rd} {o}  receipt {r.get('total_cost_usd', 0):.4f}  recomputed {calc:.4f}  {round(r.get('duration_ms', 0) / 1000)}s")
open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
b = os.path.expanduser("~/.claude/projects/C--Autotrade/" + sid)
def bill(fs):
    seen, t = set(), 0.0
    n = 0
    for f in fs:
        for l in open(f, encoding="utf-8", errors="replace"):
            if '"usage"' not in l:
                continue
            try:
                m = json.loads(l).get("message") or {}
            except ValueError:
                continue
            u, i = m.get("usage"), m.get("id")
            if not isinstance(u, dict) or not i or i in seen:
                continue
            seen.add(i)
            n += 1
            p = PR.get(m.get("model"), PR["claude-opus-5-5"])
            cc = u.get("cache_creation") or {}
            w = u.get("cache_creation_input_tokens", 0) or 0
            w1 = cc.get("ephemeral_1h_input_tokens", 0) or 0
            t += ((u.get("input_tokens", 0) or 0) * p[0] + w1 * p[2] + (w - w1) * p[1] + (u.get("cache_read_input_tokens", 0) or 0) * p[3] + (u.get("output_tokens", 0) or 0) * p[4]) / 1e6
    return n, t
print("THIS SESSION main replies, $:", bill([b + ".jsonl"]), "agents replies, $:", bill(glob.glob(b + "/subagents/*.jsonl")))
