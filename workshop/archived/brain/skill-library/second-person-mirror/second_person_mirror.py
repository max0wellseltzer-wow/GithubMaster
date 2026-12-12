"""second_person_mirror - rewrite each sentence or plan step as a you-directive and score whether a reader could act
on it: an action verb, an object it acts on, a number that says how much, a trigger that says when (backs the
second-person-mirror skill).

    python second_person_mirror.py <file|text> [--kind text|plan] [--json]
    python second_person_mirror.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text", "plan"}
ACTION = set("""launch run rerun build rebuild download upload score land tell send write read check fix stop start
delete push merge test measure compute fetch pull update add remove deploy ship post call ask decide pick choose set
install open close save load buy sell wait verify review compare plot list report create make use move copy commit
schedule register record log claim archive tag clean drop refresh restart cancel retry email publish train fit
backtest rank print return raise kill keep cap cut""".split())
SUBJ = re.compile(r"^(?:we|i|they|he|she|one|the team|someone|max|claude|you)\s+", re.I)
MODAL = {"will", "should", "must", "need", "needs", "to", "can", "shall", "may", "might", "then", "also", "just",
         "obviously", "always", "never", "please"}
TRIGGER = re.compile(r"\b(if|when|after|before|once|until|unless|by|every|each|daily|nightly|weekly|tomorrow|"
                     r"next\s+\w+|at\s+\d)\b", re.I)


def mirror(s: str) -> str:
    """The sentence addressed to the reader: subject pronouns and names become 'you'."""
    out = SUBJ.sub("You ", s.strip(), count=1)
    m = SUBJ.match(s.strip())
    if m and m.group(0).strip().lower() in {"he", "she", "one", "someone", "max", "claude", "the team"}:
        out = re.sub(r"^You (\w+)", lambda g: "You " + {"is": "are", "has": "have", "does": "do"}.get(
            g.group(1), g.group(1)[:-1] if g.group(1).endswith("s") else g.group(1)), out)
    out = re.sub(r"\b(our|my)\b", "your", out, flags=re.I)
    out = re.sub(r"\b(we|us)\b", "you", out, flags=re.I)
    if out == s.strip() and words(s)[:1] and words(s)[0] in ACTION:   # imperative already: say who
        out = "You " + s.strip()[0].lower() + s.strip()[1:]
    return out


def score(s: str) -> dict:
    ws = words(s)
    verb_i = next((i for i, w in enumerate(ws) if w in ACTION), None)
    obj = None
    if verb_i is not None:
        obj = next((w for w in ws[verb_i + 1:] if w not in STOP and w not in MODAL and len(w) > 2), None)
    has = {"verb": verb_i is not None, "object": obj is not None,
           "amount": bool(re.search(r"\d", s)), "trigger": bool(TRIGGER.search(s))}
    return {"verb": ws[verb_i] if verb_i is not None else None, "object": obj, "has": has,
            "score": sum(has.values()), "actable": has["verb"] and has["object"]}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"second-person-mirror reads {sorted(KINDS)}, not {kind}")
    units = value if kind == "plan" else sentences(value)
    if not units:
        raise ValueError("nothing to mirror: empty subject")
    findings = []
    for u in units:
        sc = score(u)
        missing = [k for k, v in sc["has"].items() if not v]
        findings.append({"what": f"{sc['score']}/4 {'ACTABLE' if sc['actable'] else 'NOT ACTABLE'} | {mirror(u)}"
                                 + (f" | missing {', '.join(missing)}" if missing else ""),
                         "mirror": mirror(u), "verb": sc["verb"], "object": sc["object"], "score": sc["score"],
                         "actable": sc["actable"], "missing": missing, "has": sc["has"]})
    n_act = sum(f["actable"] for f in findings)
    full = sum(f["score"] == 4 for f in findings)
    summary = (f"{n_act}/{len(findings)} lines are something you could do; {full} fully specified "
               f"(verb, object, amount, trigger)")
    return view("second-person-mirror", kind, findings, summary, actable=n_act, fully_specified=full,
                units=len(findings))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: one mirror per sentence"] = len(v["findings"]) == len(sentences(PROBES["text"]))
    ok["probe text: 'We will obviously launch' mirrors to 'You will obviously launch'"] = (
        v["findings"][0]["mirror"].startswith("You will obviously launch") and v["findings"][0]["actable"])
    p = apply(PROBES["plan"])
    ok["probe plan: every step becomes a you-directive with a verb"] = all(
        f["mirror"].startswith("You ") and f["verb"] for f in p["findings"])
    good = apply("When the cache is older than 2 days, rebuild the cache.")["findings"][0]
    ok["planted fully specified directive scores 4/4"] = good["score"] == 4 and good["object"] == "cache"
    bad = apply("Costs are small.")["findings"][0]
    ok["planted description with no action is NOT ACTABLE"] = not bad["actable"] and bad["verb"] is None
    ok["possessive 'our' becomes 'your'"] = mirror("We push our branch.") == "You push your branch."
    stop = apply("If the nightly job fails again, we stop.")["findings"][0]
    ok["'we stop' has a trigger but no object (stop what?)"] = stop["has"]["trigger"] and not stop["has"]["object"]
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("second-person-mirror", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
