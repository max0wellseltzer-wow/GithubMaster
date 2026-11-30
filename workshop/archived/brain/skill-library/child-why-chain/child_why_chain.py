"""child_why_chain - ask 'why?' like a five-year-old, five times, and answer only from the text itself: start at the
central claim, take its because-clause (or the sentence whose main clause best matches it) as the answer, ask why of
that, and stop when an answer is circular (it restates an earlier link), the text gives no further reason, or five
whys are reached (backs the child-why-chain skill). Clause matching is word overlap, a heuristic.

    python child_why_chain.py <file|text> [--opt claim=SENTENCE_NO] [--json]
    python child_why_chain.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text"}
CAUSE = re.compile(r"\b(?:because|since|due to|as a result of|given that)\b", re.I)


def content(s: str) -> set:
    return {w for w in words(s) if w not in STOP and len(w) > 2}


def split_cause(s: str):
    """(main clause, reason clause or None)."""
    m = CAUSE.search(s)
    return (s[:m.start()].strip(" ,"), s[m.end():].strip(" .!?")) if m else (s.strip(" .!?"), None)


def overlap(a: set, b: set) -> float:
    return len(a & b) / max(1, min(len(a), len(b)))


def apply(subject, kind=None, claim=None, depth=5, **opts) -> dict:
    kind, text = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"child-why-chain reads text, not {kind}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    if claim is not None:
        c = int(claim) - 1
        if not 0 <= c < len(sents):
            raise ValueError(f"claim {claim} outside 1..{len(sents)}")
    else:
        causal = [i for i, s in enumerate(sents) if CAUSE.search(s)]
        c = max(causal, key=lambda i: (len(content(sents[i])), -i)) if causal else 0
    chain, used = [split_cause(sents[c])[0]], {c}
    pending = split_cause(sents[c])[1]
    stop = "five whys reached"
    f = [{"what": f"CLAIM s{c + 1}: {chain[0]}", "depth": 0}]
    for d in range(1, int(depth) + 1):
        if pending is None:          # look for a sentence whose main clause restates the current link
            cur = content(chain[-1])
            cands = [(overlap(cur, content(split_cause(s)[0])), i) for i, s in enumerate(sents) if i not in used]
            best = max(cands, default=(0, None))
            if best[0] < 0.5 or best[1] is None:
                stop = f"UNSUPPORTED at why #{d}: the text gives no reason for '{chain[-1][:60]}'"
                break
            used.add(best[1])
            pending = split_cause(sents[best[1]])[1]
            if pending is None:
                stop = f"UNSUPPORTED at why #{d}: s{best[1] + 1} restates it without a reason"
                break
        ans = pending
        pending = None
        if any(overlap(content(ans), content(prev)) >= 0.6 for prev in chain):
            f.append({"what": f"WHY #{d}? because {ans}  <- CIRCULAR, restates an earlier link", "depth": d})
            stop = f"CIRCULAR at why #{d}"
            break
        chain.append(ans)
        f.append({"what": f"WHY #{d}? because {ans}", "depth": d})
    reached = len(chain) - 1
    summary = f"the claim's reasoning goes {reached} why(s) deep; stopped: {stop}"
    return view("child-why-chain", kind, f, summary, depth=reached, stop=stop.split(" at ")[0].split(":")[0],
                claim=c + 1)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: central claim is s1 (the launch because Sharpe)"] = v["stats"]["claim"] == 1
    ok["probe text: one why deep, then UNSUPPORTED"] = v["stats"]["depth"] == 1 and v["stats"]["stop"] == "UNSUPPORTED"
    circ = apply("We trust the model because the model is reliable. The model is reliable because we trust the model.")
    ok["planted circular pair stops CIRCULAR"] = circ["stats"]["stop"] == "CIRCULAR"
    deep = apply("We cut risk because volatility rose. Volatility rose because rates jumped. Rates jumped because "
                 "inflation surprised. Inflation surprised because energy spiked. Energy spiked because supply fell. "
                 "Supply fell because a pipeline broke.")
    ok["planted six-link chain stops at five whys"] = deep["stats"]["depth"] == 5 and deep["stats"]["stop"] == "five whys reached"
    ok["split_cause separates the reason"] = split_cause("Ship it because tests pass.") == ("Ship it", "tests pass")
    ok["claim option picks the sentence"] = apply(PROBES["text"], claim=5)["stats"]["claim"] == 5
    refused = []
    for bad, kw in ((PROBES["series"], {}), (PROBES["text"], {"claim": 99})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (a series, claim 99) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("child-why-chain", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
