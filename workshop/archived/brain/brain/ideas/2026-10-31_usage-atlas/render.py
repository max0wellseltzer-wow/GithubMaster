"""Print the deep audit JSON as short tables. python render.py deep_16d.json [--short]"""
import json, sys, statistics as st
from datetime import datetime, timezone
d = json.load(open(sys.argv[1], encoding="utf-8"))
short = "--short" in sys.argv
T, G = d["T"], d["G"]
CPT = 3.6
TW = T["weighted"]
M = lambda v: f"{v/1e6:.2f}"
P = lambda v, t=TW: f"{100*v/t:.1f}%" if t else "-"
# $ per million: input, output, read; writes are input x1.25 / x2
PR = {"claude-fable-5-1": (10, 50, .25), "claude-fable-5": (10, 50, 1), "claude-opus-5-5": (4, 20, .2), "claude-opus-5": (5, 25, .5),
      "claude-sonnet-5-5": (2, 10, .2), "claude-sonnet-5": (3, 15, .3), "claude-haiku-5-5": (.1, .5, .01), "claude-haiku-5": (1, 5, .1)}


def tbl(title, name, keys, sort=None, top=None, fmt=None):
    g = G.get(name, {})
    rows = list(g.items())
    if sort:
        rows.sort(key=lambda kv: -kv[1].get(sort, 0))
    else:
        rows.sort()
    if top:
        rows = rows[:top]
    print(f"\n## {title}" + (f" ({len(g)} total)" if top else ""))
    for k, v in rows:
        vals = []
        for x in keys:
            y = v.get(x, 0)
            vals.append(f"{x}={y/1e6:.2f}M" if abs(y) >= 1e6 else f"{x}={y:.0f}")
        print(f"  {str(k)[:64]:<64} " + " ".join(vals))


print("# TOTALS", {k: (round(v / 1e6, 2) if abs(v) > 1e5 else round(v)) for k, v in T.items()})
print("share of weighted: read", P(.1 * T["read"]), "w1h", P(2 * T["w1h"]), "w5", P(1.25 * T["w5"]), "output", P(5 * T["output"]), "input", P(T["input"]))
print("thinking share of output", P(T["thinking"], T["output"]), "| context per reply", round((T["read"] + T["w1h"] + T["w5"] + T["input"]) / T["replies"]), "| output per reply", round(T["output"] / T["replies"]))
print("\n## MODELS with list-price dollars (reads at the model's own rate)")
tot = 0
for m, v in sorted(G["model"].items(), key=lambda kv: -kv[1]["weighted"]):
    p = PR.get(m)
    usd = None
    if p:
        usd = (v["input"] * p[0] + v["w5"] * p[0] * 1.25 + v["w1h"] * p[0] * 2 + v["read"] * p[2] + v["output"] * p[1]) / 1e6
        tot += usd
    print(f"  {m:<26} replies={v['replies']:.0f} weighted={M(v['weighted'])}M ({P(v['weighted'])}) read={M(v['read'])} w1h={M(v['w1h'])} w5={M(v['w5'])} out={M(v['output'])} think={M(v['thinking'])} usd={usd and round(usd)}")
print("  total list-price usd", round(tot))
tbl("STREAMS", "stream", ["replies", "weighted", "read", "w1h", "w5", "output", "thinking"])
print("\n## DAYS: weighted M by stream, top efforts by output")
for day in sorted(G["day"]):
    v = G["day"][day]
    s = G["day_stream"].get(day, {})
    e = G["day_eff"].get(day, {})
    mdl = G["day_model"].get(day, {})
    print(f"  {day} w={M(v['weighted'])} rep={v['replies']:.0f} ctx/rep={(v['read']+v['w1h']+v['w5'])/max(v['replies'],1)/1000:.0f}k out/rep={v['output']/max(v['replies'],1):.0f} think%={100*v['thinking']/max(v['output'],1):.0f} main={M(s.get('main',0))} bg={M(s.get('bg',0))} sub={M(s.get('sub',0))} eff={ {k:round(x/1e6,2) for k,x in e.items()} } mdl={ {k.replace('claude-',''):round(x/1e6,1) for k,x in mdl.items()} }")
