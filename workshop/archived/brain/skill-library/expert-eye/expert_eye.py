"""expert_eye - read a text from the seat of a sharp domain expert and flag each hand-wave they would stop on: hedges,
intensifiers that replace evidence, comparisons with no number, performance stats with no sample or out-of-sample
context, absolutes, appeals to an unnamed crowd and single-cause 'because' leaps - each with the question the expert
would ask, plus a hand-wave density per sentence (backs the expert-eye skill). Word lists are a heuristic.

    python expert_eye.py <file|text> [--json]
    python expert_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text"}
RULES = [  # (label, pattern, needs_no_number, challenge)
    ("hedge", r"\b(maybe|somehow|probably|roughly|seems?|perhaps|kind of|sort of|etc|arguably|likely)\b", False,
     "how sure, and on what evidence?"),
    ("intensifier", r"\b(obviously|clearly|simply|of course|certainly|definitely|undoubtedly|trivially)\b", False,
     "if it is obvious, show the evidence instead"),
    ("vague comparison", r"\b(better|worse|faster|slower|small|large|big|fast|slow|cheap|expensive|more|less|"
                         r"significant\w*|huge|tiny)\b", True, "by how much, measured against what?"),
    ("absolute", r"\b(never|always|all|none|guarantee\w*|impossible|every)\b", False,
     "one counterexample breaks it - over what sample?"),
    ("unnamed authority", r"\b(they say|everyone knows|experts|people say|it is known|studies show)\b", False,
     "who exactly, and where is the source?"),
]
STAT = re.compile(r"\b(sharpe|sortino|return|cagr|accuracy|win rate|hit rate|alpha|edge|r2|auc)\b", re.I)
SAMPLE = re.compile(r"\b(n\s*=|trades|days|years|months|samples|out[- ]of[- ]sample|holdout|oos|after costs|t-stat|"
                    r"p\s*[<=])", re.I)


def apply(subject, kind=None, **opts) -> dict:
    kind, text = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"expert-eye reads text, not {kind}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    f = []
    for i, s in enumerate(sents, 1):
        has_num = bool(re.search(r"\d", s))
        for label, pat, needs_no_num, q in RULES:
            for m in re.finditer(pat, s, re.I):
                if needs_no_num and has_num and label == "vague comparison":
                    continue
                f.append({"what": f"s{i} {label} '{m.group(0)}' -> expert asks: {q}", "type": label, "sentence": i})
        if STAT.search(s) and has_num and not SAMPLE.search(s):
            f.append({"what": f"s{i} stat without sample: '{STAT.search(s).group(0)}' with a number but no sample size, "
                              f"period or out-of-sample marker -> expert asks: over how many trades, which years, after "
                              f"costs, in or out of sample?", "type": "stat without sample", "sentence": i})
        if re.search(r"\bbecause\b", s, re.I) and len(re.findall(r"\b(and|also|plus)\b", s.split("because", 1)[-1])) <= 1:
            f.append({"what": f"s{i} single-cause leap: the decision rests on one 'because' -> expert asks: is that "
                              f"reason sufficient on its own?", "type": "causal leap", "sentence": i})
    by = {}
    for x in f:
        by[x["type"]] = by.get(x["type"], 0) + 1
    worst = max(range(1, len(sents) + 1), key=lambda k: sum(x["sentence"] == k for x in f)) if f else None
    summary = (f"{len(f)} hand-wave(s) over {len(sents)} sentences ({len(f) / len(sents):.2f} per sentence); "
               + (f"worst s{worst}: {sents[worst - 1][:60]}" if worst else "nothing an expert would stop on"))
    return view("expert-eye", kind, f, summary, flags=len(f), density=round(len(f) / len(sents), 3), by_type=by)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    types = {x["type"] for x in v["findings"]}
    ok["probe text: hedge, intensifier, absolute and unnamed authority all found"] = {
        "hedge", "intensifier", "absolute", "unnamed authority"} <= types
    ok["probe text: 'Sharpe was 3.4' is a stat without sample"] = any(
        x["type"] == "stat without sample" and x["sentence"] == 1 for x in v["findings"])
    ok["probe text: the worst sentence is s1 (launch because Sharpe)"] = "s1:" in v["summary"]
    good = apply("Sharpe 1.1 over 2,400 trades out-of-sample, after costs, 2015-2024.")
    ok["planted stat with sample context is not flagged"] = not any(x["type"] == "stat without sample"
                                                                   for x in good["findings"])
    ok["planted 'faster' without a number is vague, '30% faster' is not"] = (
        any(x["type"] == "vague comparison" for x in apply("It is faster.")["findings"])
        and not any(x["type"] == "vague comparison" for x in apply("It is 30% faster.")["findings"]))
    clean = apply("The job ran 412 times in 2025 and failed 3 times.")
    ok["planted plain measured sentence has zero hand-waves"] = clean["stats"]["flags"] == 0
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("expert-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
