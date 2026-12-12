"""concede - answer criticism one point at a time, without over-correcting (backs the promise-ledger skill).

From Max's Controlled Fire protocol (sec. 10): "When conceding under criticism, check each concession separately.
Over-correction that surrenders sound work alongside flawed work is itself an error and must be caught."
Retractions are append-only and visible.

    from concede import audit
    audit(criticisms={"c1": "...", "c2": "..."},
          verdicts={"c1": {"verdict": "accept", "evidence": "rerun shows ...", "fix": "commit abc"},
                    "c2": {"verdict": "reject", "evidence": "selftest output ..."}},
          retracted=["the HAC result"], reply_text="...")
    # -> {ok, issues[], counts}
    python concede.py --selftest
"""
from __future__ import annotations

import re
import sys

BLANKET = re.compile(r"\b(you'?re (?:right|correct) about (?:everything|all of (?:it|this|these))|"
                     r"i agree with (?:everything|all of (?:it|this|these))|all of (?:that|this) was wrong|"
                     r"i(?:'ll| will) (?:redo|throw out|scrap) (?:everything|all of it))\b", re.I)
VERDICTS = {"accept", "reject", "partial"}


def audit(criticisms: dict, verdicts: dict, retracted=(), reply_text: str = "") -> dict:
    if not criticisms:
        raise ValueError("no criticisms to answer")
    issues = []
    for cid in criticisms:
        v = verdicts.get(cid)
        if v is None:
            issues.append(f"{cid}: no verdict of its own")
            continue
        if v.get("verdict") not in VERDICTS:
            issues.append(f"{cid}: verdict must be one of {sorted(VERDICTS)}")
            continue
        if not str(v.get("evidence", "")).strip():
            issues.append(f"{cid}: {v['verdict']} with no evidence (a run, a file, a quote)")
        if v["verdict"] in ("accept", "partial") and not str(v.get("fix", "")).strip():
            issues.append(f"{cid}: accepted but no fix or retraction is named")
    criticised = " ".join(criticisms.values()).lower()
    for item in retracted:
        if not (set(re.findall(r"[a-z]{4,}", item.lower())) & set(re.findall(r"[a-z]{4,}", criticised))):
            issues.append(f"over-correction: retracting {item!r}, which no criticism touched")
    if BLANKET.search(reply_text or ""):
        issues.append(f"blanket concession: {BLANKET.search(reply_text).group(0)!r} - judge each point")
    counts = {k: sum(1 for v in verdicts.values() if v.get("verdict") == k) for k in sorted(VERDICTS)}
    return {"ok": not issues, "issues": issues, "counts": counts}


def _selftest() -> bool:
    ok = {}
    crit = {"c1": "why so many wasteful tests on coin prediction?", "c2": "the forward report took too long"}
    good = audit(crit, {"c1": {"verdict": "accept", "evidence": "28 tests on 1 day of data", "fix": "memory rule saved"},
                        "c2": {"verdict": "partial", "evidence": "run took 9 min", "fix": "skip placebo by default"}})
    ok["each criticism judged on its own with evidence and a fix -> ok"] = good["ok"]
    over = audit(crit, {"c1": {"verdict": "accept", "evidence": "28 tests", "fix": "rule"},
                        "c2": {"verdict": "reject", "evidence": "timed at 9 min"}},
                 retracted=["the binance outcome prices download"])
    ok["planted over-correction: retracting work no criticism touched is caught"] = any(
        "over-correction" in i for i in over["issues"])
    blanket = audit(crit, {"c1": {"verdict": "accept", "evidence": "x", "fix": "y"},
                           "c2": {"verdict": "accept", "evidence": "x", "fix": "y"}},
                    reply_text="You're right about everything, I'll redo everything.")
    ok["a blanket concession is flagged"] = any("blanket" in i for i in blanket["issues"])
    miss = audit(crit, {"c1": {"verdict": "reject", "evidence": ""}})
    ok["a criticism with no verdict, and a reject with no evidence, are named"] = (
        any("c2: no verdict" in i for i in miss["issues"]) and any("c1: reject with no evidence" in i for i in miss["issues"]))
    ok["accepting without naming a fix is flagged"] = any(
        "no fix" in i for i in audit({"c1": "x"}, {"c1": {"verdict": "accept", "evidence": "e"}})["issues"])
    try:
        audit({}, {})
        ok["planted bad input (no criticisms) is rejected"] = False
    except ValueError:
        ok["planted bad input (no criticisms) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
