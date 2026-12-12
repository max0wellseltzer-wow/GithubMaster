"""play_spec - validate and rank playbook entries against the fixed play spec (backs playbook-from-results).

Every play in a playbook should carry the same six parts so plays are comparable and executable: an edge
thesis, an evidence tier (EXPLORE / forward-scored / live), data & access including a cost, concrete steps, a
falsification, and effort/dependencies. This validates each play (naming what's missing), flags the classic
honesty slip - an EXPLORE-tier play described as "proven"/"confirmed" - and ranks valid plays by
(edge x tradability) / (cost + effort) when those numbers are given.

    from play_spec import validate, rank
    validate(play)            # -> {valid, missing, problems}
    rank(plays)               # valid plays, best first
    python play_spec.py --selftest
"""
from __future__ import annotations

import sys

REQUIRED = ["title", "thesis", "evidence", "data", "cost", "steps", "falsify", "effort"]
TIERS = {"EXPLORE", "forward-scored", "live"}
OVERCLAIM = ("proven", "confirmed", "guaranteed", "certain", "works")


def validate(play: dict) -> dict:
    missing = [k for k in REQUIRED if not play.get(k)]
    problems = []
    tier = play.get("evidence")
    if tier and tier not in TIERS:
        problems.append(f"evidence tier '{tier}' not one of {sorted(TIERS)}")
    if tier == "EXPLORE":
        text = (str(play.get("thesis", "")) + " " + str(play.get("title", ""))).lower()
        hits = [w for w in OVERCLAIM if w in text]
        if hits:
            problems.append(f"EXPLORE play described as {hits} - an EXPLORE lead is not proven")
    return {"valid": not missing and not problems, "missing": missing, "problems": problems}


def score(play: dict) -> float:
    edge, trad = play.get("edge", 0), play.get("tradability", 0)
    denom = (play.get("cost_num", 0) or 0) + (play.get("effort_num", 0) or 0)
    return (edge * trad) / denom if denom else edge * trad


def rank(plays) -> list:
    good = [p for p in plays if validate(p)["valid"]]
    return sorted(good, key=lambda p: -score(p))


def _selftest() -> bool:
    ok = {}
    base = {"title": "Cross-venue divergence", "thesis": "same event priced differently", "evidence": "EXPLORE",
            "data": "gamma + manifold APIs", "cost": "$0", "steps": "1) harvest 2) gate 3) score",
            "falsify": "gross < spread over 60 days", "effort": "2 days",
            "edge": 3, "tradability": 2, "cost_num": 1, "effort_num": 2}
    ok["a complete play validates"] = validate(base)["valid"]
    nofals = dict(base, falsify="")
    ok["a play with no falsification is rejected and named"] = (validate(nofals)["missing"] == ["falsify"])
    ok["an unknown evidence tier is rejected"] = (not validate(dict(base, evidence="vibes"))["valid"])
    over = dict(base, thesis="proven edge in divergence")
    ok["an EXPLORE play claiming 'proven' is flagged"] = (not validate(over)["valid"])
    ok["a forward-scored play may say 'confirmed'"] = (validate(dict(over, evidence="forward-scored"))["valid"])
    cheap = dict(base, title="cheap", edge=3, tradability=2, cost_num=0, effort_num=1)
    pricey = dict(base, title="pricey", edge=3, tradability=2, cost_num=5, effort_num=5)
    ok["ranking puts the cheap high-signal play first"] = ([p["title"] for p in rank([pricey, cheap, nofals])]
                                                           == ["cheap", "pricey"])
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
