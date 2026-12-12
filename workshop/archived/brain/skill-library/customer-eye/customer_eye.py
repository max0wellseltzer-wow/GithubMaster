"""customer_eye - read a text from the customer's chair: sort each sentence into a feature claim (what the thing is or
has), a user outcome (what changes for the person: time, money, risk, effort) or context, report the feature to
outcome ratio, and list the features no outcome sentence ever pays off - the missing 'so what?' (backs the
customer-eye skill). Marker words are a heuristic.

    python customer_eye.py <file|text> [--json]
    python customer_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text"}
OUTCOME = re.compile(r"\b(you|your|users?|customers?|clients?|save[sd]?|saving|earn\w*|avoid\w*|fewer|less time|"
                     r"less risk|easier|without|helps?|so you|so that|get[s]?|lets?|frees?|no longer|instead of|"
                     r"minutes|hours|money|cheaper|safer|sleep)\b", re.I)
FEATURE = re.compile(r"\b(uses?|built|builds|supports?|implements?|runs?|has|have|includes?|features?|data|cache|"
                     r"version|algorithm|screener|backtest\w*|model|api|engine|sharpe|pipeline|module|launch\w*|"
                     r"new|bps|job|tradingview|bars?|stack|powered)\b", re.I)


def apply(subject, kind=None, **opts) -> dict:
    kind, text = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"customer-eye reads text, not {kind}")
    sents = sentences(text)
    if not sents:
        raise ValueError("empty text")
    rows = []
    for i, s in enumerate(sents, 1):
        o, fe = len(OUTCOME.findall(s)), len(FEATURE.findall(s))
        label = "outcome" if o and o >= fe else "feature" if fe else "context"
        rows.append((i, s, label, {w for w in words(s) if w not in STOP and len(w) > 3}))
    outcome_words = set().union(*[r[3] for r in rows if r[2] == "outcome"]) if any(r[2] == "outcome" for r in rows) else set()
    f = []
    for i, s, label, cw in rows:
        orphan = label == "feature" and not (cw & outcome_words)
        f.append({"what": f"s{i} {label.upper()}{' - no so-what anywhere' if orphan else ''}: {s[:80]}", "sentence": i,
                  "label": label, "orphan": orphan})
    nf = sum(r[2] == "feature" for r in rows)
    no = sum(r[2] == "outcome" for r in rows)
    orphans = sum(x["orphan"] for x in f)
    ratio = f"{nf}:{no}"
    summary = (f"features to outcomes {ratio}; {orphans} feature claim(s) never tied to what the reader gets"
               + ("; the text never says what changes for the reader" if no == 0 else ""))
    return view("customer-eye", kind, f, summary, features=nf, outcomes=no, orphan_features=orphans, ratio=ratio)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: the launch sentence is a FEATURE claim"] = v["findings"][0]["label"] == "feature"
    ok["probe text: no sentence says what the reader gets (0 outcomes)"] = v["stats"]["outcomes"] == 0
    ok["probe text: every feature is an orphan"] = v["stats"]["orphan_features"] == v["stats"]["features"] > 0
    pitch = apply("The screener uses a nightly cache. It saves you two hours a day on the screener. "
                  "The engine is built on an API.")
    ok["planted pitch: one outcome, and the screener feature is paid off"] = (
        pitch["stats"]["outcomes"] == 1 and not pitch["findings"][0]["orphan"])
    ok["planted pitch: the API engine feature stays an orphan"] = pitch["findings"][2]["orphan"]
    ok["planted pure context sentence is context"] = apply("It rained on Tuesday.")["findings"][0]["label"] == "context"
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("customer-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