tbl("EFFORT (model|effort)", "effort", ["replies", "weighted", "output", "thinking"], sort="weighted", top=14)
print("  per reply:", {k: (round(v["output"] / v["replies"]), round(v["thinking"] / v["replies"]), round(v["ctx"] / v["replies"] / 1000)) for k, v in sorted(G["effort"].items(), key=lambda kv: -kv[1]["weighted"])[:10]})
tbl("CONTEXT BANDS", "band", ["replies", "weighted", "read_w"])
tbl("REPLY AGE in session", "age", ["replies", "weighted", "ctx"])
tbl("CACHE REWRITES", "miss", ["n", "big", "rewrite_tokens", "extra_weighted"], sort="extra_weighted")
tbl("REWRITES by stream", "miss_stream", ["extra_weighted"], sort="extra_weighted", top=12)
tbl("GAP since previous reply", "gap", ["replies", "misses", "extra_weighted"])
tbl("UNEXPLAINED by gap", "unexpl_gapband", ["n", "w"])
print("\n## ATTACHMENT LIFT at unexplained rewrites (P(type|miss)/P(type|all))")
un = sum(v.get("unexpl", 0) for v in G["att_lift"].values()) or 1
al = sum(v.get("all", 0) for v in G["att_lift"].values()) or 1
for k, v in sorted(G["att_lift"].items(), key=lambda kv: -kv[1].get("unexpl", 0))[:14]:
    print(f"  {k:<28} unexpl={v.get('unexpl',0):.0f} all={v.get('all',0):.0f} rate={100*v.get('unexpl',0)/max(v.get('all',1),1):.1f}%")
print("\n## RENT by category (weighted M at 3.6 chars/token: write once + 0.1 x replies held)")
for k, v in sorted(G["rent_cat"].items(), key=lambda kv: -kv[1]["rent"])[:32]:
    print(f"  {k:<30} n={v['n']:.0f} tokens={v['chars']/CPT/1e6:.2f}M rent={v['rent']/CPT/1e6:.2f}M ({P(v['rent']/CPT)}) held={v['replies_held']/max(v['n'],1):.0f} replies")
for nm, t, top in (("rent_read", "READ files", 18), ("rent_shell", "SHELL commands", 18), ("rent_skill", "SKILL bodies", 14), ("rent_asst", "ASSISTANT output kept in context", 12), ("rent_meta", "META rows", 8)):
    if short:
        top = min(top, 6)
    print(f"\n## RENT: {t} ({len(G.get(nm,{}))} keys)")
    for k, v in sorted(G.get(nm, {}).items(), key=lambda kv: -kv[1]["rent"])[:top]:
        print(f"  {k[:58]:<58} n={v['n']:.0f} tokens={v['chars']/CPT/1e3:.0f}k rent={v['rent']/CPT/1e6:.2f}M")
print("\n## CHARS PER TOKEN measured", {k: v["median_chars_per_token"] for k, v in d.get("cpt", {}).items()}, {k: v["n"] for k, v in d.get("cpt", {}).items()})
print("THINKING RETAINED test", d.get("think_retained"))
print("\n## SIMS")
print(" cap tool results:", {k: (round(v["saved_rent"] / CPT / 1e6, 1), round(v["hits"])) for k, v in G.get("sim_cap", {}).items()})
print(" clear tool results after K replies:", {k: round(v["saved_rent"] / CPT / 1e6, 1) for k, v in G.get("sim_age", {}).items()})
print(" split sessions every M replies, net:", {k: round(v["net"] / 1e6, 1) for k, v in G.get("sim_split", {}).items()})
print(" other:", {k: {a: round(b) for a, b in v.items()} for k, v in G.get("sim", {}).items()})
print(" streaks:", {k: round(T.get(k, 0)) for k in ("ro_streak_extra_trips", "ro_streak_w", "ro_streak_read_w", "single_streak_extra_trips", "single_streak_w", "after_error_replies", "after_error_w")})
tbl("TOOLS PER REPLY", "ntools", ["replies", "weighted"])
print("\n## TOOLS")
for k, v in sorted(G["tool"].items(), key=lambda kv: -kv[1].get("result_chars", 0))[:18]:
    z = d["sizes"].get(k, {})
    print(f"  {k[:30]:<30} calls={v.get('calls',0):.0f} errs={v.get('errors',0):.0f} in={v.get('input_chars',0)/CPT/1e3:.0f}k out={v.get('result_chars',0)/CPT/1e6:.2f}M p50={z.get('p50',0)} p90={z.get('p90',0)} p99={z.get('p99',0)} max={z.get('max',0)}")
