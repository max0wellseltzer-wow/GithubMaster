import json, pathlib
S = pathlib.Path("C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/495bd2a5-905f-42ad-b9d7-834d53c135ef/scratchpad")
a = json.load(open(S / "merged.json")); b = json.load(open(S / "merged2.json"))
cards1 = {"SOUP:harvest-log-coverage-gap": "GT516", "SOUP:nightly-absence-and-overlap": "GT517", "SOUP:errata-introduced-date-gap": "GT518", "SOUP:forward-line-length-first": "GT519"}
cards2 = [("THE_METHOD.md example where all twelve", "GT520"), ("Import Loop cycle that predicted 24", "GT521"), ("'top 40' crosses", "GT522"),
          ("sphere-ruler gate counts", "GT523"), ("Reconcile COMP's", "GT523 (merged)"), ("wager.py and derrick.py", "GT524"), ("Run curate.py on a dropped card", "GT525")]
dupkw = {"Efimov": 1, "pursuit_checks": 4, "31 regimes": 2, "zeta(s*)": 5, "Phi(Phi(V))": 3, "seed-587": 7, "crosspollination_protocol": 6, "miscfiles": 8, "SEND_MANIFEST": 9}
cnt = {}
def put(d):
    k = d.split()[0] if d != "🛑 DROP" else "DROP"
    cnt[k] = cnt.get(k, 0) + 1
out = []
for pool, rows in ((1, a), (2, b)):
    for r in rows:
        k = r["key"]; name = k.split(":", 1)[1] if k.startswith("SOUP:") else r["text"].replace("|", "/").replace("\n", " ")[:100]
        if pool == 1 and k in cards1: d = "CARD " + cards1[k]
        elif pool == 1 and k.startswith("FIND:"): d = "REPORT to Max"
        elif pool == 2 and any(s in r["text"] for s in dupkw):
            n = [v for s, v in dupkw.items() if s in r["text"]][0]
            d = f"REPORT to Max (same as corpus finding {n})"
        elif pool == 2 and any(s in r["text"] for s, _ in cards2):
            d = "CARD " + [c for s, c in cards2 if s in r["text"]][0]
        elif r["score"] >= 1.5 or (pool == 1 and r["score"] >= 1.0): d = "HOLD"
        elif r["score"] >= 0.5 or any(v != "DROP" for v in r["verdicts"]): d = "LATER"
        else: d = "🛑 DROP"
        put(d)
        out.append(f"| {pool} | {k.split(':')[0]}: {name} | {r['score']:.2f} | {d} | {r['verdicts']} {r['why'][0][:110].replace('|', '/')} |")
hdr = ["# Idea backlog decisions (EVO run 3, 2026-11-02)", "",
 "Population: pool 1 = 356 (39 kept soup ideas, 308 unmined `REACTOR_REGISTER.md` rows, 9 corpus findings); pool 2 = 377 more, listed by extractors from the 16 `brain/library/memory-vein/reports/` and the id-less notes in `brain/ideas/` after Max said the first pool missed ideas. 733 rows in all. Nothing was generated or deleted.",
 "Judged blind, two passes each, Sonnet (D199), fitness = information gained per unit of compute: score = mean over passes of info/(1+cost), info and cost 0-3. Pool 2's judges were also told to rate ideas that change how something is seen above housekeeping, so its scores run higher; ranks across the pools are approximate.",
 "Decision key: CARD = top 10 of both pools, now a card in plans/PLAN.md section 46 (GT516-GT525). HOLD = scored high, not in the top 10, first in line next. LATER = worth a look but dear, thin or split between passes. 🛑 DROP = not carded and not kept (D200); the idea text stays where it is. REPORT = corpus finding (or a pool 2 row that restates one), reported to Max only, originals untouched.",
 "The first sweep's cards for MT21, RM15, the forward chain tail, the usage atlas, the colosseum and the INDEX counts were replaced by higher-scoring pool 2 ideas and are HOLD. Pool 2 rows keep each source's file in the key; the raw extractor lists are not kept in the repo.",
 "", "Counts: " + ", ".join(f"{k} {v}" for k, v in cnt.items()) + f". Total {sum(cnt.values())}.", "",
 "| Pool | Idea | Score | Decision | Reason (first judge) |", "|---|---|---|---|---|"]
pathlib.Path("C:/Autotrade/brain/ideas/2026-11-02_idea-decisions.md").write_text("\n".join(hdr + out) + "\n", encoding="utf8")
print(cnt, sum(cnt.values()))
