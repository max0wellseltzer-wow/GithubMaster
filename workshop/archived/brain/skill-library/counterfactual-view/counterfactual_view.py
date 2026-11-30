"""counterfactual-view - what if the cause had not happened? (backs counterfactual-view).

    python counterfactual_view.py --selftest
    python counterfactual_view.py <file|text> [--json]
Each causal claim (A because B, because B A, B so A, B therefore A, B caused/led to A, A due to B, if B then A) is
split into cause and effect. A compound cause ('X and Y') becomes one counterfactual per conjunct, so the lens asks
which part was necessary. Rival causes are the other causes the same text names for an effect sharing a content
word. Witness sentences carry at least half the effect's words but not all of the cause's words - the text's own hint
that the effect can happen anyway.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "counterfactual-view"
FWD = r"\b(?:because of|because|due to|thanks to|owing to|since|as a result of)\b"            # effect FWD cause
REV = r",?\s*\b(?:so|therefore|thus|hence|which means|caused|led to|leads to|results? in|resulted in|made)\b"  # cause REV effect


def _c(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip(" ,.;!?")


def causal(s: str):
    """(cause, effect, connector) or None."""
    m = re.match(r"\s*(?:because|since|as)\s+([^,]+),\s*(.+)", s, re.I) or None
    if m:
        return _c(m.group(1)), _c(m.group(2)), "because"
    m = re.match(r"\s*(?:if|when)\s+([^,]+),\s*(?:then\s+)?(.+)", s, re.I)
    if m:
        return _c(m.group(1)), _c(m.group(2)), "if"
    m = re.search(FWD, s, re.I)
    if m and m.start() > 3:
        return _c(s[m.end():]), _c(s[:m.start()]), m.group(0).lower()
    m = re.search(REV, s, re.I)
    if m and m.start() > 3:
        return _c(s[:m.start()]), _c(s[m.end():]), m.group(0).strip(" ,").lower()
    return None


def content(s: str) -> set:
    return {w.rstrip("s") for w in words(s) if w not in STOP and len(w) > 3}


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        text = ". ".join(text)
    elif k != "text":
        raise ValueError(f"{NAME} reads text, not {k}")
    sents = sentences(text)
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    claims = [(i, *c) for i, s in enumerate(sents) if (c := causal(s)) and c[0] and c[1]]
    f = []
    for i, cause, effect, con in claims:
        parts = [p for p in re.split(r"\s+and\s+", cause) if p] if " and " in cause else [cause]
        ec, cc = content(effect), content(cause)
        rivals = [c2 for j, c2, e2, _ in claims if j != i and content(e2) & ec]
        cc = cc - ec
        witness = [j for j, s in enumerate(sents) if j != i and len(ec & content(s)) >= max(1, len(ec) // 2)
                   and cc and not cc <= content(s)]
        for p in parts:
            f.append({"what": f"s{i} if NOT ({p}) - would '{effect[:60]}' still happen?", "sentence": i,
                      "cause": p, "effect": effect, "connector": con, "compound": len(parts) > 1})
        if rivals or witness:
            f.append({"what": f"s{i} rival causes named {rivals[:3]}; effect words appear without the cause in s{witness[:4]}",
                      "sentence": i, "rivals": rivals, "witness": witness})
    n_cf = sum(1 for d in f if "cause" in d)
    comp = sorted({d["sentence"] for d in f if d.get("compound")})
    return view(NAME, "text", f, f"{len(claims)} causal claims in {len(sents)} sentences -> {n_cf} counterfactual pairs; "
                f"compound causes in s{comp}", causal_sentences=[c[0] for c in claims], compound=comp)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    s0 = [d for d in p["findings"] if d.get("sentence") == 0 and "cause" in d]
    ok["probe: the 'because' cause of the launch is split into its two conjuncts"] = (
        len(s0) == 2 and "Sharpe was 3.4" in s0[0]["cause"] and "never lost" in s0[1]["cause"]
        and "launch" in s0[0]["effect"])
    ok["probe: the 'If the nightly job fails again, we stop' conditional is a causal pair"] = any(
        d.get("connector") == "if" and d["effect"] == "we stop" for d in p["findings"])
    q = apply("The fill rate dropped because the feed lagged. The fill rate dropped due to wider spreads. "
              "Last month the fill rate was low while the feed was fine.")
    r0 = next(d for d in q["findings"] if d.get("sentence") == 0 and "rivals" in d)
    ok["planted rival cause (wider spreads) is named for the same effect"] = any("spreads" in x for x in r0["rivals"])
    ok["planted witness: fill rate low while feed fine is found for s0"] = 2 in r0["witness"]
    ok["reverse connector: 'X, so Y' puts X as cause"] = causal("The cache was cold, so the run took 40 min")[0] == "The cache was cold"
    ok["a sentence with no causal connector yields nothing"] = apply("Prices rose on Monday.")["findings"] == []
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
