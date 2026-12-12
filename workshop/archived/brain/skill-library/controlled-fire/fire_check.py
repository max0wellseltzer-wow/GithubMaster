"""fire_check - hold a derivation, report or answer to Max's CONTROLLED FIRE protocol (v2.1) (backs the controlled-fire skill).

Source (read-only): C:\\SLOPOG\\filesformerging\\Mathphysicsprotocallsinprogress\\ProtocolsforclaudeWORK\\
CONTROLLED_FIRE_Physics_Mathematics_Generative_Mode_v2.1.md. What a text can be checked for mechanically:

  header        "Controlled objects:" and "Single gate:" declared (sec. 12)
  grades        claim lines carry S0 / S1 / S2 / S3; S1 and S2 end with a residual-uncertainty sentence
                ("can still shift by at most ...") or they are really S3 (sec. 2)
  soft gaps     "essentially", "to a good approximation", "in the relevant regime", "by analogy", "schematic" (sec. 10, 0.7)
  order         every "Claim:" has its "Counter-example:" BEFORE it (sec. 6, counter-example-first)
  ending        closes with a closed result, FIXED POINT REACHED, or "Next gate:" / an open estimate (sec. 0.6, 10)
  trace         with evidence text, every number must appear in it - numbers-pass is the engine (sec. 0.3 Trace-or-Discard)
Plus termination(changes) -> FIXED POINT REACHED / NOT REACHED (sec. 9) and next_gate_prompt(...) -> the recursive
prompt that attacks exactly the remaining obstruction (sec. 0.6, Series C).

    from fire_check import check, termination, next_gate_prompt
    check(text, evidence=[run_output])
    python fire_check.py answer.md [--evidence run.txt]
    python fire_check.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "numbers-pass" / "scripts"))
from numbers_check import check as numbers_untraced  # noqa: E402

SOFT = re.compile(r"\b(essentially|to a good approximation|in the relevant regime|by analogy|schematic(?:ally)?|"
                  r"roughly speaking|more or less)\b", re.I)
GRADE = re.compile(r"\b(S[0-3])\b")
RESIDUAL = re.compile(r"can still shift by at most", re.I)
CLAIM_LINE = re.compile(r"^\s*(?:[-*]\s*)?(?:claim|result|theorem|finding)\s*[:\-]", re.I)
COUNTER_LINE = re.compile(r"^\s*(?:[-*]\s*)?counter-?example\s*[:\-]", re.I)
ENDING = re.compile(r"(closed result|FIXED POINT REACHED|next gate\s*:|open estimate|remaining obstruction)", re.I)
LABELS = {"CORRECTION", "ADDITION", "CLARIFICATION", "COSMETIC"}


def check(text: str, evidence=None, min_digits: int = 2) -> dict:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("nothing to check")
    issues = []
    if not re.search(r"controlled objects\s*:", text, re.I):
        issues.append("no 'Controlled objects:' declared (sec. 12)")
    if not re.search(r"single gate\s*:", text, re.I):
        issues.append("no 'Single gate:' declared (sec. 12)")
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    for p in paras:
        for g in set(GRADE.findall(p)):
            if g in ("S1", "S2") and not RESIDUAL.search(p):
                issues.append(f"{g} claim without a residual-uncertainty sentence (sec. 2): {p[:70]!r}")
    for m in SOFT.finditer(text):
        issues.append(f"soft-gap language {m.group(0)!r} hides an unquantified gap (sec. 10)")
    lines = text.splitlines()
    seen_counter = False
    for ln in lines:
        if COUNTER_LINE.match(ln):
            seen_counter = True
        elif CLAIM_LINE.match(ln):
            if not seen_counter:
                issues.append(f"claim before its strongest counter-example (sec. 6): {ln.strip()[:70]!r}")
            seen_counter = False
    if not ENDING.search(paras[-1]):
        issues.append("does not end with a closed result, FIXED POINT REACHED or the exact next gate (sec. 0.6)")
    untraced = numbers_untraced(text, list(evidence), min_digits) if evidence else []
    issues += [f"line {ln}: number {tok!r} traces to no evidence - discard or trace it (sec. 0.3)" for ln, tok in untraced]
    grades = {g: len(re.findall(rf"\b{g}\b", text)) for g in ("S0", "S1", "S2", "S3")}
    return {"issues": issues, "grades": grades, "ok": not issues}


def termination(changes) -> dict:
    """changes: [(label, one-line justification)], label in CORRECTION/ADDITION/CLARIFICATION/COSMETIC (sec. 9)."""
    bad = [c for c in changes if c[0] not in LABELS or not str(c[1]).strip()]
    if bad:
        raise ValueError(f"every change needs a label in {sorted(LABELS)} and a one-line justification: {bad[:2]}")
    open_items = [c for c in changes if c[0] in ("CORRECTION", "ADDITION")]
    return {"verdict": "FIXED POINT REACHED" if not open_items else "NOT REACHED",
            "remaining": open_items, "counts": {k: sum(c[0] == k for c in changes) for k in sorted(LABELS)}}


def next_gate_prompt(obstruction: str, controlled_objects) -> str:
    """The recursive prompt (Series C) that attacks exactly the remaining obstruction and nothing else."""
    if not obstruction.strip() or not controlled_objects:
        raise ValueError("need the exact obstruction and the controlled objects")
    return ("Controlled Fire active.\nControlled objects for this turn: " + ", ".join(controlled_objects) + ".\n"
            f"Single gate: {obstruction.strip()}\n"
            "Attack only this obstruction. Do not introduce new objects or revive withdrawn claims. Trace every "
            "constant or discard the claim. If it will not close, replace it with a still more precise obstruction, "
            "stop, and end with the prompt that attacks exactly that.")


def _selftest() -> bool:
    ok = {}
    good = ("Controlled objects: the daily return series r_t, the HAC estimator.\nSingle gate: is the mean of r_t "
            "distinguishable from 0?\n\nCounter-example: overlapping returns inflate naive t.\nClaim: the HAC t-stat "
            "is 1.42 (S1). This result can still shift by at most 0.1 under changes of lag length.\n\n"
            "Next gate: the lag-length sensitivity beyond 12.")
    r = check(good, evidence=["hac t = 1.42 at lags 12; max shift 0.1 across lags 6-18"])   # the bound must trace too
    ok["a protocol-clean answer passes"] = r["ok"] and r["grades"]["S1"] == 1
    bad = ("The effect is essentially real, by analogy with momentum.\n\nClaim: Sharpe is 2.31 (S2).\n"
           "Counter-example: none checked.")
    rb = check(bad, evidence=["sharpe 1.10"])
    kinds = " ".join(rb["issues"])
    ok["planted violations all caught (header, soft gap, order, residual, ending, untraced number)"] = all(
        k in kinds for k in ("Controlled objects", "Single gate", "soft-gap", "before its strongest", "residual",
                              "does not end", "2.31"))
    ok["termination: zero corrections and additions -> FIXED POINT REACHED"] = termination(
        [("CLARIFICATION", "reworded gate"), ("COSMETIC", "typo")])["verdict"] == "FIXED POINT REACHED"
    ok["termination: an open correction -> NOT REACHED, listed"] = termination(
        [("CORRECTION", "sign of the drift term")])["remaining"][0][1] == "sign of the drift term"
    p = next_gate_prompt("bound the lag-12 HAC variance", ["r_t", "HAC estimator"])
    ok["the recursive prompt names the objects and the single gate"] = ("Single gate: bound the lag-12" in p and
                                                                     "r_t, HAC estimator" in p)
    try:
        termination([("IMPROVEMENT", "made it better")])
        ok["planted bad input (an unknown change label) is rejected"] = False
    except ValueError:
        ok["planted bad input (an unknown change label) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    ev = [Path(argv[argv.index("--evidence") + 1]).read_text(encoding="utf-8")] if "--evidence" in argv else None
    r = check(Path(argv[0]).read_text(encoding="utf-8"), evidence=ev)
    print("Controlled Fire: " + ("clean" if r["ok"] else f"{len(r['issues'])} issue(s)") + f"  grades {r['grades']}")
    for i in r["issues"]:
        print("  - " + i)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
