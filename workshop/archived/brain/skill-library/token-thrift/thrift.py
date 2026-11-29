"""thrift - spend nothing that doesn't serve the ask (backs the token-thrift skill).

Two checks:
  review_reply(text, budget_words)  -> issues in a draft reply: no answer up front (preamble opener), over the word
                                       budget, unrequested extra work announced, stacked hedges, a sentence repeated
  triage(actions)                   -> keep / drop for planned actions; each action is
                                       {"what": str, "asked": bool, "improves_software": bool, "answers_question": bool}
                                       Max's rule (2026-10-15): no tests unless he asks or they improve the software;
                                       anything that serves none of the three is dropped.

    python thrift.py draft.md [--budget 150]
    python thrift.py --selftest
"""
from __future__ import annotations

import re
import sys

PREAMBLE = re.compile(r"^\s*(great question|good question|sure[,!]|certainly|absolutely|let me|i'll|i will|i'm going to|"
                      r"first,? (i|let)|okay,? so|so,? )", re.I)
EXTRA = re.compile(r"\b(i also (ran|tested|checked|added|built)|additionally,? i|as a bonus|while i was at it|"
                   r"for good measure|i went ahead and)\b", re.I)
HEDGE = re.compile(r"\b(might|may|could|possibly|perhaps|potentially|somewhat|arguably|it seems)\b", re.I)


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def review_reply(text: str, budget_words: int = 200) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty draft")
    if budget_words < 1:
        raise ValueError("budget_words must be >= 1")
    sents, words = _sentences(text), len(text.split())
    issues = []
    if PREAMBLE.match(sents[0]):
        issues.append(f"opens with a preamble, not the answer: {sents[0][:60]!r}")
    if words > budget_words:
        issues.append(f"{words} words, budget {budget_words}")
    issues += [f"announces unrequested extra work: {s[:70]!r}" for s in sents if EXTRA.search(s)]
    issues += [f"stacked hedges ({len(HEDGE.findall(s))}): {s[:70]!r}" for s in sents if len(HEDGE.findall(s)) >= 3]
    seen = set()
    for s in sents:
        k = re.sub(r"\W+", " ", s.lower()).strip()
        if len(k) > 30 and k in seen:
            issues.append(f"repeats itself: {s[:60]!r}")
        seen.add(k)
    return {"words": words, "issues": issues, "ok": not issues}


def triage(actions: list) -> dict:
    keep, drop = [], []
    for a in actions:
        if not isinstance(a, dict) or "what" not in a:
            raise ValueError("each action needs at least a 'what'")
        (keep if (a.get("asked") or a.get("improves_software") or a.get("answers_question")) else drop).append(a["what"])
    return {"keep": keep, "drop": drop}


def _selftest() -> bool:
    ok = {}
    tight = "No. The forward record holds one day of picks, too little to say anything.\n\nThe snapshot stopped on Oct 11."
    ok["a tight answer-first reply passes"] = review_reply(tight, 60)["ok"]
    bloat = ("Great question! Let me walk through it. I also ran 28 tests across three horizons. "
             "It might possibly perhaps be noise. " + "word " * 300)
    r = review_reply(bloat, 150)
    ok["planted bloat: preamble, budget, extra work and hedges all flagged"] = (
        len(r["issues"]) >= 4 and any("preamble" in i for i in r["issues"]) and any("extra" in i for i in r["issues"]))
    rep = "The pen is free and the sync landed cleanly. The pen is free and the sync landed cleanly."
    ok["a repeated sentence is flagged"] = any("repeats" in i for i in review_reply(rep, 100)["issues"])
    t = triage([{"what": "sync skills to repo", "asked": True},
                {"what": "fix forward-score's quadratic ledger", "improves_software": True},
                {"what": "test coin predictions at 3 horizons"}])
    ok["Max's rule: asked and improving work kept, an unasked test dropped"] = (
        t["drop"] == ["test coin predictions at 3 horizons"] and len(t["keep"]) == 2)
    ok["answering the question counts as serving the ask"] = triage([{"what": "x", "answers_question": True}])["keep"] == ["x"]
    try:
        review_reply("", 100)
        ok["planted bad input (empty draft) is rejected"] = False
    except ValueError:
        ok["planted bad input (empty draft) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    budget = int(argv[argv.index("--budget") + 1]) if "--budget" in argv else 200
    r = review_reply(open(argv[0], encoding="utf-8").read(), budget)
    print(f"{r['words']} words; " + ("OK" if r["ok"] else "\n  " + "\n  ".join(r["issues"])))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
