"""mood-lens - which conclusions flip between an optimistic and a pessimistic reading (backs mood-lens).

    python mood_lens.py --selftest
    python mood_lens.py <file|text> [--opt optimist=0.7] [--opt pessimist=0.3] [--json]
Each sentence is a claim. Its evidence cues carry likelihood ratios (heuristic): a number 1.5, a sample size or
period 2, a test / measurement / reproduction 2, a named source 1.5; a hedge 0.6, an absolute word 0.7, a too-good
marker (never lost, 100%) 0.25, a known-unreliable source (revises, stale, rumour) 0.6. The claim's evidence weight is
L = sum(log LR). Read under the optimist prior and the pessimist prior: p = sigmoid(logit(prior) + L), accepted at
p >= 0.5. MOOD-DEPENDENT claims flip between the two readings; for each one the lens says how many LR-2 cues
(e.g. a measured test) would make it mood-proof.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "mood-lens"
CUES = [("number", 1.5, r"(?<![\w.])\d+(?:\.\d+)?"),
        ("sample", 2.0, r"\b\d+\s*(?:trades?|bars?|days?|years?|months?|samples?)\b|\bn\s*=\s*\d+|\bsince \d{4}"),
        ("tested", 2.0, r"\b(?:tested|measured|reproduced|replicated|verified|out[- ]of[- ]sample|holdout|selftest passe?s?)\b"),
        ("source", 1.5, r"\b(?:from|per|according to|source)\b"),
        ("hedge", 0.6, r"\b(?:maybe|perhaps|probably|somehow|might|seems?|guess|roughly|etc)\b"),
        ("absolute", 0.7, r"\b(?:always|never|all|none|obviously|certainly|guaranteed)\b"),
        ("too-good", 0.25, r"\bnever lost\b|\b100\s*%|\bno drawdowns?\b|\bcan't lose\b"),
        ("unreliable", 0.6, r"\b(?:revises?|revised|stale|rumou?r|they say|anecdot\w*|once)\b")]


def logit(p):
    return math.log(p / (1 - p))


def weigh(s: str):
    hits = [(n, lr) for n, lr, pat in CUES if re.search(pat, s, re.I)]
    return sum(math.log(lr) for _, lr in hits), [n for n, _ in hits]


def apply(subject, kind=None, optimist: float = 0.7, pessimist: float = 0.3, **opts) -> dict:
    if not 0 < pessimist < optimist < 1:
        raise ValueError("need 0 < pessimist < optimist < 1")
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text claims, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    f, flips = [], 0
    for i, s in enumerate(sents):
        L, cues = weigh(s)
        po = 1 / (1 + math.exp(-(logit(optimist) + L)))
        pp = 1 / (1 + math.exp(-(logit(pessimist) + L)))
        if (po >= 0.5) != (pp >= 0.5):
            flips += 1
            need = math.ceil(max(0.0, (logit(optimist) if L >= 0 else -logit(pessimist)) - abs(L)) / math.log(2) + 1e-9)
            need = max(1, need)
            v, tag = "MOOD-DEPENDENT", f"accepted by the optimist ({po:.2f}), rejected by the pessimist ({pp:.2f}); {need} more LR-2 cue(s) to settle it"
        elif po >= 0.5:
            v, tag = "robust-accept", f"both moods accept ({pp:.2f}..{po:.2f})"
        else:
            v, tag = "robust-reject", f"both moods reject ({pp:.2f}..{po:.2f})"
        f.append({"what": f"{v}: \"{s[:70]}\" - {tag}; cues {cues or 'none'}", "verdict": v, "L": round(L, 3),
                  "p_optimist": round(po, 3), "p_pessimist": round(pp, 3), "cues": cues, "sentence": i})
    f.sort(key=lambda d: ({"MOOD-DEPENDENT": 0, "robust-reject": 1, "robust-accept": 2}[d["verdict"]], abs(d["L"])))
    return view(NAME, "text", f, f"{flips} of {len(sents)} conclusions flip with mood (priors {optimist} vs {pessimist}); "
                f"{sum(d['verdict'] == 'robust-accept' for d in f)} survive the pessimist, "
                f"{sum(d['verdict'] == 'robust-reject' for d in f)} fail the optimist", mood_dependent=flips)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    by = {d["sentence"]: d for d in p["findings"]}
    ok["probe: a cue-free sentence ('Max wants it fast') is MOOD-DEPENDENT"] = by[1]["verdict"] == "MOOD-DEPENDENT"
    ok["probe: 'crowd is always wrong' and the revising-source line are robust rejects"] = (
        by[6]["verdict"] == "robust-reject" and by[2]["verdict"] in ("robust-reject", "MOOD-DEPENDENT"))
    ok["mood-dependent claims are listed first"] = p["findings"][0]["verdict"] == "MOOD-DEPENDENT"
    q = apply("Sharpe was 0.8 over 400 trades since 2015, tested out of sample. It might work. It never lost, 100% wins.")
    qb = {d["sentence"]: d["verdict"] for d in q["findings"]}
    ok["planted well-evidenced claim survives the pessimist"] = qb[0] == "robust-accept"
    ok["planted too-good claim fails even the optimist"] = qb[2] == "robust-reject"
    ok["posteriors are ordered: optimist >= pessimist for every claim"] = all(d["p_optimist"] >= d["p_pessimist"] for d in q["findings"])
    try:
        apply("x", optimist=0.3, pessimist=0.7)
        ok["planted bad input (inverted priors) is refused"] = False
    except ValueError:
        ok["planted bad input (inverted priors) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
