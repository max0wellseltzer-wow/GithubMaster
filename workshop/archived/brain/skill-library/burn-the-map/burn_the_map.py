"""burn_the_map - ignore the plan and list only the actions a log shows were done; with a plan, list the plan steps
that left no trace and the actions nobody planned (backs the burn-the-map skill). OBLITERATE lens.

A line is an ACTION when it is a command ($, >, python, git, ...), carries a done marker ([x], done, landed, PASS,
OK) or a past-tense verb (-ed or an irregular past). It is INTENT when it says will / should / todo / next / plan.
Matching to plan steps is by shared word stems (heuristic).

    python burn_the_map.py --selftest
    python burn_the_map.py <log.txt|text> [--opt plan=PLAN.md] [--json]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "burn-the-map"
KINDS = {"text", "plan"}
CMD = re.compile(r"^\s*(?:\$|>|PS[^>]*>|(?:python|py|git|pip|npm|cd|rm|cp|mv|curl|gh|pytest)\b)", re.I)
DONE = re.compile(r"\[x\]|\b(done|landed|pass(?:ed)?|ok|merged|pushed|shipped|fixed|finished)\b", re.I)
INTENT = re.compile(r"\b(will|should|todo|to do|next|plan(?:ned)? to|going to|must|need to|want(?:s)? to)\b|\[ \]", re.I)
IRREG = set("""ran built wrote made sent got took put came went found saw lost won paid bought sold gave held kept left
read began brought caught drew fell fed fought hid hit hurt knew led lent let met overran rebuilt rewrote rode rose
set shot shut sang sat slept spent split spread stood stole struck swam swept taught told thought threw understood
woke wore withdrew""".split())
NOT_PAST = set("need speed seed feed indeed embed hundred bed red shed bleed breed weed proceed exceed succeed".split())


def _stems(s: str) -> set:
    return {w[:5] for w in words(s) if w not in STOP and len(w) >= 4}


def classify(line: str) -> tuple:
    if CMD.search(line):
        return "action", "command"
    if INTENT.search(line) and not DONE.search(line):
        return "intent", INTENT.search(line).group(0).lower()
    m = DONE.search(line)
    if m:
        return "action", m.group(0).lower()
    for w in words(line):
        if w in IRREG or (w.endswith("ed") and len(w) > 4 and w not in NOT_PAST):
            return "action", w
    return "other", ""


def apply(subject, kind=None, plan=None, **opts) -> dict:
    kd, value = load_subject(subject, kind)
    if kd not in KINDS:
        raise ValueError(f"burn-the-map reads a log (text or lines), not {kd}")
    if kd == "plan":
        lines = list(value)
    else:
        raw = [ln.strip() for ln in str(value).splitlines() if ln.strip()]
        lines = raw if len(raw) > 1 else sentences(str(value))
    if not lines:
        raise ValueError("empty log")
    tagged = [(ln,) + classify(ln) for ln in lines]
    acts = [(ln, cue) for ln, c, cue in tagged if c == "action"]
    intents = [ln for ln, c, _ in tagged if c == "intent"]
    f = [{"what": f"done ({cue}): {ln[:140]}", "action": ln} for ln, cue in acts]
    stats = {"actions": len(acts), "intents": len(intents), "lines": len(lines)}
    if plan:
        p = Path(str(plan))
        ptxt = p.read_text(encoding="utf-8", errors="replace") if len(str(plan)) < 400 and p.is_file() else str(plan)
        _, steps = load_subject(ptxt, "plan")
        used = set()
        traced = 0
        for st in steps:
            hit = [i for i, (ln, _) in enumerate(acts) if _stems(ln) & _stems(st)]
            used.update(hit)
            traced += bool(hit)
            if not hit:
                f.append({"what": f"no trace in the log: planned '{st}'", "untraced": st})
        for i, (ln, _) in enumerate(acts):
            if i not in used:
                f.append({"what": f"unplanned action: {ln[:140]}", "unplanned": ln})
        stats.update(plan_steps=len(steps), traced=traced,
                     untraced=[x["untraced"] for x in f if "untraced" in x],
                     unplanned=[x["unplanned"] for x in f if "unplanned" in x])
    summary = (f"the log shows {len(acts)} actions taken; {len(intents)} of {len(lines)} lines are still intent"
               + (f"; {stats['traced']} of {stats['plan_steps']} plan steps traced" if plan else ""))
    return view(NAME, kd, f, summary, **stats)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"])
    ok["probe text: 'The data came from TradingView' is an action (irregular past)"] = any(
        "TradingView" in x.get("action", "") for x in p["findings"])
    ok["probe text: 'We will obviously launch' is intent, not action"] = not any(
        "launch" in x.get("action", "") for x in p["findings"]) and p["stats"]["intents"] >= 1
    log = ("$ python -B screener/refresh.py --cache\nrebuilt the cache in 41 min\nTODO score the forward record\n"
           "fixed the CRLF bug in tests.json\n[x] tell Max the result")
    plan = "- rebuild the cache\n- score the forward record\n- tell Max the result"
    q = apply(log, plan=plan)
    ok["planted log: 4 actions, 1 intent"] = q["stats"]["actions"] == 4 and q["stats"]["intents"] == 1
    ok["planted: 'score the forward record' has no trace (only a TODO)"] = q["stats"]["untraced"] == ["score the forward record"]
    ok["planted: the CRLF fix is an unplanned action"] = any("CRLF" in u for u in q["stats"]["unplanned"])
    ok["'need' and 'speed' are not past tense"] = classify("we need more speed")[0] == "other"
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
