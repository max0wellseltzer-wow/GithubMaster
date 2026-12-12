"""raci_view - read a plan as a RACI matrix (backs the raci-view skill). VANTAGE lens of the point-of-view family.

Each step (plan line or sentence) is parsed for actors (Max, Claude, we, I, they, named sessions, jobs, the
scheduler, any mid-sentence Capitalised name) and for verbs in four classes: decide (A), execute (R), consult (C) and
inform (I). The actor before the first verb is the step's subject and takes that verb's role; an actor named after
a consult or inform verb ("ask Max", "tell Max") takes C or I; an actor after "approved by" / "signed off by" takes A.
A step whose verb has no subject is executed by (unassigned). Flags: steps with no named R (nobody owns the doing),
steps with no A (nobody decides), steps with two or more A (two bosses). Heuristic parsing, English word lists.

    python raci_view.py --selftest
    python raci_view.py <file|text> [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "raci-view"
KINDS = {"plan", "text"}
VERBS = {"A": r"decides?|approves?|chooses?|signs? off|rules?|authori[sz]es?|picks?|owns?",
         "C": r"asks?|consults?|reviews?|checks? with|discuss(?:es)?|proposes?",
         "I": r"tells?|reports?|notif(?:y|ies)|posts?|announces?|informs?|shares?|emails?",
         "R": r"runs?|builds?|downloads?|rebuilds?|lands?|writes?|fix(?:es)?|scores?|ships?|deploys?|launch(?:es)?|"
              r"merges?|push(?:es)?|tests?|makes?|cleans?|updates?|refresh(?:es)?|creates?|computes?|sends?|stops?"}
ACTOR = r"\b(Max|Claude|we|I|they|you|the (?:nightly |cloud |hourly )?(?:job|scheduler|session|builder|reviewer|team)|" \
        r"[A-Z][a-z]+(?:-[A-Za-z]+)?)\b"
NOT_ACTOR = {"The", "A", "An", "If", "Then", "When", "After", "Before", "Run", "Tell", "Ask", "Land", "Score"}


def parse(step: str) -> dict:
    roles = {}
    verbs = [(m.start(), cls) for cls, p in VERBS.items() for m in re.finditer(rf"\b(?:{p})\b", step, re.I)]
    verbs.sort()
    actors = [(m.start(), m.group(1)) for m in re.finditer(ACTOR, step)
              if m.group(1) not in NOT_ACTOR and not (m.start() == 0 and m.group(1)[0].isupper() and m.group(1) not in ("Max", "Claude", "I"))]
    if not verbs:
        return roles
    pos, cls = verbs[0]
    subj = [a for p, a in actors if p < pos]
    roles.setdefault(subj[-1] if subj else "(unassigned)", set()).add(cls if cls != "C" and cls != "I" else "R")
    for vp, vc in verbs:
        after = [a for p, a in actors if p > vp]
        if after and vc in ("C", "I"):
            roles.setdefault(after[0], set()).add(vc)
    for m in re.finditer(r"\b(?:approved|signed off|decided) by (\w+)", step, re.I):
        roles.setdefault(m.group(1), set()).add("A")
    return roles


def apply(subject, kind=None, **opts) -> dict:
    kd, val = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"raci-view reads plans or text, not {kd}")
    steps = val if kd == "plan" else sentences(val)
    rows = [(i, s, parse(s)) for i, s in enumerate(steps)]
    rows = [r for r in rows if r[2]]
    if not rows:
        raise ValueError("no step with a recognisable action verb")
    actors = sorted({a for _, _, r in rows for a in r})
    f, flags = [], {"no owner": 0, "no decider": 0, "two bosses": 0}
    for i, s, r in rows:
        a_count = sum("A" in v for v in r.values())
        fl = (["no owner"] if not any("R" in v for a, v in r.items() if a != "(unassigned)") else []) + \
             (["no decider"] if a_count == 0 else []) + (["two bosses"] if a_count >= 2 else [])
        for x in fl:
            flags[x] += 1
        cells = ", ".join(f"{a}={''.join(sorted(v))}" for a, v in sorted(r.items()))
        f.append({"what": f"s{i + 1} [{cells}]" + (f" FLAG {'/'.join(fl)}" if fl else "") + f" | {s[:60]}",
                  "step": i + 1, "roles": {a: sorted(v) for a, v in r.items()}, "flags": fl})
    load = {a: sum(a in r for _, _, r in rows) for a in actors}
    busiest = max(load, key=load.get)
    return view(NAME, kd, f, f"RACI over {len(rows)} steps and {len(actors)} actors: {flags['no owner']} with no owner, "
                f"{flags['no decider']} with no decider, {flags['two bosses']} with two bosses; busiest {busiest}",
                actors=actors, flags=flags, load=load)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: every step parsed and all are unowned imperatives"] = (
        len(p["findings"]) == 6 and p["stats"]["flags"]["no owner"] == 6)
    ok["probe plan: 'tell Max the result' makes Max Informed"] = p["findings"][5]["roles"].get("Max") == ["I"]
    planted = ["Claude runs the screener", "Max approves the landing", "we ask Max before the merge",
               "the nightly job rebuilds the cache, approved by Max, decided by Claude", "Claude posts the result to Max"]
    q = apply(planted)
    r = {x["step"]: x for x in q["findings"]}
    ok["planted: Claude is R on step 1, Max is A on step 2"] = r[1]["roles"]["Claude"] == ["R"] and r[2]["roles"]["Max"] == ["A"]
    ok["planted: 'we ask Max' gives we=R, Max=C"] = r[3]["roles"] == {"we": ["R"], "Max": ["C"]}
    ok["planted: step 4 has two bosses"] = "two bosses" in r[4]["flags"]
    ok["planted: 'posts the result to Max' informs Max"] = r[5]["roles"]["Max"] == ["I"]
    for label, bad in (("series", PROBES["series"]), ("no verbs", ["the bars", "a cache", "some screener"])):
        try:
            apply(bad)
            ok[f"planted bad input ({label}) is refused"] = False
        except ValueError:
            ok[f"planted bad input ({label}) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
