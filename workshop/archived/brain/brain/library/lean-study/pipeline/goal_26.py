"""Goal 26: verifier subagents."""
import re, collections
from ls_common import *
d = load()
import json
def handback(path):
    """Final report is the input.message of the last SubagentHandback tool_use (not assistant text)."""
    out = ""
    for line in open(path, encoding="utf-8", errors="replace"):
        if "SubagentHandback" not in line: continue
        try: row = json.loads(line)
        except ValueError: continue
        c = (row.get("message") or {}).get("content")
        for b in c if isinstance(c, list) else []:
            if b.get("type") == "tool_use" and b.get("name") == "SubagentHandback": out = (b.get("input") or {}).get("message") or out
    return out
rx = re.compile(r"verif|audit|check", re.I)
rows = []
for s in d:
    if not s["sub"]: continue
    m = s["meta"]; at = m.get("agentType") or "?"; desc = m.get("description") or ""
    rq = [e for e in s["ev"] if e["k"] == "req" and e["ts"] >= SINCE]
    if not rq: continue
    named = at in ("numbers-auditor", "edge-adversary")
    byd = bool(rx.search(desc)) and not named
    if not (named or byd): continue
    final = handback(s["path"]) or ""
    if not final:
        for e in reversed(s["ev"]):
            if e["k"] == "req" and e["text"].strip(): final = e["text"]; break
    dollars = sum(e["cost"] for e in rq)
    rows.append((at, desc, dollars, len(rq), final, named, m.get("model"), s["path"]))
L = ["Goal 26. Window 14d. Subagent transcripts only; cost = all requests of that subagent file (dedup requestId)."]
grp = collections.defaultdict(list)
for r in rows: grp[("NAMED:" + r[0]) if r[5] else "BY-DESCRIPTION (verify|audit|check in task description)"].append(r)
for g, rs in grp.items():
    tot = sum(r[2] for r in rs)
    if g == "NAMED:numbers-auditor":
        hit = [r for r in rs if re.search(r"DIFFERS|NO SOURCE", r[4])]
        L.append(f"{g}: runs={len(rs)} dollars=${tot:.2f} reports with DIFFERS or NO SOURCE (final message)={len(hit)}")
    elif g == "NAMED:edge-adversary":
        kw = [r for r in rs if re.search(r"break|breaks|fail|defect|bug|counterexample|wrong|flaw|vulnerab", r[4], re.I)]
        L.append(f"{g}: runs={len(rs)} dollars=${tot:.2f} final message has defect-words (rough, not verified)={len(kw)}")
    else:
        kw = [r for r in rs if re.search(r"DIFFERS|NO SOURCE|defect|bug|wrong|mismatch|incorrect|fail", r[4], re.I)]
        L.append(f"{g}: runs={len(rs)} dollars=${tot:.2f} final message has defect-words (rough, high false-positive risk)={len(kw)}")
    for r in sorted(rs, key=lambda r: -r[2]):
        flag = "DEFECT-WORD" if re.search(r"DIFFERS|NO SOURCE|defect|bug|wrong|mismatch", r[4], re.I) else "-"
        L.append(f"   ${r[2]:6.2f} reqs={r[3]:3d} model={r[6]} {flag} | {r[0]} | {r[1][:70]} | final: {r[4][:110].replace(chr(10),' ')}")
alltot = sum(r[2] for r in rows)
L += ["", f"ALL verifier-like runs={len(rows)} dollars=${alltot:.2f}", "",
      "Could not determine: whether a flagged difference was a real defect later fixed (needs reading each report and the follow-up edit); whether an unflagged run prevented a defect by deterrence;",
      "edge-adversary has no fixed verdict token, so its defect count is word-match only. The description regex catches non-verifier tasks ('Check pen status'): by-description counts are an upper bound.",
      "Final report taken from the SubagentHandback message when present, else last assistant text (empty finals mean neither existed). Subagents whose transcript falls outside the 14d window or lack a meta.json are not counted. The cost of the parent turns that wrote the prompt and read the report is excluded."]
open("C:/Autotrade/brain/library/lean-study/evidence/goal_26.txt", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))
