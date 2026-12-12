"""Token anatomy of headless sessions: what each piece of context costs over the session.
weight = chars/4 * (API calls made after it entered the context) -- what it costs in re-reads."""
import json, sys, collections as c, glob, os
tot = c.Counter(); size = c.Counter(); base = []; ncalls = []
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]
    calls = [i for i, r in enumerate(rows) if r.get("type") == "assistant" and (r.get("message") or {}).get("usage")]
    if not calls: continue
    u = rows[calls[0]]["message"]["usage"]; base.append(u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("input_tokens", 0))
    ncalls.append(len(calls))
    tools = {}
    for i, r in enumerate(rows):
        later = sum(1 for k in calls if k > i)
        items = []
        if r.get("type") == "attachment":
            a = r["attachment"]; txt = a.get("content") or a.get("stdout") or ""
            if isinstance(txt, list): txt = "\n".join(map(str, txt))
            items.append(("hook:" + str(a.get("hookName") or a.get("type")), txt))
        m = r.get("message") or {}
        cont = m.get("content")
        if r.get("type") == "assistant" and isinstance(cont, list):
            for x in cont:
                if x.get("type") == "tool_use": tools[x["id"]] = x["name"]; items.append(("call:" + x["name"], json.dumps(x.get("input"))))
                elif x.get("type") == "text": items.append(("say", x["text"]))
                elif x.get("type") == "thinking": items.append(("think", x.get("thinking", "")))
        if r.get("type") == "user":
            if isinstance(cont, str): items.append(("prompt", cont))
            elif isinstance(cont, list):
                for x in cont:
                    if x.get("type") == "tool_result":
                        t = x.get("content"); t = t if isinstance(t, str) else json.dumps(t)
                        items.append(("result:" + tools.get(x.get("tool_use_id"), "?"), t))
                    elif x.get("type") == "text": items.append(("prompt", x["text"]))
        for k, t in items:
            size[k] += len(t); tot[k] += len(t) / 4 * later
n = len(base)
print(f"{n} sessions; median first-call prefix {sorted(base)[n//2]:,} tokens; median API calls {sorted(ncalls)[n//2]}")
print(f"{'piece':40} {'chars/session':>14} {'re-read tokens/session':>22}")
for k, v in tot.most_common(25): print(f"{k:40} {size[k]/n:14,.0f} {v/n:22,.0f}")
