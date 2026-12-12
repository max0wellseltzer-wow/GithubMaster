"""Train-only tuning: run the new ledger under variants (patched module constants) and score the TRAIN split."""
import importlib.util
import json
import re
import sys

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("pl", "../promise-ledger/promise_ledger.py")
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)
import score  # noqa: E402

CUTS = {
    "orig": pl.CLAUSE_CUT,
    "no-dash-paren": re.compile(r"\s(?:because|so that|so|rather than|since|which|while|as soon as)\s", re.I),
    "no-paren": re.compile(r"\s(?:because|so that|so|rather than|since|which|while|as soon as)\s|\s[—–]\s|\s-\s", re.I),
}
for name in sys.argv[1:] or list(CUTS):
    cut, rest = name.split("@") if "@" in name else (name, "5")
    turns, k = (rest.split("k") + ["3"])[:2]
    pl.CLAUSE_CUT = CUTS[cut]
    rep = pl.ledger("frozen.jsonl", turns=int(turns), same_turn_calls=int(k))
    out = f"tune/v_{cut}_{turns}_{k}.json"
    json.dump(rep, open(out, "w", encoding="utf-8"))
    items = [i for i in score.score(out) if i["split"] == "train"]
    dec = [i for i in items if i["gold"] != "UNCLEAR"]
    ok = sum(i["pred"] == i["gold"] for i in dec)
    bad = [i["id"] for i in items if i["pred"] != i["gold"] and not (i["gold"] == "UNCLEAR" and i["pred"] == "UNCHECKABLE")]
    print(f"{name}: train {ok}/{len(dec)}  counts {rep['counts']}  wrong {bad}")
