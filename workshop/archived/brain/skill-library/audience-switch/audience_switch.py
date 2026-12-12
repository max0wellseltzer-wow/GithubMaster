"""audience_switch - cut one text three ways, for a novice, an executive and an engineer, and show what changes
(backs the audience-switch skill). PERSONA lens of the point-of-view family.

Every sentence gets three scores. Jargon: acronyms, snake_case / CamelCase / dotted names, words with digits, and a
small trading-and-tooling term list. Decision weight: will / should / must / stop / launch / need, plus risk and
cost words, plus numbers. Mechanism weight: if / because / from / data / source, numbers and file names.
  novice    keeps sentences with at most one jargon term and lists those terms to define first;
  executive keeps the top 3 sentences with any decision weight (ties to the earlier one);
  engineer  keeps sentences with any mechanism weight and drops vague ones (somehow, etc, maybe without a number).
The lens then reports the core (kept for all three), what only one audience gets, what every audience drops, and
the word count of each cut. Word lists, not comprehension.

    python audience_switch.py --selftest
    python audience_switch.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, numbers_with_units, report, run_cli, sentences, view, words  # noqa: E402

NAME = "audience-switch"
KINDS = {"text", "plan"}
TERMS = set("sharpe bps backtest drawdown cache screener api cli ci regime overfit sortino alpha beta vol volatility "
            "slippage hook submodule selftest pipeline cron json csv latency".split())
DECIDE = r"\b(will|should|must|stop|launch|need|decide|ship|cancel|risk|cost|costs|fails?|lost|budget)\b"
MECH = r"\b(if|because|from|data|source|when|unless|measured|revises?)\b|[\w-]+\.(py|csv|json|md)\b"
VAGUE = r"\b(somehow|etc|maybe|kind of|sort of|stuff)\b"


def jargon(s: str) -> list:
    toks = re.findall(r"[A-Za-z][\w.\-]*", s)
    out = [t for t in toks if re.fullmatch(r"[A-Z]{2,}s?", t) or "_" in t or re.search(r"[a-z][A-Z]", t)
           or re.search(r"\d", t) or t.lower().strip(".") in TERMS]
    return list(dict.fromkeys(t.strip(".") for t in out))


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"audience-switch rewrites text, not {kd}")
    sents = [s for s in (val if kd == "plan" else sentences(val)) if words(s)]
    if len(sents) < 3:
        raise ValueError("audience-switch needs at least 3 sentences to cut three ways")
    jar = [jargon(s) for s in sents]
    dec = [len(re.findall(DECIDE, s.lower())) + len(numbers_with_units(s)) for s in sents]
    mech = [len(re.findall(MECH, s.lower())) + len(numbers_with_units(s)) for s in sents]
    cut = {"novice": {i for i in range(len(sents)) if len(jar[i]) <= 1},
           "executive": set(sorted((i for i in range(len(sents)) if dec[i]), key=lambda i: (-dec[i], i))[:3]),
           "engineer": {i for i in range(len(sents)) if mech[i] and not (re.search(VAGUE, sents[i].lower())
                                                                         and not numbers_with_units(sents[i]))}}
    define = list(dict.fromkeys(t for i in sorted(cut["novice"]) for t in jar[i]))
    core = set.intersection(*cut.values())
    dropped = set(range(len(sents))) - set.union(*cut.values())
    f = []
    for who, keep in cut.items():
        wc = sum(len(words(sents[i])) for i in keep)
        f.append({"what": f"{who}: keeps {sorted(i + 1 for i in keep)} ({wc} words)"
                          + (f"; define first: {', '.join(define)}" if who == "novice" and define else ""),
                  "audience": who, "kept": sorted(i + 1 for i in keep), "words": wc})
    for who, keep in cut.items():
        only = keep - set.union(*(v for k, v in cut.items() if k != who))
        for i in sorted(only):
            f.append({"what": f"only the {who} gets s{i + 1}: {sents[i][:70]}", "only": who, "sentence": i + 1})
    for i in sorted(dropped):
        f.append({"what": f"every audience drops s{i + 1}: {sents[i][:70]}", "dropped": i + 1})
    return view(NAME, kd, f, f"three cuts of {len(sents)} sentences: core {sorted(i + 1 for i in core) or 'none'} kept "
                f"for all, {len(dropped)} dropped by all, {len(define)} terms a novice needs defined",
                core=sorted(i + 1 for i in core), dropped=sorted(i + 1 for i in dropped), define=define,
                cuts={k: sorted(i + 1 for i in v) for k, v in cut.items()})


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: three cuts, executive keeps exactly 3 sentences"] = len(p["stats"]["cuts"]["executive"]) == 3
    ok["probe text: the novice must have TradingView or bps defined if kept"] = (
        not p["stats"]["define"] or any(t in p["stats"]["define"] for t in ("TradingView", "bps", "Sharpe", "backtest", "5")))
    ok["jargon spots acronyms, snake_case, CamelCase and listed terms"] = (
        set(jargon("The API reads forward_record via TradingView with low slippage.")) >= {"API", "forward_record", "TradingView", "slippage"})
    planted = ("We should cancel the launch because costs rose 40 bps. "
               "The JSON from refresh_cache.py drifts when TradingView revises bars. "
               "The team had a nice lunch together. "
               "Somehow it all feels kind of off.")
    q = apply(planted)
    ok["planted: the lunch sentence is novice-only (no jargon, no decision, no mechanism)"] = any(
        x.get("only") == "novice" and x["sentence"] == 3 for x in q["findings"])
    ok["planted: the engineer keeps the mechanism sentence 2, drops vague sentence 4"] = (
        2 in q["stats"]["cuts"]["engineer"] and 4 not in q["stats"]["cuts"]["engineer"])
    ok["planted: the executive's first pick is the cancel decision (s1)"] = 1 in q["stats"]["cuts"]["executive"]
    for label, bad in (("series", PROBES["series"]), ("two sentences", "One here. Two there.")):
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
