"""jury_of_twelve - twelve template jurors vote on every claim sentence (backs the jury-of-twelve skill). PERSONA +
PLURAL lens of the point-of-view family.

Each claim sentence is reduced to seven evidence features: number, source, hedge, absolute, cause, vague, specific
(8+ content words). Each juror is a fixed weight vector over those features plus a temperament bias; a juror votes
ACCEPT when its weighted score is above zero, and its reason is the feature that moved its score most. The verdict
follows a 10-of-12 majority rule: 10+ accept = accepted, 10+ reject = rejected, anything else = HUNG (the split is
reported). Heuristic word lists, not semantics.

    python jury_of_twelve.py --selftest
    python jury_of_twelve.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, numbers_with_units, report, run_cli, sentences, view, words  # noqa: E402

NAME = "jury-of-twelve"
KINDS = {"text", "plan"}
CUES = {"source": r"\b(from|data|measured|log|logs|test|tests|source|according|per|file|run|receipt|sample|out-of-sample)\b|[\w-]+\.(py|csv|json|md)",
        "hedge": r"\b(maybe|might|perhaps|probably|could|seems?|likely|roughly|about|around)\b",
        "absolute": r"\b(always|never|obviously|clearly|certainly|guaranteed|everyone|nobody|all|none|surely)\b",
        "cause": r"\b(because|since|due to|therefore|thus|so that|caused?)\b",
        "vague": r"\b(etc|somehow|things|stuff|something|whatever|they say)\b"}
FEATS = ("number", "source", "hedge", "absolute", "cause", "vague", "specific")
#           name            number source hedge absolute cause vague specific  bias
JURORS = [("empiricist",     (2, 2, 0, -1, 0, -1, 1), -1.0), ("skeptic",       (1, 1, 0, -3, -1, -2, 0), -1.0),
          ("statistician",   (3, 1, 1, -2, -1, -1, 0), -1.5), ("lawyer",        (0, 3, 0, -1, 0, -2, 1), -1.0),
          ("engineer",       (1, 1, 0, -1, 1, -2, 1), -0.5), ("historian",     (0, 2, 0, -1, 1, -1, 0), -0.5),
          ("risk officer",   (1, 1, 1, -2, 0, -1, 0), -0.5), ("trader",        (2, 0, 0, 0, 1, -1, 0), -0.5),
          ("optimist",       (1, 0, 0, 0, 1, -1, 0), 1.0), ("pessimist",     (1, 1, 0, -1, 0, -1, 0), -2.0),
          ("plain reader",   (0, 0, -1, 0, 1, -1, 1), 0.5), ("pragmatist",    (1, 1, 0, -1, 0, -2, 1), 0.0)]


def featurize(s: str) -> dict:
    low = s.lower()
    f = {k: int(bool(re.search(p, low))) for k, p in CUES.items()}
    f["number"] = int(bool(numbers_with_units(s)))
    f["specific"] = int(sum(w not in STOP for w in words(s)) >= 8)
    return f


def deliberate(s: str) -> dict:
    f = featurize(s)
    votes = []
    for name, w, bias in JURORS:
        parts = {k: wk * f[k] for k, wk in zip(FEATS, w)}
        score = bias + sum(parts.values())
        sign = 1 if score > 0 else -1                     # the reason is what pushed the vote the way it went
        top = max(parts, key=lambda k: sign * parts[k])
        reason = (("has " if sign > 0 else "") + top) if sign * parts[top] > 0 else "temperament"
        votes.append((name, score > 0, reason))
    a = sum(v for _, v, _ in votes)
    verdict = "accepted" if a >= 10 else "rejected" if a <= 2 else "hung"
    return {"features": f, "votes": votes, "accept": a, "verdict": verdict}


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"jury-of-twelve hears claims in text or plans, not {kd}")
    claims = [s for s in (val if kd == "plan" else sentences(val)) if len(words(s)) >= 3]
    if not claims:
        raise ValueError("no claim of 3+ words to put before the jury")
    out, counts = [], {"accepted": 0, "rejected": 0, "hung": 0}
    for i, s in enumerate(claims):
        d = deliberate(s)
        counts[d["verdict"]] += 1
        dissent = [f"{n} ({r})" for n, v, r in d["votes"] if v != (d["accept"] >= 6)][:3]
        out.append({"what": f"{d['verdict'].upper()} {d['accept']}-{12 - d['accept']}: {s[:70]}"
                            + (f" | dissent: {'; '.join(dissent)}" if dissent else ""),
                    "claim": i + 1, "verdict": d["verdict"], "accept": d["accept"]})
    return view(NAME, kd, out, f"{len(claims)} claims before twelve jurors: {counts['accepted']} accepted, "
                f"{counts['rejected']} rejected, {counts['hung']} hung", **counts)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: every claim gets a 12-vote verdict"] = (
        all(0 <= x["accept"] <= 12 for x in p["findings"]) and sum(p["stats"].values()) == len(p["findings"]))
    strong = "Sharpe was 1.2 measured on 400 out-of-sample trades from the screener log in forward_record.csv."
    weak = "It obviously always works, somehow, etc."
    ok["planted strong claim (number, source, specific) is accepted"] = deliberate(strong)["verdict"] == "accepted"
    ok["planted weak claim (absolute, vague, no number) is rejected"] = deliberate(weak)["verdict"] == "rejected"
    mid = "The trend filter probably helps because volatility clusters in most markets we trade."
    ok["planted mixed claim (hedge, cause, no number) hangs the jury"] = deliberate(mid)["verdict"] == "hung"
    ok["features: 'obviously' is absolute, '5 bps' is a number"] = (
        featurize("We will obviously launch.")["absolute"] == 1 and featurize("Costs are 5 bps.")["number"] == 1)
    ok["the optimist and pessimist disagree on a bare claim"] = (
        dict((n, v) for n, v, _ in deliberate("The new screener ships next week.")["votes"]) ["optimist"] is True
        and dict((n, v) for n, v, _ in deliberate("The new screener ships next week.")["votes"])["pessimist"] is False)
    for label, bad in (("series", PROBES["series"]), ("no claim", "Ok. Go.")):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
