"""gate_eval - score a candidate generator alone vs generator + precision gate on hand labels (backs
candidate-then-gate).

The candidate-then-gate discipline in numbers: given the TRUE pairs (hand labels), the generator's candidate
pairs, and which candidates the gate CONFIRMED, report precision / recall / F1 for the generator alone and
for generator+gate, and flag any recall the gate cost you (a true pair the gate wrongly rejected). A good gate
raises precision with zero recall loss. Pairs are any hashable items (tuples, ids). Inside the Autotrade repo,
experiments/entity_resolver.py + resolution_criteria.py are the in-repo generator and gate.

    from gate_eval import evaluate
    evaluate(true_pairs, candidates, confirmed)   # -> {generator: {...}, gated: {...}, recall_lost: [...]}
    python gate_eval.py --selftest
"""
from __future__ import annotations

import sys


def _prf(pred: set, truth: set) -> dict:
    tp = len(pred & truth)
    fp = len(pred - truth)
    fn = len(truth - pred)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(precision, 4),
            "recall": round(recall, 4), "f1": round(f1, 4)}


def evaluate(true_pairs, candidates, confirmed) -> dict:
    truth, cand, conf = set(true_pairs), set(candidates), set(confirmed)
    if not conf <= cand:
        raise ValueError("the gate can only confirm pairs the generator proposed")
    lost = sorted(map(str, (cand & truth) - conf))
    return {"generator": _prf(cand, truth), "gated": _prf(conf, truth),
            "recall_lost": lost, "gate_ok": not lost}


def _selftest() -> bool:
    ok = {}
    truth = {("p1", "m1"), ("p2", "m2"), ("p3", "m3")}
    cand = {("p1", "m1"), ("p2", "m2"), ("p9", "m8"), ("p7", "m6")}      # 2 true, 2 look-alikes; misses p3
    good_gate = {("p1", "m1"), ("p2", "m2")}                            # rejects both look-alikes
    r = evaluate(truth, cand, good_gate)
    ok["generator alone has precision 0.5"] = (r["generator"]["precision"] == 0.5)
    ok["the gate lifts precision to 1.0"] = (r["gated"]["precision"] == 1.0)
    ok["a good gate loses no recall"] = (r["gate_ok"] and r["gated"]["recall"] == r["generator"]["recall"])
    bad_gate = {("p1", "m1")}                                           # wrongly rejects a true pair
    rb = evaluate(truth, cand, bad_gate)
    ok["a gate that rejects a true pair is flagged (recall lost)"] = (not rb["gate_ok"] and len(rb["recall_lost"]) == 1)
    illegal = False
    try:
        evaluate(truth, cand, {("pX", "mX")})
    except ValueError:
        illegal = True
    ok["the gate cannot confirm a pair the generator never proposed"] = illegal
    ok["recall reflects pairs the generator missed (2/3)"] = (r["generator"]["recall"] == round(2 / 3, 4))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
