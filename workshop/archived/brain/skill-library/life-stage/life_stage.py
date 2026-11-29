"""life-stage - classify an idea or plan as egg, larva, pupa or adult from maturity markers (backs the life-stage skill).

Each stage has four named checkpoints (regex marker families). A stage is REACHED when >= 2 of its checkpoints are
present; the idea's stage is the highest reached (egg if none). It reports the evidence word for every checkpoint
hit, the next stage's checkpoints still missing (what it lacks to moult) and SKIPPED stages - a later stage reached
while an earlier one is not (e.g. "live" and "scheduled" with no test or validation marker). Heuristic marker lists.

    python life_stage.py idea.md
    python life_stage.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES  # noqa: E402

KINDS = {"text", "plan"}
STAGES = [
    ("egg", {"speculation": r"\b(?:idea|what if|imagine|wonder|maybe|might|could|perhaps|hypothes\w*|propos\w+)\b",
             "open question": r"\?",
             "goal": r"\b(?:want\w*|goal|aim|should|plan to|would like)\b",
             "named subject": r"\b(?:strategy|signal|screener|skill|tool|lane|edge|model|venture)\b"}),
    ("larva", {"draft": r"\b(?:draft|sketch|prototype|wip|todo|scaffold\w*|stub|skeleton)\b",
               "code": r"\b(?:\w+\.py|def|function|module|script|built|wrote|implement\w*)\b",
               "data": r"\b(?:data|csv|series|bars|download\w*|dataset)\b",
               "first run": r"\b(?:ran|run|output|result\w*|prints?)\b"}),
    ("pupa", {"tests": r"\b(?:tests?|selftest|asserts?|passe[sd]|green)\b",
              "validation": r"\b(?:holdout|backtest\w*|validat\w+|verified|replicat\w+|null|p-value|out-of-sample)\b",
              "review": r"\b(?:review\w*|red team|audit\w*|second source)\b",
              "landed": r"\b(?:landed|merged|committed|pushed|on main)\b"}),
    ("adult", {"live": r"\b(?:live|production|scheduled|nightly|cron|hourly|running|launch\w*)\b",
               "used": r"\b(?:used by|in use|users?|relied|depend\w* on it)\b",
               "track record": r"\b(?:forward record|forward|settled|track record|months? of)\b",
               "upkeep": r"\b(?:monitor\w*|alert\w*|maintain\w*|health)\b"}),
]
NEED = 2


def checkpoints(text):
    """{stage: {checkpoint: first evidence string or None}}"""
    return {st: {cp: (m.group(0) if (m := re.search(rx, text, re.I)) else None) for cp, rx in cps.items()}
            for st, cps in STAGES}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"life-stage reads {sorted(KINDS)}, not {kind}")
    text = "\n".join(value) if kind == "plan" else value
    if not re.search(r"[A-Za-z]{3}", text):
        raise ValueError("no words to stage")
    cps = checkpoints(text)
    order = [s for s, _ in STAGES]
    reached = [s for s in order if sum(v is not None for v in cps[s].values()) >= NEED]
    stage = reached[-1] if reached else "egg"
    idx = order.index(stage)
    f = []
    for s in order:
        hit = {k: v for k, v in cps[s].items() if v}
        f.append({"what": f"{s:5s} {len(hit)}/4 " + ("REACHED " if s in reached else "        ") +
                  ", ".join(f"{k} ('{v}')" for k, v in hit.items()), "stage": s, "hits": sorted(hit)})
    skipped = [s for s in order[:idx] if s not in reached and s != "egg"]
    for s in skipped:
        f.append({"what": f"SKIPPED {s}: {stage} markers present but {s} has < {NEED} checkpoints - "
                          f"missing {', '.join(k for k, v in cps[s].items() if not v)}", "skipped": s})
    nxt = order[idx + 1] if idx + 1 < len(order) else None
    lacks = [k for k, v in cps[nxt].items() if not v] if nxt else []
    if nxt:
        f.append({"what": f"to moult into {nxt} it lacks: {', '.join(lacks)}", "next": nxt, "lacks": lacks})
    summary = (f"stage {stage.upper()}" + (f"; next {nxt} lacks {len(lacks)} checkpoint(s)" if nxt else "; full adult")
               + (f"; SKIPPED {', '.join(skipped)}" if skipped else ""))
    return view("life-stage", kind, f, summary, stage=stage, skipped=skipped, lacks=lacks)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe text: one marker per later stage is not enough - EGG, though 'backtest' is seen"] = (
        v["stats"]["stage"] == "egg" and v["findings"][2]["hits"] == ["validation"])
    egg = apply("What if we tried a weather signal? Maybe it could predict the open. I want to wonder about it.")
    ok["planted pure speculation is EGG and lacks code/data to become larva"] = (
        egg["stats"]["stage"] == "egg" and "code" in egg["stats"]["lacks"])
    lar = apply("Draft sketch of detector.py; wrote the function and ran it on the csv bars, output looks odd.")
    ok["planted draft with code and a first run is LARVA"] = lar["stats"]["stage"] == "larva"
    pup = apply("The module passes its selftest, the holdout backtest replicated, and it was merged on main.")
    ok["planted tested + validated + landed is PUPA with adult lacks listed"] = (
        pup["stats"]["stage"] == "pupa" and "live" in pup["stats"]["lacks"])
    sk = apply("It is live and scheduled hourly, users rely on it. We wrote the script.")
    ok["planted live-but-untested is flagged SKIPPED pupa"] = "pupa" in sk["stats"]["skipped"]
    ok["plan kind is read as one text"] = apply(PROBES["plan"])["kind"] == "plan"
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("life-stage", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
