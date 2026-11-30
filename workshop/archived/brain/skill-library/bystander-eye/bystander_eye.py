"""bystander-eye - find the affected parties a plan never names (backs the bystander-eye skill).

A checklist of parties that plans in this workspace commonly touch. For each party the lens records two things:
NAMED (the plan mentions it) and TOUCHED (some step's verb or object implies it is affected - pushing to main
touches other sessions and CI, downloading touches the data vendor's terms, a rebuild touches the machine and the
nightly chain). Touched-but-unnamed parties are the bystanders. Named-but-untouched are listed too (said, not
reached). Heuristic keyword triggers.

    python bystander_eye.py plan.md
    python bystander_eye.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences  # noqa: E402

KINDS = {"plan", "text"}
# party: (words that NAME it, words in a step that TOUCH it)
PARTIES = {
    "operator (Max)": (r"\bmax\b|operator|owner|on-call|me\b", r"tell|report|ask|approve|decide|pay|money|live"),
    "other sessions / concurrent writers": (r"session|pen|claude|concurrent|writer|cloud",
                                            r"main|push|land|merge|commit|branch|rebase|shared|repo"),
    "downstream jobs / consumers": (r"nightly|scheduler|cron|task|downstream|consumer|pipeline|chain",
                                    r"cache|schema|rename|format|column|rebuild|output|file|delete|move"),
    "CI / checks": (r"\bci\b|check_all|tests?\b|selftest|github actions", r"main|push|land|merge|change|commit"),
    "data vendor / terms": (r"vendor|provider|terms|tradingview|alpaca|yahoo|api|feed",
                            r"download|fetch|pull|scrape|bars|quotes|harvest|poll"),
    "machine resources (RAM, disk, CPU)": (r"ram|memory|disk|cpu|machine|space",
                                          r"rebuild|download|run|backtest|train|cache|full suite|all"),
    "future maintainers / docs": (r"docs?\b|readme|handoff|notes|future|maintainer|ledger",
                                  r"change|rename|delete|land|refactor|new|replace|rule"),
    "counterparties / market": (r"counterparty|broker|exchange|market maker|venue",
                                r"trade|order|buy|sell|position|execute|live"),
    "readers of the result": (r"reader|audience|team|user|customer|people",
                              r"tell|publish|post|share|send|result|report|score"),
}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"bystander-eye reads {sorted(KINDS)}, not {kind}")
    steps = list(value) if kind == "plan" else sentences(value)
    steps = [s for s in steps if s.strip()]
    if not steps:
        raise ValueError("empty plan")
    whole = " ".join(steps).lower()
    findings, unnamed, named_only = [], 0, 0
    for party, (name_rx, touch_rx) in PARTIES.items():
        named = re.search(name_rx, whole, re.I) is not None
        touch = [(i + 1, re.search(touch_rx, s, re.I)[0]) for i, s in enumerate(steps) if re.search(touch_rx, s, re.I)]
        if touch and not named:
            unnamed += 1
            where = ", ".join(f"step {i} '{w}'" for i, w in touch[:3])
            findings.append({"what": f"UNNAMED BYSTANDER {party}: touched by {where}", "party": party,
                             "status": "unnamed", "steps": [i for i, _ in touch]})
        elif named and not touch:
            named_only += 1
            findings.append({"what": f"named, never reached: {party}", "party": party, "status": "named-only"})
        elif named:
            findings.append({"what": f"named and touched: {party} (steps {', '.join(str(i) for i, _ in touch[:4])})",
                             "party": party, "status": "covered"})
    findings.sort(key=lambda f: {"unnamed": 0, "named-only": 1, "covered": 2}[f["status"]])
    covered = sum(f["status"] == "covered" for f in findings)
    summary = (f"{unnamed} affected part(ies) the plan never names; {covered} named and touched; "
               f"{named_only} named but never reached; checklist of {len(PARTIES)}")
    return view("bystander-eye", kind, findings, summary, unnamed=unnamed, covered=covered, named_only=named_only)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["plan"])
    st = {f["party"]: f["status"] for f in v["findings"]}
    ok["probe plan: landing on main leaves other sessions unnamed"] = st.get("other sessions / concurrent writers") == "unnamed"
    ok["probe plan: downloading bars leaves the data vendor unnamed"] = st.get("data vendor / terms") == "unnamed"
    ok["probe plan: Max is named and touched (tell Max)"] = st.get("operator (Max)") == "covered"
    p = apply(["claim the pen from the other session", "push the branch to main", "wait for CI to pass"])
    pst = {f["party"]: f["status"] for f in p["findings"]}
    ok["planted: a plan that names sessions and CI covers them"] = (
        pst.get("other sessions / concurrent writers") == "covered" and pst.get("CI / checks") == "covered")
    q = apply(["place a live order with the broker"])
    ok["planted: live order names broker but leaves Max unnamed"] = (
        {f["party"]: f["status"] for f in q["findings"]}.get("operator (Max)") == "unnamed")
    ok["unnamed sorts first"] = v["findings"][0]["status"] == "unnamed"
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("bystander-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
