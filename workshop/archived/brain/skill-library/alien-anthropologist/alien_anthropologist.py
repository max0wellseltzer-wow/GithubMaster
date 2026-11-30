"""alien_anthropologist - read a text or plan as an outsider who sees what the natives do but not why: find the rules
(must, always, never, should, if-then stop, imperative steps) and the repeated actions (content bigrams and verbs seen
two or more times), then write field notes on every one stated without a reason (no because, so that, to avoid,
otherwise, in order to, or a cited decision id like D71) (backs the alien-anthropologist skill).

    python alien_anthropologist.py <text|plan> [--kind text|plan] [--json]
    python alien_anthropologist.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

KINDS = {"text", "plan"}
RULE = re.compile(r"\b(must|always|never|should|don't|do not|only|required|have to|need to|not allowed|rule|"
                  r"forbidden|mandatory)\b|\bif\b.*\b(stop|abort|halt|skip|block)\b", re.I)
REASON = re.compile(r"\b(because|since|so that|to avoid|to prevent|otherwise|in order to|the reason|due to|lest|"
                    r"so we|so it|why)\b|\bD\d{2,3}\b|\[REAL", re.I)
IMPERATIVE = set("""run rebuild download score land tell push merge check delete write read build fetch archive tag
claim post send install restart stop keep cap close open verify review clean drop record log copy move""".split())


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"alien-anthropologist reads text or a plan, not {kind}")
    units = value if kind == "plan" else sentences(value)
    if not units:
        raise ValueError("empty subject")
    f, rules, bare = [], 0, 0
    for i, u in enumerate(units, 1):
        ws = words(u)
        is_rule = bool(RULE.search(u)) or (kind == "plan" and ws[:1] and ws[0] in IMPERATIVE)
        if not is_rule:
            continue
        rules += 1
        if REASON.search(u):
            continue
        bare += 1
        f.append({"what": f"FIELD NOTE {i}: the natives hold that '{u.strip()[:80]}' - no one says why", "line": i,
                  "type": "unexplained rule"})
    grams, verbs = {}, {}
    for i, u in enumerate(units, 1):
        cw = [w for w in words(u) if w not in STOP and len(w) > 2]
        for g in {" ".join(p) for p in zip(cw, cw[1:])}:
            grams.setdefault(g, []).append(i)
        if words(u)[:1] and words(u)[0] in IMPERATIVE:
            verbs.setdefault(words(u)[0], []).append(i)
    rituals = {g: ls for g, ls in grams.items() if len(ls) >= 2}
    rituals.update({v: ls for v, ls in verbs.items() if len(ls) >= 2 and not any(v in g for g in rituals)})
    for g, ls in sorted(rituals.items(), key=lambda kv: -len(kv[1])):
        why = any(REASON.search(units[i - 1]) for i in ls)
        f.append({"what": f"RITUAL '{g}' performed {len(ls)} times (lines {ls})"
                          + ("" if why else " - never explained"), "type": "ritual", "lines": ls, "explained": why})
    summary = (f"{rules} rule(s) observed, {bare} with no stated reason; {len(rituals)} repeated ritual(s), "
               f"{sum(not x.get('explained', True) for x in f if x['type'] == 'ritual')} never explained")
    return view("alien-anthropologist", kind, f, summary, rules=rules, unexplained=bare, rituals=len(rituals))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    lines = {x["line"] for x in v["findings"] if x["type"] == "unexplained rule"}
    ok["probe text: 'if the job fails again, we stop' is an unexplained rule"] = 5 in lines
    ok["probe text: 'the crowd is always wrong' is an unexplained rule"] = 7 in lines
    ok["probe text: the launch sentence has a 'because' and is not flagged"] = 1 not in lines
    p = apply(PROBES["plan"])
    ok["probe plan: all six imperative steps are rules without a purpose"] = p["stats"]["unexplained"] == 6
    planted = apply("Always run the selftest. Always run the selftest before landing because CI is flaky. "
                    "Never push on Friday. Never delete branches per D157.")
    ok["planted: two unexplained rules, the 'because' and the D157 ones are explained"] = (
        planted["stats"]["rules"] == 4 and planted["stats"]["unexplained"] == 2)
    ok["planted: 'run selftest' is a ritual performed twice"] = any(
        x["type"] == "ritual" and "selftest" in x["what"] and x["lines"] == [1, 2] for x in planted["findings"])
    ok["planted text with no rules has no field notes"] = apply("The sky was grey. Prices rose.")["stats"]["rules"] == 0
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("alien-anthropologist", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
