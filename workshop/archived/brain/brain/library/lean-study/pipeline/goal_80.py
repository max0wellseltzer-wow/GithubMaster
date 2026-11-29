"""Goal 80: cost of turns following typed user messages that look like corrections of a claim."""
import re
from ls_common import *
d = load()
RX = re.compile(r"\b(wrong|incorrect|not true|isn't true|untrue|you said|you claimed|false|that's not (right|true)|not correct|mistake)\b", re.I)
hits = []; ntyped = 0; typed_cost = 0.0
for s in d:
    if s["sub"]: continue
    ev = [e for e in s["ev"] if e["k"] in ("req", "user")]
    for i, e in enumerate(ev):
        if e["k"] != "user" or not e["typed"] or e["ts"] < SINCE: continue
        ntyped += 1
        j = i + 1; c = 0.0; n = 0
        while j < len(ev) and not (ev[j]["k"] == "user" and ev[j]["typed"]):
            if ev[j]["k"] == "req": c += ev[j]["cost"]; n += 1
            j += 1
        typed_cost += c
        if RX.search(e["text"]):
            hits.append((e["ts"], c, n, e["text"].replace("\n", " "), s["path"]))
tot = sum(h[1] for h in hits)
L = ["Goal 80. Window 14d, main sessions only (subagent prompts are not typed by Max).",
     "METHOD: typed user message (origin human, not meta, not starting with '<') matching words: wrong, incorrect, not true, you said, you claimed, false, not correct, mistake. Price = all deduped requests after it until the next typed message (includes subagent-free main requests only).",
     f"typed messages={ntyped} (their following turns cost ${typed_cost:,.2f}); word-match hits={len(hits)}, cost of their turns=${tot:,.2f} ({100*tot/max(typed_cost,1e-9):.1f}% of typed-turn cost); mean ${tot/max(len(hits),1):.2f} per hit.",
     "FALSE-POSITIVE RISK: the match is words only. 'false' appears in code/boolean talk, 'you said' in recalling instructions, 'mistake' in plans. A hit's turn also holds the correction work AND any new task in the same message, so dollars are an upper bound for the cost of the wrong claim. See sample reading below.", ""]
step = max(len(hits) // 10, 1)
sample = hits[::step][:10]
L.append("SAMPLE OF 10 (every %dth hit), text up to 220 chars; READ-VERDICT filled below by hand:" % step)
for k, h in enumerate(sample, 1):
    L.append(f"{k}. ${h[1]:.2f} turns={h[2]} | {h[3][:220]}")
L.append("")
L.append("TOP 5 by dollars:")
for h in sorted(hits, key=lambda h: -h[1])[:5]:
    L.append(f"   ${h[1]:.2f} turns={h[2]} | {h[3][:200]}")
open("C:/Autotrade/brain/library/lean-study/evidence/goal_80.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