tbl("ERRORS top", "errtext", ["n"], sort="n", top=22 if not short else 8)
tbl("DENIALS", "denials", ["n"])
tbl("DUPLICATE results (byte identical, 500+ chars)", "dups", ["n", "chars"])
tbl("DUP by tool", "duptool", ["n", "chars"], sort="chars", top=6)
tbl("TEXT", "text", ["replies", "chars"])
tbl("TURN KINDS", "turn", ["n", "replies", "w"], sort="w")
tbl("PROMPT LENGTH bins (human)", "pbin", ["n", "replies", "w"])
print("  turn w", d["sizes"].get("__turn_w"), "\n  turn replies", d["sizes"].get("__turn_replies"))
tbl("TOP PROMPTS by cost", "prompts", ["n", "w"], sort="w", top=16 if not short else 5)
tbl("REPEATED PROMPTS by count", "prompts", ["n", "w"], sort="n", top=14 if not short else 5)
tbl("PROMPT SOURCE", "promptsrc", ["n", "w"], sort="w", top=8)
tbl("TIME SINCE HUMAN PROMPT", "since_human", ["replies", "w"], sort="w")
S = d["sessions"]
print("\n## SESSIONS", len(S), "streams, main/bg", sum(1 for s in S if not s["sub"]), "sub", sum(1 for s in S if s["sub"]))
by = {}
for s in S:
    e = by.setdefault(s["parent"], {"w": 0, "own": 0, "subs": 0, "title": "", "replies": 0, "maxc": 0, "comps": 0, "start": s["start"], "end": s["end"], "human": 0, "stream": s["stream"]})
    e["w"] += s["w"]
    e["subs"] += 1 if s["sub"] else 0
    e["replies"] += s["replies"]
    e["maxc"] = max(e["maxc"], s["maxc"])
    e["comps"] += s["comps"]
    e["start"], e["end"] = min(e["start"], s["start"]), max(e["end"], s["end"])
    e["human"] += s["human"]
    if not s["sub"]:
        e["title"], e["stream"], e["own"] = s["title"], s["stream"], s["w"]
