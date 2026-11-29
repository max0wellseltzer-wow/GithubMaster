"""E29 (PREREG Amendment 9): DEV @1 / @3 / recall in the top 40, card-ranked vs today's fused ranking. The card ranking
reorders the same fused candidate list (top 120) by card score (task cards written blind: taskcards/dev_taskcards.json).
Also reported: a cards-only ranking over the whole library (fused order only as the tie-break), to see what meaning
alone finds. Writes results_e29.json."""
import importlib.util
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
LIB = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", LIB / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
m.apply_dials(m.load_dials()[0])


def rows(p):
    return [ln.split("\t") for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#") and "\t" in ln]


held = rows(LIB / "skill-finder" / "probes_heldout.tsv")
DEV = [(p, {x.strip() for x in ok.split(",")}) for p, ok in rows(LIB / "skill-finder" / "probes_real.tsv") + held[0::2]]
del held
tasks = json.loads((HERE.parent / "taskcards" / "dev_taskcards.json").read_text(encoding="utf-8"))
assert len(tasks) == len(DEV) == 49
cards = m.load_cards()
L = m.Library(LIB)
L.cache_dir = Path.home() / ".claude" / "skill-maestro-state"
L.duets = {}
res = {"fused": [0, 0, 0], "cards_rerank": [0, 0, 0], "cards_only": [0, 0, 0]}
detail = []
for (p, good), tc in zip(DEV, tasks):
    fused = [r["name"] for r in L.fused(p)]
    rer = m.card_rank(fused, tc, cards)
    allnames = fused + sorted(n for n in cards if n not in set(fused))
    only = m.card_rank(allnames, tc, cards)
    for k, lst in (("fused", fused), ("cards_rerank", rer), ("cards_only", only)):
        res[k][0] += bool(lst[:1] and lst[0] in good)
        res[k][1] += bool(good & set(lst[:3]))
        res[k][2] += bool(good & set(lst[:40]))
    detail.append({"id": tc["id"], "task": tc, "good": sorted(good), "fused3": fused[:3], "cards3": rer[:3],
                   "good_cards": {g: (cards.get(g) or {}).get("questions") for g in good}})
f, c = res["fused"], res["cards_rerank"]
verdict = "REPLACE" if c[1] >= f[1] and c[0] >= f[0] else "SHOW_BESIDE"
for k, v in res.items():
    print(f"{k:<13} @1 {v[0]}/49  @3 {v[1]}/49  top40 {v[2]}/49")
print("E29", verdict, "(cards may replace the ranking only if @1 and @3 are both at least the fused ranking's)")
agree = sum(bool(set(d["task"]["questions"]) & set(q for qs in d["good_cards"].values() if qs for q in qs)) for d in detail)
print(f"question agreement: the blind task card shares a question with a labelled skill's card on {agree}/49 prompts")
(HERE / "results_e29.json").write_text(json.dumps({"verdict": verdict, "results": res, "question_agreement": agree,
                                                   "detail": detail}, indent=1), encoding="utf-8")
