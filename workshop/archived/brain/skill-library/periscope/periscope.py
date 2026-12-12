"""periscope - what a blocker hides, and the cheapest probe that sees past it (backs periscope).

    python periscope.py --selftest
    python periscope.py <file|text|plan> [--json]
Blockers are found by pattern: blocked by/on X, waiting on/for X, can't/cannot/unable to X, no access to X, depends
on X, requires X, missing X, until X, unknown/unclear X, and 'if X fails'. The blocker is classed by the words of
its sentence (access, data, job/time, person, knowledge - first class that matches) and each class has a probe with a cost (1 = seconds, 3 = a real
run): a read-only call with existing keys, reading one row, checking the last log line or heartbeat, asking one
question with a default, grepping notes. What the blocker HIDES is X plus every later sentence that shares a content
word with the blocker's sentence - the work stuck behind it. Blockers are ranked by cost, then by how much they hide.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "periscope"
BLOCK = re.compile(r"\b(?:blocked (?:by|on)|waiting (?:on|for)|can(?:no|')t|unable to|no access to|depends on|requires?|"
                   r"missing|until|unknown|unclear (?:whether|if|why|how)?|stuck on|(?:if|when)(?=\s[\w ]{3,40}\bfails?\b))\s+"
                   r"([^,.;!?]{3,70})", re.I)
BLOCK_WORDS = set("blocked waiting cannot can't unable access depends requires require missing until unknown unclear "
                  "whether stuck fails fail again".split())
CLASSES = [  # (class, cue regex on the hidden object, probe, cost)
    ("access", r"access|key|token|permission|login|auth|api|credential|account|vpn", "make one read-only call with the keys you already hold (dry-run)", 2),
    ("data", r"data|rows?|file|cache|bars?|feed|record|table|csv|download", "read the first row / tail of the file and its timestamp", 1),
    ("job", r"job|nightly|run|build|finish|task|scheduler|cron|tomorrow|week|fails?", "check the last log line or heartbeat time of the job", 1),
    ("person", r"\bmax\b|someone|reply|review|approv|decision|sign-?off|answer", "send one question with a stated default and a deadline", 2),
    ("knowledge", r"why|whether|how|cause|reason|unknown|unclear", "grep the notes and code for the term before running anything", 1),
]


def classify(obj: str) -> tuple:
    for cls, cue, probe, cost in CLASSES:
        if re.search(cue, obj, re.I):
            return cls, probe, cost
    return "other", "write the smallest reproducible check of the condition", 3


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        sents = list(val)
    elif k == "text":
        sents = sentences(val)
    else:
        raise ValueError(f"{NAME} reads text or a plan, not {k}")
    if not sents:
        raise ValueError(f"{NAME} needs non-empty text")
    rows = []
    for i, s in enumerate(sents):
        for m in BLOCK.finditer(s):
            obj = m.group(1).strip()
            cls, probe, cost = classify(s)
            keys = {w for w in words(s) if w not in STOP and w not in BLOCK_WORDS and len(w) >= 3}
            hidden = [j for j in range(i + 1, len(sents)) if keys & set(words(sents[j]))]
            rows.append({"sentence": i, "blocker": m.group(0).strip()[:80], "hides": obj[:70], "class": cls,
                         "probe": probe, "cost": cost, "downstream": hidden})
    rows.sort(key=lambda r: (r["cost"], -len(r["downstream"]), r["sentence"]))
    f = [{"what": f"s{r['sentence']} '{r['blocker']}' hides [{r['hides']}] + {len(r['downstream'])} later sentence(s); "
                  f"{r['class']} probe (cost {r['cost']}): {r['probe']}", **r} for r in rows]
    cheapest = rows[0] if rows else None
    return view(NAME, k, f, (f"{len(rows)} blockers; cheapest look past: s{cheapest['sentence']} via {cheapest['class']} probe "
                             f"(cost {cheapest['cost']})") if rows else "no blocker phrases found",
                blockers=len(rows), classes=sorted({r["class"] for r in rows}))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe text: 'If the nightly job fails again' is a job blocker with a log-line probe"] = any(
        d["class"] == "job" and "log line" in d["probe"] for d in p["findings"])
    q = apply("We are blocked by the missing API key. Waiting on Max for the decision on lanes. "
              "The cache data is unclear whether it is fresh. Then the API rebuild runs. The lanes get scored.")
    cls = [d["class"] for d in q["findings"]]
    ok["planted: access, person and data blockers are classed"] = {"access", "person", "data"} <= set(cls)
    ok["planted: cheapest first (data cost 1 before access and person cost 2)"] = cls[0] == "data"
    acc = next(d for d in q["findings"] if d["class"] == "access")
    ok["planted: the API key blocker hides the later 'API rebuild' sentence"] = 3 in acc["downstream"]
    ok["plain sentence has no blocker"] = apply("The screener ran fine.")["stats"]["blockers"] == 0
    pl = apply(["get the key", "requires a token from the vendor", "pull the vendor bars"])
    ok["plan: 'requires a token from the vendor' hides the vendor pull"] = pl["findings"][0]["downstream"] == [2]
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) is refused"] = False
    except ValueError:
        ok["planted bad input (items) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
