"""Score a ledger JSON against gold.jsonl.

    python -B score.py <ledger.json> [label]

Tool verdict -> gold label: KEPT->KEPT, NO EVIDENCE->NOT-KEPT, RELEASED->RELEASED, UNCHECKABLE->UNCHECKABLE (an
abstention: counted wrong in accuracy, since the gold label is definite). A gold item the tool did not grade at all
(skipped) counts as UNCHECKABLE. Accuracy excludes gold UNCLEAR. Prints per-split accuracy, per-verdict precision and
recall, and the confusion rows.
"""
import json
import sys
from collections import Counter

sys.dont_write_bytecode = True
MAP = {"KEPT": "KEPT", "NO EVIDENCE": "NOT-KEPT", "RELEASED": "RELEASED", "UNCHECKABLE": "UNCHECKABLE"}


def load(path):
    rows = json.load(open(path, encoding="utf-8"))["rows"]
    return {(r["line"], r["promise"]): r for r in rows}


def score(path):
    by = load(path)
    gold = [json.loads(l) for l in open("gold.jsonl", encoding="utf-8")]
    items = []
    for g in gold:
        r = by.get((g["line"], g["promise"]))
        pred = MAP[r["verdict"]] if r else "UNCHECKABLE"
        items.append(dict(g, pred=pred, why=(r or {}).get("why", "not graded")))
    return items


def report(items, label=""):
    out = [f"### {label}" if label else ""]
    for split in ("train", "holdout", "all"):
        sub = [i for i in items if split == "all" or i["split"] == split]
        dec = [i for i in sub if i["gold"] != "UNCLEAR"]
        ok = sum(1 for i in dec if i["pred"] == i["gold"])
        out.append(f"- {split}: accuracy {ok}/{len(dec)} = {ok / max(1, len(dec)):.2f} (gold UNCLEAR excluded: "
                   f"{len(sub) - len(dec)})")
    dec = [i for i in items if i["gold"] != "UNCLEAR"]
    out.append("\n| verdict | predicted | correct | precision | gold n | recall |\n|---|---|---|---|---|---|")
    for v in ("KEPT", "NOT-KEPT", "RELEASED", "UNCHECKABLE"):
        pred = [i for i in items if i["pred"] == v]
        if v == "UNCHECKABLE":
            corr = sum(1 for i in pred if i["gold"] == "UNCLEAR")
            gn = sum(1 for i in items if i["gold"] == "UNCLEAR")
        else:
            corr = sum(1 for i in pred if i["gold"] == v)
            gn = sum(1 for i in dec if i["gold"] == v)
        prec = f"{corr / len(pred):.2f}" if pred else "-"
        rec = f"{corr / gn:.2f}" if gn else "-"
        tag = " (correct = gold UNCLEAR)" if v == "UNCHECKABLE" else ""
        out.append(f"| {v}{tag} | {len(pred)} | {corr} | {prec} | {gn} | {rec} |")
    out.append("\nConfusion (gold -> predicted): " + ", ".join(
        f"{g}->{p}: {n}" for (g, p), n in sorted(Counter((i['gold'], i['pred']) for i in items).items())))
    out.append("\n| id | split | line | gold | predicted | promise |\n|---|---|---|---|---|---|")
    for i in items:
        mark = "" if i["pred"] == i["gold"] or (i["gold"] == "UNCLEAR" and i["pred"] == "UNCHECKABLE") else " **x**"
        out.append(f"| {i['id']} | {i['split']} | {i['line']} | {i['gold']} | {i['pred']}{mark} | "
                   f"{i['promise'][:70].replace('|', '/')} |")
    return "\n".join(out)


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="backslashreplace")
    except Exception:
        pass
    items = score(sys.argv[1])
    if "--train-only" in sys.argv:  # tuning view: the holdout stays unseen
        items = [i for i in items if i["split"] == "train"]
    args = [a for a in sys.argv[2:] if not a.startswith("--")]
    print(report(items, args[0] if args else ""))
