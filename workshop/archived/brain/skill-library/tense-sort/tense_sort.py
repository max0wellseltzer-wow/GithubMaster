"""tense_sort - sort a text's claims into past fact, present state and future forecast and flag tense confusion
(backs the tense-sort skill).

Each sentence gets a tense by counting regex markers (will/next week/expect -> future; was/ago/-ed verbs -> past;
is/are/now -> present; no marker -> present by default). An -ed word that describes does not count as past ("the revised
bars", "is measured", "used here"); nor does "later" that is no time to come ("a later card", "two days later", "later
than") or "will" that is a noun ("at will", "Max's will"); "have" after "will" is the future's, not the present's. Flags: a forecast whose only support is a past result
(future + past + because/since/given), a certain forecast (future + obviously/never/always/guaranteed), mixed tense.

    python tense_sort.py <file|text> [--json]
    python tense_sort.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

KINDS = {"text", "plan"}
FUTURE = re.compile(r"\b(will|won't|shall|going to|gonna|next (?:week|month|year|time|quarter)|tomorrow|soon|plan(?:s)? to|"
                    r"expect(?:s|ed)? to|forecast|intend(?:s)? to|aim(?:s)? to|later|upcoming|would)\b", re.I)
PAST = re.compile(r"\b(was|were|been|had|did|came|went|lost|won|made|got|saw|took|ran|yesterday|ago|previously|used to|"
                  r"last (?:week|month|year|night|time|quarter)|[a-z]{3,}ed)\b", re.I)
PRESENT = re.compile(r"\b(is|are|am|has|have|does|now|currently|today|remains?|stays?|keeps?)\b", re.I)
NOT_PAST = {"need", "speed", "seed", "feed", "indeed", "hundred", "embed", "breed", "proceed", "exceed", "succeed"}
CAUSE = re.compile(r"\b(because|since|given|as shown by|due to|based on)\b", re.I)
CERTAIN = re.compile(r"\b(obviously|definitely|certainly|guaranteed?|surely|never|always|cannot fail)\b", re.I)
_OWNER = r"a|an|the|this|that|these|those|its|our|their|his|her|my|your"
DESCRIBES = re.compile(rf"\b(?:{_OWNER}|is|are|am|be|being|of)(?:\s+\w+ly)?\s+$", re.I)
PARTICIPLE_NEXT = re.compile(r"\s+(?:here|by)\b", re.I)
EARLIER_WORD = re.compile(rf"\b(?:{_OWNER}|(?:second|minute|hour|day|week|month|year|bar)s?)\s+$", re.I)
THAN = re.compile(r"\s+than\b", re.I)
NOUN_WILL = re.compile(r"(?:'s|\b(?:his|her|their|my|our|the|free|at|a|good|ill))\s+$", re.I)
AUX = re.compile(r"\b(?:will|would|shall|won't)\s+$", re.I)


def _not_past(m) -> bool:
    if not m.group(0).lower().endswith("ed"):
        return False
    return DESCRIBES.search(m.string[:m.start()]) is not None or PARTICIPLE_NEXT.match(m.string, m.end()) is not None


def _not_future(m) -> bool:
    w, lead = m.group(0).lower(), m.string[:m.start()]
    if w == "later":
        return EARLIER_WORD.search(lead) is not None or THAN.match(m.string, m.end()) is not None
    return w == "will" and NOUN_WILL.search(lead) is not None


def _not_present(m) -> bool:
    return m.group(0).lower() in ("have", "has") and AUX.search(m.string[:m.start()]) is not None


def _count(rx, s, skip=lambda m: False):
    return [m.group(0).lower() for m in rx.finditer(s) if m.group(0).lower() not in NOT_PAST and not skip(m)]


def classify(s: str) -> dict:
    f, p, n = _count(FUTURE, s, _not_future), _count(PAST, s, _not_past), _count(PRESENT, s, _not_present)
    tense = max((("future", len(f)), ("past", len(p)), ("present", len(n))), key=lambda kv: kv[1])[0] if (f or p or n) else "present"
    flags = []
    if f and p and CAUSE.search(s):
        flags.append("forecast rests on a past result")
    if f and CERTAIN.search(s):
        flags.append("certain forecast")
    if f and p and not flags:
        flags.append("mixed past and future")
    return {"tense": tense, "future": f, "past": p, "present": n, "flags": flags}


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind)
    if k not in KINDS:
        raise ValueError(f"tense-sort reads text or a plan, not {k}")
    sents = val if k == "plan" else sentences(val)
    if not sents:
        raise ValueError("no sentences to sort")
    findings, counts = [], {"past": 0, "present": 0, "future": 0}
    for i, s in enumerate(sents):
        c = classify(s)
        counts[c["tense"]] += 1
        flag = (" | " + "; ".join(c["flags"])) if c["flags"] else ""
        findings.append({"what": f"[{c['tense']}] {s[:110]}{flag}", "sentence": i, **c})
    findings.sort(key=lambda f: (not f["flags"], f["sentence"]))
    confused = sum(1 for f in findings if f["flags"])
    summary = (f"{counts['past']} past fact, {counts['present']} present state, {counts['future']} future forecast; "
               f"{confused} tense-confused sentence(s)")
    return view("tense-sort", k, findings, summary, confused=confused, **counts)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    first = next(f for f in v["findings"] if f["sentence"] == 0)
    ok["probe: the launch sentence is a future claim resting on a past result"] = (
        first["tense"] == "future" and "forecast rests on a past result" in first["flags"])
    ok["probe: TradingView sentence is past, costs sentence is present"] = (
        any(f["tense"] == "past" and "TradingView" in f["what"] for f in v["findings"])
        and any(f["tense"] == "present" and "Costs are small" in f["what"] for f in v["findings"]))
    p = apply("Revenue was 5 last year. Revenue is 6 now. Revenue will be 7 next year.", kind="text")
    ok["planted three tenses sort exactly"] = [f["tense"] for f in sorted(p["findings"], key=lambda f: f["sentence"])] == [
        "past", "present", "future"]
    ok["planted certain forecast flagged"] = "certain forecast" in classify("This will never fail.")["flags"]
    ok["-ed exceptions are not past ('we need speed')"] = classify("We need speed.")["tense"] == "present"
    for said, want in (("The bets is measured from the close.", "present"), ("Every code used here is defined in the list.", "present"),
                       ("The ledger is signed.", "present"), ("We signed the ledger.", "past"),
                       ("It has been measured.", "past"), ("This is a later card.", "present"),
                       ("It came two days later.", "past"), ("No later than noon it is due.", "present"),
                       ("We will ship it later.", "future"), ("Sessions act at will.", "present"),
                       ("I will have to make different classes.", "future"), ("It will have to wait.", "future"),
                       ("It was used to measure.", "past")):
        ok[f"{said!r} reads {want}"] = classify(said)["tense"] == want
    ok["plan input sorts each step"] = apply(PROBES["plan"])["stats"]["present"] == len(PROBES["plan"])
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("tense-sort", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
