"""unobservables - list the claims or questions no available data source can answer (backs unobservables).

    python unobservables.py --selftest
    python unobservables.py <file|text|plan> [--opt fields=close,volume,sharpe] [--json]
Each sentence (or plan step) is tested against five classes no dataset can settle: FUTURE (will, going to, next
week, forecast), MIND (wants, thinks, intends, why did), COUNTERFACTUAL (would have, had we, what if, otherwise),
UNIVERSAL (always, never, everyone, nobody) and PRIVATE (they say, insiders, competitors, the crowd). Sentences with
none are observable in principle; with --opt fields they are also checked for a matching data field.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "unobservables"
CLASSES = {
    "FUTURE": r"\b(?:will|shall|going to|next (?:week|month|quarter|year)|tomorrow|forecast|predict\w*|in the future)\b",
    "MIND": r"\b(?:wants?|wanted|thinks?|thought|believes?|feels?|intends?|intended|motive\w*|prefers?|hopes?|fears?|why did)\b",
    "COUNTERFACTUAL": r"\b(?:would have|could have|should have|had we|if we had|if only|what if|otherwise)\b",
    "UNIVERSAL": r"\b(?:always|never|everyone|everybody|nobody|no one|every time|all the time)\b",
    "PRIVATE": r"\b(?:they say|insiders?|competitors?'?|other traders|the crowd|behind the scenes|off the record)\b",
}
WHY = {"FUTURE": "has not happened yet - only a forward record can score it later",
       "MIND": "an intention or belief - no feed records it, ask the person",
       "COUNTERFACTUAL": "the path not taken - never observed, only modelled",
       "UNIVERSAL": "a claim over all cases - data can refute it, never confirm it",
       "PRIVATE": "information held by others - not in any source you can read"}


def apply(subject, kind=None, fields=None, **opts) -> dict:
    k, v = load_subject(subject, kind)
    if k == "text":
        units = sentences(v)
    elif k == "plan":
        units = list(v)
    else:
        raise ValueError(f"unobservables reads text or a plan, not {k}")
    if not units:
        raise ValueError("unobservables needs at least one sentence")
    fl = {x.strip().lower() for x in str(fields).split(",") if x.strip()} if fields else set()
    f, hits, obs, uncovered = [], {}, 0, 0
    for u in units:
        low = u.lower()
        cls = [c for c, pat in CLASSES.items() if re.search(pat, low)]
        if cls:
            for c in cls:
                hits[c] = hits.get(c, 0) + 1
            f.append({"what": f"UNOBSERVABLE [{'+'.join(cls)}] '{u[:90]}' - {WHY[cls[0]]}", "classes": cls})
        else:
            obs += 1
            if fl and not (set(words(u)) & fl):
                uncovered += 1
                f.append({"what": f"observable in principle, but no listed field covers '{u[:90]}'", "classes": ["NO-FIELD"]})
    f.sort(key=lambda r: -len(r["classes"]))
    n_un = len(units) - obs
    summ = (f"{n_un} of {len(units)} unanswerable by any data source ("
            + ", ".join(f"{c.lower()} {n}" for c, n in sorted(hits.items(), key=lambda kv: -kv[1])) + ")" if n_un
            else f"all {len(units)} observable in principle") + (f"; {uncovered} observable but outside your fields" if fl else "")
    return view(NAME, k, f, summ, unobservable=n_un, observable=obs, uncovered=uncovered, classes=hits)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: launch (future+never), 'Max wants' (mind) and 'crowd is always wrong' are unobservable"] = (
        p["stats"]["unobservable"] == 3 and p["stats"]["classes"].get("MIND") == 1 and p["stats"]["classes"].get("UNIVERSAL") == 2)
    ok["probe text: the TradingView and costs sentences stay observable"] = p["stats"]["observable"] == 4
    plan = ["measure the fill rate in October", "what if we had used limit orders", "why did the other desk sell"]
    v = apply(plan)
    ok["planted plan: counterfactual and mind questions flagged, the measurement is not"] = (
        v["stats"]["unobservable"] == 2 and v["stats"]["classes"] == {"COUNTERFACTUAL": 1, "MIND": 1})
    ok["fields coverage: 'fill rate' needs a 'fill' field"] = apply(plan, fields="close,volume")["stats"]["uncovered"] == 1 \
        and apply(plan, fields="fill,rate")["stats"]["uncovered"] == 0
    ok["insiders are PRIVATE"] = apply("Insiders sold the stock before the drop.")["stats"]["classes"] == {"PRIVATE": 1}
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
