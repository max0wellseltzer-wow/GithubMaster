"""Controlled Fire as a mechanical gate (Max's CONTROLLED FIRE v2.1; ported from his fire_check.py).

What a text can be checked for by code, never by a model:
  header     "Controlled objects:" and "Single gate:" declared (sec. 12)
  grades     S1 / S2 claims carry "can still shift by at most ..." or they are really S3 (sec. 2)
  soft gaps  "essentially", "to a good approximation", "by analogy", "schematic" ... (sec. 10)
  order      every "Claim:" has its "Counter-example:" before it (sec. 6)
  ending     a closed result, FIXED POINT REACHED, or "Next gate:" (sec. 0.6)
  trace      with evidence, every number in the text appears in it (sec. 0.3), by deck/run/protocol.py's audit
termination(changes): FIXED POINT REACHED iff no CORRECTION or ADDITION is left (sec. 9).
next_gate(obstruction, objects): the prompt that attacks exactly the remaining obstruction (sec. 0.6, Series C).

A string check is a filter, not a proof (sec. 1): it finds what is missing, it cannot certify what is there.
"""
import re

SOFT = re.compile(r"\b(essentially|to a good approximation|in the relevant regime|by analogy|schematic(?:ally)?|"
                  r"roughly speaking|more or less)\b", re.I)
GRADE = re.compile(r"\b(S[0-3])\b")
RESIDUAL = re.compile(r"can still shift by at most", re.I)
CLAIM_LINE = re.compile(r"^\s*(?:[-*]\s*)?(?:claim|result|theorem|finding)\s*[:\-]", re.I)
COUNTER_LINE = re.compile(r"^\s*(?:[-*]\s*)?counter-?example\s*[:\-]", re.I)
ENDING = re.compile(r"(closed result|FIXED POINT REACHED|next gate\s*:|open estimate|remaining obstruction)", re.I)
LABELS = ("ADDITION", "CLARIFICATION", "CORRECTION", "COSMETIC")


def is_derivation(text: str) -> bool:
    """Only texts that make graded claims are held to the protocol; a plain reply is not."""
    return bool(GRADE.search(text) or any(CLAIM_LINE.match(ln) for ln in text.splitlines()))


def check(text: str, evidence: str = "") -> dict:
    if not text.strip():
        raise ValueError("nothing to check")
    issues = []
    if not re.search(r"controlled objects\s*:", text, re.I):
        issues.append("no 'Controlled objects:' declared (sec. 12)")
    if not re.search(r"single gate\s*:", text, re.I):
        issues.append("no 'Single gate:' declared (sec. 12)")
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    for p in paras:
        for g in sorted(set(GRADE.findall(p))):
            if g in ("S1", "S2") and not RESIDUAL.search(p):
                issues.append(f"{g} claim without a residual-uncertainty sentence (sec. 2): {p[:70]!r}")
    issues += [f"soft-gap language {m.group(0)!r} hides an unquantified gap (sec. 10)" for m in SOFT.finditer(text)]
    seen_counter = False
    for ln in text.splitlines():
        if COUNTER_LINE.match(ln):
            seen_counter = True
        elif CLAIM_LINE.match(ln):
            if not seen_counter:
                issues.append(f"claim before its strongest counter-example (sec. 6): {ln.strip()[:70]!r}")
            seen_counter = False
    if not ENDING.search(paras[-1]):
        issues.append("does not end with a closed result, FIXED POINT REACHED or the exact next gate (sec. 0.6)")
    if evidence:
        from deck.run import protocol
        issues += [f"number {n!r} traces to no evidence: discard or trace it (sec. 0.3)"
                   for n in protocol.unsourced(text, evidence)]
    grades = {g: len(re.findall(rf"\b{g}\b", text)) for g in ("S0", "S1", "S2", "S3")}
    return {"ok": not issues, "issues": issues, "grades": grades}


def termination(changes: list) -> dict:
    """changes: [(label, one-line justification)]."""
    bad = [c for c in changes if c[0] not in LABELS or not str(c[1]).strip()]
    if bad:
        raise ValueError(f"every change needs a label in {list(LABELS)} and a one-line justification: {bad[:2]}")
    left = [c for c in changes if c[0] in ("CORRECTION", "ADDITION")]
    return {"verdict": "NOT REACHED" if left else "FIXED POINT REACHED", "remaining": left,
            "counts": {k: sum(c[0] == k for c in changes) for k in LABELS}}


def parse_changes(text: str) -> list:
    """Lines 'LABEL: why' (or 'LABEL - why')."""
    out = []
    for ln in text.splitlines():
        m = re.match(r"\s*[-*]?\s*([A-Za-z]+)\s*[:\-]\s*(.*)", ln)
        if m:
            out.append((m.group(1).upper(), m.group(2).strip()))
    return out


def next_gate(obstruction: str, objects: list) -> str:
    if not obstruction.strip() or not objects:
        raise ValueError("need the exact obstruction and the controlled objects")
    return ("Controlled Fire active.\nControlled objects for this turn: " + ", ".join(objects) + ".\n"
            f"Single gate: {obstruction.strip()}\n"
            "Attack only this obstruction. Do not introduce new objects or revive withdrawn claims. Trace every "
            "constant or discard the claim. If it will not close, replace it with a still more precise obstruction, "
            "stop, and end with the prompt that attacks exactly that.")


def wants(body: str) -> bool:
    """A protocol in force that is Controlled Fire."""
    return bool(re.search(r"controlled fire", body, re.I) and re.search(r"single gate", body, re.I))


def audit(answer: str) -> str:
    """The Stop hook's reason to go on under a Controlled Fire protocol, or ''."""
    if not is_derivation(answer):
        return ""
    got = check(answer)
    if got["ok"]:
        return ""
    return ("Controlled Fire (mechanical check): " + "; ".join(got["issues"][:6])
            + ". Fix these lines only, or say which check is wrong here.")
