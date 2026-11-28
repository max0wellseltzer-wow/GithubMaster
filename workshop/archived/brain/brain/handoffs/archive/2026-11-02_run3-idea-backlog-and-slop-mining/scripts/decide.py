import json, pathlib
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
rows = json.load(open(S / "merged.json"))
cards = {"SOUP:harvest-log-coverage-gap": "GT516", "SOUP:nightly-absence-and-overlap": "GT517", "SOUP:errata-introduced-date-gap": "GT518",
         "SOUP:forward-line-length-first": "GT519", "REG:MT21": "GT520", "REG:RM15": "GT521", "SOUP:chain-tail-link-check": "GT522",
         "SOUP:usage-atlas-open-question-map": "GT523", "SOUP:colosseum-created-and-solved": "GT524", "SOUP:plan-index-count-check": "GT525"}
out = ["# Idea backlog decisions (EVO run 3, 2026-11-02)", "",
       "Population: 39 kept soup ideas, 308 unmined `REACTOR_REGISTER.md` rows, 9 corpus findings (356). Nothing was generated or deleted.",
       "Judged blind, two passes, Sonnet (D199), fitness = information gained per unit of compute: score = mean over passes of info/(1+cost), info and cost 0-3.",
       "Pass 1 groups with bulk reasons were judged again; the judges saw only the idea text. Judge reasons below are the first pass's wording.",
       "Decision key: CARD = top 10, now a card in plans/PLAN.md section 46. HOLD = scored 1.0 or more, not in the top 10, first in line next. LATER = worth a look but dear, thin or split between passes. 🛑 DROP = not carded and not kept (D200); the idea text stays where it is. REPORT = corpus finding, reported to Max only, originals untouched.",
       "", "| # | Idea | Score | Decision | Reason |", "|---|---|---|---|---|"]
cnt = {}
for n, r in enumerate(rows, 1):
    k = r["key"]
    if k in cards:
        d = "CARD " + cards[k]
    elif k.startswith("FIND:"):
        d = "REPORT to Max"
    elif r["score"] >= 1.0:
        d = "HOLD"
    elif r["score"] >= 0.4 or any(v != "DROP" for v in r["verdicts"]):
        d = "LATER"
    else:
        d = "🛑 DROP"
    cnt[d.split()[0] if d != "🛑 DROP" else "DROP"] = cnt.get(d.split()[0] if d != "🛑 DROP" else "DROP", 0) + 1
    name = r["text"].replace("|", "/").replace("\n", " ")
    name = k.split(":", 1)[1] if k.startswith("SOUP:") else name[:90]
    out.append(f"| {n} | {k.split(':')[0]}: {name} | {r['score']:.2f} | {d} | {r['verdicts']} {r['why'][0][:110].replace('|', '/')} |")
out.insert(8, "Counts: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Total {len(rows)}.")
(pathlib.Path("C:/Autotrade/brain/ideas/2026-11-02_idea-decisions.md")).write_text("\n".join(out) + "\n", encoding="utf8")
print(cnt, len(rows))
