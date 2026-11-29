"""sequel_view - list second-order consequences after a plan's last step (backs the sequel-view skill).

Each step is parsed into verb + object (first word, then the content words after it). The verb's class (fetch, build,
run, land, tell, delete, schedule, money) carries the second-order effects that class tends to set off. Effects are
filled in with the step's object. It also traces artifacts: an object made by one step and named by no later step
outlives the plan with no consumer. The verb table is heuristic.

    python sequel_view.py <plan file|"- step\\n- step"> [--json]
    python sequel_view.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view, words  # noqa: E402

KINDS = {"plan"}
CLASSES = {
    "fetch": ({"download", "fetch", "pull", "scrape", "harvest", "import", "collect"},
              ["{o} starts going stale the moment it lands and needs a refresh schedule",
               "every rerun grows storage and the upstream source can change terms or revise history"]),
    "build": ({"build", "rebuild", "compile", "generate", "create", "write", "make", "add"},
              ["{o} now needs an owner, versioning and maintenance",
               "consumers that read the old {o} may silently get the new format"]),
    "run": ({"run", "execute", "score", "compute", "backtest", "test", "train", "fit", "evaluate"},
            ["the result invites reruns with tweaked settings, each one a hidden selection cost",
             "{o} becomes a recurring compute and attention cost"]),
    "land": ({"land", "merge", "push", "deploy", "commit", "ship", "release", "publish", "upload"},
             ["others build on {o}; reverting it gets costlier every day",
              "a defect in {o} spreads to every clone and branch"]),
    "tell": ({"tell", "send", "post", "announce", "report", "email", "share", "notify", "show"},
             ["the audience acts on {o} and cannot un-hear it",
              "{o} draws follow-up questions and sets an expectation of repeat updates"]),
    "delete": ({"delete", "remove", "drop", "retire", "kill", "purge", "prune", "overwrite"},
               ["{o} cannot be recovered without an archive",
                "anything that still references {o} breaks silently"]),
    "schedule": ({"schedule", "register", "automate", "cron", "enable", "start"},
                 ["{o} keeps running unattended, so failures go unnoticed",
                  "{o} consumes capacity every cycle and competes with other jobs"]),
    "money": ({"buy", "sell", "trade", "pay", "fund", "subscribe", "bet"},
              ["capital is committed to {o} and exiting has a cost",
               "{o} creates a position others can trade against"]),
}


def parse(step: str) -> tuple:
    ws = words(step)
    verb = ws[0] if ws else ""
    obj = [w for w in ws[1:] if w not in STOP]
    return verb, obj


def apply(subject, kind=None, **opts) -> dict:
    k, steps = load_subject(subject, kind)
    if k not in KINDS or len(steps) < 2:
        raise ValueError(f"sequel-view needs a plan of 2+ steps, got {k}")
    findings, classes, parsed = [], {}, [parse(s) for s in steps]
    for i, (s, (verb, obj)) in enumerate(zip(steps, parsed)):
        o = " ".join(obj) or "the result"
        cls = next((c for c, (vs, _) in CLASSES.items() if verb in vs), None)
        effects = CLASSES[cls][1] if cls else ["the state after '{s}' becomes the baseline later work silently assumes"]
        classes[cls or "other"] = classes.get(cls or "other", 0) + 1
        for e in effects:
            findings.append({"what": f"after step {i + 1} ({verb} {o}) -> {e.format(o=o, s=s)}", "step": i + 1,
                             "class": cls or "other", "order": 2})
    dangling = []
    for i, (verb, obj) in enumerate(parsed):
        head = obj[-1] if obj else None
        later = {w for _, o in parsed[i + 1:] for w in o}
        if head and head not in later:
            dangling.append(head)
            findings.append({"what": f"'{head}' (step {i + 1}) outlives the plan - no later step consumes it",
                             "step": i + 1, "class": "dangling", "order": 2})
    irreversible = classes.get("land", 0) + classes.get("delete", 0) + classes.get("tell", 0)
    summary = (f"{len(steps)} steps -> {sum(1 for f in findings if f['class'] != 'dangling')} second-order effects, "
               f"{irreversible} one-way step(s), {len(dangling)} artifact(s) with no consumer: {', '.join(dangling)}")
    return view("sequel-view", k, findings, summary, classes=classes, dangling=dangling, irreversible=irreversible)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["plan"])
    ok["probe: land step classed land, tell step classed tell"] = (
        any(f["class"] == "land" and f["step"] == 5 for f in v["findings"])
        and any(f["class"] == "tell" and f["step"] == 6 for f in v["findings"]))
    ok["probe: the forward record and the result have no consumer"] = {"record", "result"} <= set(v["stats"]["dangling"])
    p = apply(["delete the old cache", "rebuild the cache", "tell Max"])
    ok["planted delete gives an unrecoverable effect"] = any("cannot be recovered" in f["what"] for f in p["findings"])
    ok["planted consumed artifact is not dangling (cache used by step 2)"] = (
        not any(f["class"] == "dangling" and f["step"] == 1 for f in p["findings"]))
    ok["unknown verb falls back to the baseline effect"] = any(
        "baseline" in f["what"] for f in apply(["ponder the idea", "ship the idea"])["findings"])
    ok["irreversible count = land + delete + tell"] = p["stats"]["irreversible"] == 2
    try:
        apply(PROBES["series"])
        ok["planted bad input (a series) is refused"] = False
    except ValueError:
        ok["planted bad input (a series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli("sequel-view", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
