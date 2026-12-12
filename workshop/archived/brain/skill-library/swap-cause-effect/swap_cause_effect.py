"""swap_cause_effect - find cause and effect pairs in a text, write each reversed and grade the reversal by tense
order and measurability (backs the swap-cause-effect skill). MUTATE lens of the point-of-view family.

Connectives: because, since, due to, as a result of, so, therefore, thus, which means, leads to, causes, drives,
if ... then. Grades:
  time-locked     the cause is past and the effect is future: the reverse arrow would run backwards in time
  selection-risk  a measured cause (a number) justifies a decision: the decision may have picked the measurement
  converse        an if-rule: the reverse is the converse, which does not follow
  open            nothing in the text fixes the direction: check timing or run an experiment
Heuristic clause splitting, English only.

    python swap_cause_effect.py --selftest
    python swap_cause_effect.py <note.md|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "swap-cause-effect"
KINDS = {"text"}
BACK = re.compile(r"^(?P<e>.+?),?\s+\b(?P<k>because of|because|since|due to|as a result of)\b\s+(?P<c>.+)$", re.I)
FWD = re.compile(r"^(?P<c>.+?),?\s+\b(?P<k>so that|so|therefore|thus|hence|which means|leads? to|led to|causes?|caused|drives?|drove)\b\s+(?P<e>.+)$", re.I)
COND = re.compile(r"^\s*if\s+(?P<c>.+?),\s*(?:then\s+)?(?P<e>.+)$", re.I)
PAST = re.compile(r"\b(was|were|had|did|\w{3,}ed|came|lost|won|ran|rose|fell|grew)\b", re.I)
FUT = re.compile(r"\b(will|shall|going to|next|tomorrow|plan to|would)\b", re.I)
DECIDE = re.compile(r"\b(launch|ship|hire|buy|sell|stop|switch|keep|drop|choose|pick|go|adopt|deploy)\w*\b", re.I)


def grade(c: str, e: str, k: str) -> tuple:
    if k.lower() == "if":
        return "converse", "the reverse is the converse of the rule; it does not follow from it"
    if PAST.search(c) and FUT.search(e) and not FUT.search(c):
        tail = " (and the measurement may have been picked for it)" if re.search(r"\d", c) and DECIDE.search(e) else ""
        return "time-locked", "the cause is past and the effect is future; reversed, time runs backwards" + tail
    if re.search(r"\d", c) and DECIDE.search(e):
        return "selection-risk", "a measured cause justifies a decision: wanting the decision may have chosen the measurement"
    return "open", "nothing in the text fixes the direction; check which came first"


def apply(subject, kind=None, **opts) -> dict:
    kd, text = load_subject(subject, kind)
    if kd in ("series", "items", "table"):
        raise ValueError(f"swap-cause-effect reads text, not {kd}")
    kd, text = load_subject(subject, "text")
    pairs = []
    for s in sentences(text):
        body = s.rstrip(".!? ")
        for rx in (COND, BACK, FWD):
            m = rx.match(body)
            if m:
                k = "if" if rx is COND else m.group("k")
                pairs.append((m.group("c").strip(" ,"), m.group("e").strip(" ,"), k, s))
                break
    f, tally = [], {}
    for c, e, k, s in pairs:
        g, why = grade(c, e, k)
        tally[g] = tally.get(g, 0) + 1
        f.append({"what": f"[{g}] '{c[:60]}' -> '{e[:60]}'; reversed: '{e[:60]}' -> '{c[:60]}'. {why}",
                  "cause": c, "effect": e, "grade": g, "connective": k.lower()})
    open_n = tally.get("open", 0) + tally.get("selection-risk", 0)
    return view(NAME, kd, f, f"{len(pairs)} causal claims; {open_n} could plausibly run the other way "
                f"({', '.join(f'{g} {n}' for g, n in sorted(tally.items())) or 'none'})", pairs=len(pairs), **tally)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    g = {x["connective"]: x["grade"] for x in p["findings"]}
    ok["probe text: the launch-because-Sharpe claim is found"] = g.get("because") == "time-locked"
    ok["probe text: the if-rule is graded converse"] = g.get("if") == "converse"
    q = apply("Sales rose because ads increased. We hire analysts because revenue grew 20%. "
              "Volatility drives spreads wider.")
    gq = [x["grade"] for x in q["findings"]]
    ok["planted: both-past ads story is open"] = gq[0] == "open"
    ok["planted: number justifies a hire = selection-risk"] = gq[1] == "selection-risk"
    ok["planted: forward connective 'drives' splits cause and effect"] = (
        q["findings"][2]["cause"] == "Volatility" and q["findings"][2]["effect"] == "spreads wider")
    ok["a text with no connective has zero pairs"] = apply("The job ran at nine.")["stats"]["pairs"] == 0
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