tree = sorted(by.values(), key=lambda e: -e["w"])
n = len(tree)
print(" concentration:", {f"top {p}%": P(sum(e["w"] for e in tree[:max(1, n * p // 100)])) for p in (1, 5, 10, 25, 50)}, "sessions", n, "median w", round(st.median(e["w"] for e in tree)))
for e in tree[:14 if not short else 5]:
    print(f"  w={M(e['w'])} own={M(e['own'])} {e['stream']:<4} rep={e['replies']} maxC={e['maxc']//1000}k comps={e['comps']} subs={e['subs']} human={e['human']} hrs={(e['end']-e['start'])/3600:.1f} | {e['title'][:60]}")
sp = {}
for e in tree:
    h = (e["end"] - e["start"]) / 3600
    b = "<1h" if h < 1 else "1-4h" if h < 4 else "4-8h" if h < 8 else "8-24h" if h < 24 else "1d+"
    sp.setdefault(b, [0, 0])
    sp[b][0] += 1
    sp[b][1] += e["w"]
print(" by span:", {k: (v[0], M(v[1])) for k, v in sp.items()})
mc = {}
for e in tree:
    b = "<116k" if e["maxc"] < 116e3 else "116-150k" if e["maxc"] < 150e3 else "150-300k" if e["maxc"] < 3e5 else "300-600k" if e["maxc"] < 6e5 else "600k+"
    mc.setdefault(b, [0, 0])
    mc[b][0] += 1
    mc[b][1] += e["w"]
print(" by peak context:", {k: (v[0], M(v[1])) for k, v in mc.items()})
pj = {}
for s in S:
    pj[s["project"]] = pj.get(s["project"], 0) + s["w"]
print(" by project:", {k[-30:]: M(v) for k, v in sorted(pj.items(), key=lambda kv: -kv[1])[:6]})
print("\n## SUBAGENTS")
for k, v in sorted(G.get("agent_type", {}).items(), key=lambda kv: -kv[1]["w"])[:14]:
    mdl = {a[6:].replace("claude-", ""): round(b) for a, b in v.items() if a.startswith("model:")}
    print(f"  {k[:30]:<30} runs={v['runs']:.0f} replies={v['replies']:.0f} w={M(v['w'])}M ({P(v['w'])}) per-run={v['w']/v['runs']/1e3:.0f}k birthC={v['first_c']/v['runs']/1e3:.1f}k {mdl}")
tbl("AGENT CALLS type|model", "agent_calls", ["n", "brief_chars"], sort="n", top=12)
C = d["compactions"]
print("\n## COMPACTIONS", len(C))
if C:
    byd = {}
    for c in C:
        byd.setdefault(datetime.fromtimestamp(c["ts"], timezone.utc).strftime("%m-%d") + "|" + str(c["trigger"]) + "|" + str(c["sb"])[:5], []).append(c)
    print(" ", {k: len(v) for k, v in sorted(byd.items())})
    pre = [c["pre"] for c in C if c.get("pre")]
    post = [c["post"] for c in C if c.get("post")]
    ms = [c["ms"] for c in C if c.get("ms")]
    print("  pre median", pre and st.median(pre), "post median", post and st.median(post), "ms median", ms and st.median(ms), "sum pre", sum(pre), "max pre", pre and max(pre))
    print("  last ts", datetime.fromtimestamp(max(c["ts"] for c in C), timezone.utc).isoformat())
print("\n## ADVISOR/ITERATIONS"); [print(" ", k, {a: round(b) for a, b in v.items()}) for k, v in G.get("iter", {}).items()]
tbl("TIER|SPEED", "tier", ["n"]); tbl("API ERRORS", "api_err", ["n"], sort="n", top=8)
tbl("VERSIONS", "ver", ["replies", "weighted"], sort="weighted", top=8)
tbl("ATTRIBUTED SKILL", "skill", ["replies", "weighted"], sort="weighted", top=14 if not short else 5)
tbl("ENTRY|KIND", "entry", ["replies", "weighted"], sort="weighted")
print("\n## HOUR OF DAY NY", {k: round(v["weighted"] / 1e6, 1) for k, v in sorted(G["hod"].items())})
print("DOW", {k: round(v["weighted"] / 1e6, 1) for k, v in G["dow"].items()})
hc = {int(k): v for k, v in d["hour_cost"].items()}
hs = {int(k): v for k, v in d["hour_sess"].items()}
cc = {}
for h, w in hc.items():
    b = min(hs[h], 8)
    cc.setdefault(b, [0, 0])
    cc[b][0] += 1
    cc[b][1] += w
print("CONCURRENCY streams-active-in-hour -> (hours, weighted M):", {k: (v[0], M(v[1])) for k, v in sorted(cc.items())})
if hc:
    lo, hi = min(hc), max(hc)
    win5 = [sum(hc.get(h + i, 0) for i in range(5)) for h in range(lo, hi + 1)]
    print("max 5h window M", M(max(win5)), "median active 5h M", M(st.median(x for x in win5 if x > 0)), "active hours", len(hc), "of", hi - lo + 1)
    ts = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp() // 3600)
    print("since week start 10-29 13:00Z M", M(sum(w for h, w in hc.items() if h >= ts("2026-10-29T13:00"))))
    print("since 10-30 20:50Z (20% reading) M", M(sum(w for h, w in hc.items() if h >= ts("2026-10-30T21:00"))))
    print("week 10-22 13Z..10-29 13Z M", M(sum(w for h, w in hc.items() if ts("2026-10-22T13:00") <= h < ts("2026-10-29T13:00"))))
    print("week 10-15 13Z..10-22 13Z M (partial)", M(sum(w for h, w in hc.items() if ts("2026-10-15T13:00") <= h < ts("2026-10-22T13:00"))))
print("\n## ATTACHMENTS")
for k, v in sorted(G["att"].items(), key=lambda kv: -kv[1]["rendered_chars"])[:22]:
    print(f"  {k:<26} n={v['n']:.0f} tokens={v['rendered_chars']/CPT/1e3:.0f}k raw={v['raw_bytes']/1e6:.1f}MB")
tbl("HOOKS", "hooks", ["n", "chars"], sort="chars", top=14 if not short else 5)
print("\n## BIRTH attachments (before first reply, main sessions)")
for k, v in sorted(G.get("birth_att", {}).items(), key=lambda kv: -kv[1]["chars"])[:14]:
    print(f"  {k:<26} n={v['n']:.0f} tokens-each={v['chars']/CPT/max(v['n'],1):.0f}")
print("FIRST REPLY CONTEXT by day|kind", {k: (v["n"], round(v["median"] / 1000, 1)) for k, v in d["first_c"].items()})
q = d.get("quota") or []
print("\n## QUOTA samples", len(q), json.dumps(q[-1])[:400] if q else "")
tbl("SYSTEM rows", "system", ["n"], sort="n", top=14)
