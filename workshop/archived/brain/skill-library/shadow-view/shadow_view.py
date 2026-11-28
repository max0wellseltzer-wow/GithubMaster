"""shadow-view - list the topics a text dismisses or waves away, weighed by how much it still leans on them.

(backs the shadow-view skill)  Dismissal patterns find the waved-away TOPIC (head content words):
  "<topic> is small / minor / negligible / trivial / irrelevant / just noise / fine / not an issue"   (topic before)
  "<topic> does not / doesn't / won't matter"                                                          (topic before)
  "ignore / skip / forget / never mind / set aside / don't worry about / not worth / no need to check / who cares
   about / leave out <topic>"                                                                          (topic after)
  "<topic> ... out of scope / for later"                                                               (topic before)
Each topic is then weighed: how many OTHER sentences still mention it, and how many of those carry a risk word or
a number (cost, fail, drawdown, revise, error ...). LOAD-BEARING = the text leans on what it dismissed (>= 2 other
mentions, or >= 1 with risk); FADED = dismissed and truly dropped. Heuristic patterns.

    python shadow_view.py plan.md
    python shadow_view.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, words, STOP, numbers_with_units  # noqa: E402

KINDS = {"text", "plan"}
BEFORE = re.compile(r"\b(?:is|are|was|were|seems?|looks?)\s+(?:only\s+|just\s+|probably\s+|pretty\s+)?(?:small|minor|"
                    r"negligible|trivial|irrelevant|noise|fine|nothing|no big deal|not (?:an? )?(?:issue|problem|concern|"
                    r"important|relevant))\b|\b(?:does not|doesn't|won't|will not|shouldn't|need not) matter\b|"
                    r"\b(?:is |are )?out of scope\b|\bcan wait\b|\bfor later\b", re.I)
AFTER = re.compile(r"\b(?:ignore|ignoring|skip|skipping|forget about|forget|never mind|set aside|don't worry about|"
                   r"no need to (?:check|test|worry about|look at)|not worth (?:checking|testing|worrying about)?|"
                   r"who cares about|leave out|drop)\b", re.I)
RISK = re.compile(r"\b(?:cost\w*|fail\w*|loss\w*|lose|drawdown|revis\w+|error\w*|wrong|risk\w*|break\w*|bug\w*|slippage|"
                  r"crash\w*|stale|missing|leak\w*)\b", re.I)


def _heads(ws, last):
    c = [w for w in ws if w not in STOP and len(w) > 2 and not w.isdigit()]
    return (c[-2:] if last else c[:2]) if c else []


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"shadow-view reads {sorted(KINDS)}, not {kind}")
    sents = list(value) if kind == "plan" else sentences(value)
    if not any(re.search(r"[A-Za-z]{3}", s) for s in sents):
        raise ValueError("no sentences to read")
    found = []
    for i, s in enumerate(sents):
        for m in BEFORE.finditer(s):
            clause = re.split(r"[,;:]|\bbut\b|\band\b", s[:m.start()])[-1]
            found.append((i, m.group(0), _heads(words(clause), True)))
        for m in AFTER.finditer(s):
            clause = re.split(r"[,;:.]|\bbut\b|\band\b", s[m.end():])[0]
            found.append((i, m.group(0), _heads(words(clause), False)))
    rows = []
    for i, marker, topic in found:
        if not topic:
            continue
        st = {w[:5] for w in topic}
        others = [j for j, s in enumerate(sents) if j != i and st & {w[:5] for w in words(s)}]
        risky = [j for j in others if RISK.search(sents[j]) or numbers_with_units(sents[j])]
        load = len(others) >= 2 or bool(risky)
        rows.append({"what": f"{'LOAD-BEARING' if load else 'FADED':12s} '{' '.join(topic)}' waved away by '{marker}' "
                             f"in #{i + 1}; still mentioned in {len(others)} other sentence(s)"
                             + (f", {len(risky)} with risk or numbers (e.g. #{risky[0] + 1}: {sents[risky[0]][:60]})" if risky else ""),
                     "topic": " ".join(topic), "marker": marker.lower(), "sentence": i + 1, "others": len(others),
                     "risky": len(risky), "load_bearing": load})
    rows.sort(key=lambda r: (-r["load_bearing"], -(r["others"] + 2 * r["risky"]), r["sentence"]))
    lb = [r["topic"] for r in rows if r["load_bearing"]]
    summary = (f"{len(rows)} dismissed topic(s); {len(lb)} load-bearing (the text still leans on them)"
               + (f": {', '.join(lb[:4])}" if lb else ""))
    return view("shadow-view", kind, rows, summary, dismissed=len(rows), load_bearing=len(lb))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 'Costs are small' is a dismissed topic"] = any(r["topic"] == "costs" for r in v["findings"])
    plant = ("Slippage is negligible for this screener. Ignore the revisions from the feed. Our fills showed slippage "
             "of 12 bps on small caps. Slippage will break the edge if volume falls. The colour scheme doesn't matter.")
    p = apply(plant)
    top = p["findings"][0]
    ok["planted: slippage is dismissed yet LOAD-BEARING (2 risky mentions)"] = (top["topic"] == "slippage"
                                                                               and top["load_bearing"] and top["risky"] == 2)
    by = {r["topic"]: r for r in p["findings"]}
    ok["planted: 'colour scheme doesn't matter' is FADED"] = by.get("colour scheme", {}).get("load_bearing") is False
    ok["planted: 'Ignore the revisions' finds the topic after the marker"] = "revisions feed" in by
    ok["a text with no dismissal has no shadows"] = apply("We measured slippage at 12 bps. It hurts the edge.")["stats"]["dismissed"] == 0
    ok["plan kind is read"] = apply(["skip the tests", "run the tests later", "tests fail often"], kind="plan")["stats"]["load_bearing"] == 1
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) refused"] = False
    except ValueError:
        ok["planted bad input (items) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("shadow-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
