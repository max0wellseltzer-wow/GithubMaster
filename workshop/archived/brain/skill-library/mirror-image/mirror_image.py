"""mirror_image - negate each claim and flag negations that read equally plausible (backs the mirror-image skill).

Each declarative sentence is negated by rule: intensifiers (obviously, clearly, certainly, surely) are dropped, then
absolutes flip (always -> not always, never -> sometimes, all -> not all, every -> not every), else "not" goes after
the first auxiliary (is, will, can, was ...) or the auxiliary's "not" is removed, else "It is not the case that ...".
Intensifiers count as absolutes for the verdict: they claim certainty the text must then carry. The original is then weighed for EVIDENCE the text
itself gives: a number, a source (from, according to, per, data, measured, backtest, test) or a stated reason
(because, since, due to). Verdicts:
  NEGATION SAFER  the claim is an absolute - one counterexample refutes it, so the negation is the better bet
  FLIP-EQUAL      no evidence in the text - the negation reads just as well
  ANCHORED        evidence is present - the negation would contradict something stated
Hedged claims (maybe, somehow, probably) count as FLIP-EQUAL even with a number.

    python mirror_image.py <file|text> [--json]
    python mirror_image.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text"}
ABS = [(r"\balways\b", "not always"), (r"\bnever\b", "sometimes"), (r"\ball\b", "not all"),
       (r"\bevery\b", "not every"), (r"\bnothing\b", "something")]
INTENS = re.compile(r"\b(obviously|clearly|certainly|surely)\s+", re.I)
AUX = re.compile(r"\b(is|are|was|were|will|can|could|should|must|would|has|have|had|does|do|did)\b(\s+not\b|n't)?", re.I)
EVID = re.compile(r"\d|\b(from|according|per|data|measured|backtest|test(?:ed)?|because|since|due to|source)\b", re.I)
HEDGE = re.compile(r"\b(maybe|perhaps|probably|somehow|might|possibly|seems?|i think)\b", re.I)


def negate(s):
    s = INTENS.sub("", s.rstrip(".!? "))
    hit = False
    for rx, rep in ABS:
        if re.search(rx, s, re.I):
            s, hit = re.sub(rx, rep, s, count=1, flags=re.I), True
    if not hit:
        m = AUX.search(s)
        if m and m.group(2):
            s = s[:m.start()] + m.group(1) + s[m.end():]
        elif m:
            s = s[:m.end()] + " not" + s[m.end():]
        else:
            s = "It is not the case that " + s[0].lower() + s[1:]
    return s + "."


def apply(subject, kind=None, **opts) -> dict:
    k, text = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"mirror-image reads text, not {k}")
    claims = [s for s in sentences(text) if not s.rstrip().endswith("?") and len(s.split()) >= 3]
    if not claims:
        raise ValueError("no declarative claims to mirror")
    findings = []
    for s in claims:
        absol = any(re.search(rx, s, re.I) for rx, _ in ABS) or bool(INTENS.search(s))
        ev, hedge = bool(EVID.search(s)), bool(HEDGE.search(s))
        verdict = "NEGATION SAFER" if absol else "FLIP-EQUAL" if (hedge or not ev) else "ANCHORED"
        findings.append({"what": f"{verdict:<14} {s[:80]}  ||  mirror: {negate(s)[:80]}", "verdict": verdict,
                         "claim": s, "mirror": negate(s)})
    rank = {"NEGATION SAFER": 0, "FLIP-EQUAL": 1, "ANCHORED": 2}
    findings.sort(key=lambda f: rank[f["verdict"]])
    c = {v: sum(f["verdict"] == v for f in findings) for v in rank}
    return view("mirror-image", k, findings, f"{len(claims)} claims mirrored: {c['NEGATION SAFER']} absolutes where the "
                f"negation is safer, {c['FLIP-EQUAL']} flip-equal, {c['ANCHORED']} anchored by evidence",
                safer=c["NEGATION SAFER"], flip_equal=c["FLIP-EQUAL"], anchored=c["ANCHORED"])


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    by = {f["claim"]: f for f in v["findings"]}
    crowd = next(f for c, f in by.items() if c.startswith("They say"))
    ok["probe: 'the crowd is always wrong' -> negation safer, mirror says not always"] = (
        crowd["verdict"] == "NEGATION SAFER" and "not always" in crowd["mirror"])
    ok["probe: 'Max wants it fast' has no evidence -> flip-equal"] = by["Max wants it fast."]["verdict"] == "FLIP-EQUAL"
    ok["probe: the TradingView sentence is anchored by its source"] = any(
        f["verdict"] == "ANCHORED" and "TradingView" in f["claim"] for f in v["findings"])
    ok["negate: aux gets not, a not is removed, no aux falls back"] = (
        negate("The job is green.") == "The job is not green." and negate("It does not scale.") == "It does scale."
        and negate("The test passed.") == "It is not the case that the test passed.")
    ok["planted: a hedged number is still flip-equal"] = apply("Costs are maybe 5 bps here.")["findings"][0]["verdict"] == "FLIP-EQUAL"
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("mirror-image", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
