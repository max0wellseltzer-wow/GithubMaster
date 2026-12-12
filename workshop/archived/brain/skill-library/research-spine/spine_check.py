"""spine_check - check a signal's history against the research-spine contract (backs research-spine).

The spine's contract as an executable gate. Describe what has happened to a signal - pre-reg committed,
registered, forward predictions logged, where the ground truth came from, whether it was scored out-of-sample,
whether a human approved going live - and this reports the furthest stage it LEGITIMATELY reached plus every
contract violation (scored without registration, truth not from the store, live without a forward track
record or without a written human go-live). Pure logic, so it works for any project's promotion pipeline.

    from spine_check import check
    check({"prereg_committed": True, "registered": True, "forward_predictions": 30,
           "truth_source": "store", "scored_oos": True, "human_golive": False})
    python spine_check.py --selftest
"""
from __future__ import annotations

import sys

STAGES = ["explore", "pre-registered", "registered", "logging forward", "scored OOS", "live (human approved)"]


def check(sig: dict) -> dict:
    v = []
    pre, reg = sig.get("prereg_committed", False), sig.get("registered", False)
    n = sig.get("forward_predictions", 0)
    scored, live = sig.get("scored_oos", False), sig.get("human_golive", False)
    if reg and not pre:
        v.append("registered without a committed pre-registration")
    if n and not reg:
        v.append("predictions logged for an unregistered signal")
    if scored and not n:
        v.append("scored with no forward predictions (in-sample score passed off as OOS)")
    if scored and sig.get("truth_source") != "store":
        v.append(f"ground truth from '{sig.get('truth_source')}', not the truth store")
    if live and not scored:
        v.append("live without an out-of-sample track record")
    if sig.get("live_orders") and not live:
        v.append("live orders without a written human go-live (D22)")
    stage = 0
    for i, ok in enumerate([True, pre, pre and reg, pre and reg and n > 0,
                            pre and reg and n > 0 and scored and sig.get("truth_source") == "store",
                            pre and reg and n > 0 and scored and live]):
        if ok:
            stage = i
        else:
            break
    return {"stage": STAGES[stage], "violations": v, "clean": not v}


def _selftest() -> bool:
    ok = {}
    full = {"prereg_committed": True, "registered": True, "forward_predictions": 40,
            "truth_source": "store", "scored_oos": True, "human_golive": True}
    r = check(full)
    ok["a complete, honest chain reaches live with no violations"] = (r["clean"] and r["stage"] == STAGES[-1])
    ok["registering without a pre-reg is a violation"] = (not check({"registered": True})["clean"])
    ok["scoring with no forward predictions is caught"] = (
        any("in-sample" in x for x in check({"prereg_committed": True, "registered": True,
                                             "scored_oos": True, "truth_source": "store"})["violations"]))
    ok["truth not from the store is caught"] = (
        any("truth store" in x for x in check(dict(full, truth_source="ad-hoc"))["violations"]))
    ok["live without OOS scoring is caught"] = (
        any("track record" in x for x in check(dict(full, scored_oos=False))["violations"]))
    mid = check({"prereg_committed": True, "registered": True, "forward_predictions": 5})
    ok["a mid-pipeline signal reports its true stage"] = (mid["clean"] and mid["stage"] == "logging forward")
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
