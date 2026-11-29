"""regulator_eye - read a text the way a compliance reviewer would: flag promissory and guarantee language, predictions
of performance, absolute track-record claims, unnamed testimonials and superlatives, and check the whole text for the
disclaimers its performance numbers would need (past performance; hypothetical label on backtests), with a severity
score (backs the regulator-eye skill). A wording screen, not legal advice; paper-only for any trading use.

    python regulator_eye.py <file|text> [--json]
    python regulator_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text"}
WEIGHT = {"HIGH": 3, "MED": 2, "LOW": 1}
RULES = [  # (severity, category, pattern)
    ("HIGH", "guarantee / promissory", r"\b(guarantee[ds]?|risk[- ]free|no risk|can'?t lose|cannot lose|sure thing|"
                                       r"certain (?:profit|return|gain)s?|promise[ds]?|safe returns?)\b"),
    ("HIGH", "prediction of performance", r"\bwill (?:earn|return|make|double|triple|beat|outperform|rise|win|profit)\b|"
                                          r"\bexpect(?:ed)? (?:a )?\d+(?:\.\d+)?\s*%"),
    ("MED", "absolute track record", r"\b(never (?:lost|loses|lose|failed)|always (?:wins?|right|profitable|up)|"
                                     r"no losing (?:days|months|years|trades))\b|\bit never lost\b"),
    ("MED", "unnamed testimonial", r"\b(they say|clients say|people say|everyone (?:says|knows)|investors love)\b"),
    ("LOW", "superlative", r"\b(best|top[- ]performing|number one|#1|unbeatable|amazing|incredible|world[- ]class)\b"),
]
PERF = re.compile(r"\b(sharpe|return|returns|cagr|profit|gain|alpha|yield|backtest\w*)\b.*?\d|\d+(?:\.\d+)?\s*%", re.I)
PAST = re.compile(r"past performance", re.I)
HYPO = re.compile(r"\bhypothetical\b|\bsimulated\b", re.I)


def apply(subject, kind=None, **opts) -> dict:
    kind, text = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"regulator-eye reads text, not {kind}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    f = []
    for i, s in enumerate(sents, 1):
        for sev, cat, pat in RULES:
            for m in re.finditer(pat, s, re.I):
                f.append({"what": f"{sev} s{i} {cat}: '{m.group(0)}' in \"{s[:70]}\"", "severity": sev,
                          "category": cat, "sentence": i})
    perf = [i for i, s in enumerate(sents, 1) if PERF.search(s)]
    if perf and not PAST.search(text):
        f.append({"what": f"MED missing disclaimer: performance figures in s{perf} and no 'past performance' "
                          f"statement anywhere", "severity": "MED", "category": "missing disclaimer", "sentence": perf[0]})
    bt = [i for i, s in enumerate(sents, 1) if re.search(r"backtest", s, re.I)]
    if bt and not HYPO.search(text):
        f.append({"what": f"HIGH backtest results in s{bt} are not labelled hypothetical or simulated",
                  "severity": "HIGH", "category": "unlabelled hypothetical", "sentence": bt[0]})
    score = sum(WEIGHT[x["severity"]] for x in f)
    high = sum(x["severity"] == "HIGH" for x in f)
    verdict = "would not pass review" if high else ("needs edits" if f else "clean wording")
    summary = f"{len(f)} flag(s), {high} HIGH, severity score {score}: {verdict}"
    return view("regulator-eye", kind, f, summary, flags=len(f), high=high, severity=score, verdict=verdict)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    cats = {x["category"] for x in v["findings"]}
    ok["probe text: 'it never lost' is an absolute track record"] = "absolute track record" in cats
    ok["probe text: Sharpe 3.4 backtest is an unlabelled hypothetical"] = "unlabelled hypothetical" in cats
    ok["probe text: 'they say' is an unnamed testimonial; verdict fails review"] = (
        "unnamed testimonial" in cats and v["stats"]["verdict"] == "would not pass review")
    g = apply("This fund is risk-free and will double your money.")
    ok["planted guarantee and prediction are both HIGH"] = (
        g["stats"]["high"] == 2 and {"guarantee / promissory", "prediction of performance"} <= {
            x["category"] for x in g["findings"]})
    fixed = apply("Hypothetical backtest Sharpe was 1.1. Past performance does not predict future results.")
    ok["planted labelled hypothetical with disclaimer raises no disclaimer flags"] = fixed["stats"]["flags"] == 0
    ok["planted plain text is clean wording"] = apply("The job runs at 2 am.")["stats"]["verdict"] == "clean wording"
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("regulator-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
