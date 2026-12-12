"""omniscient_narrator - the narrator who sees every head: tabulate which actor knows which artifact after each step
of a plan, flag a step whose actor uses an artifact nobody handed them, and list who ends the plan in the dark
(backs the omniscient-narrator skill).

Actors: a 'Name: step' prefix, or a leading capitalised word that is not a verb; otherwise 'doer'.
Artifacts: the content words a step makes. Hand-offs: tell/send/post/share/notify/email/hand/report/show ... to X.

    python omniscient_narrator.py <plan file|steps> [--json]
    python omniscient_narrator.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, view, words  # noqa: E402

KINDS = {"plan"}
HANDOFF = {"tell", "send", "post", "share", "notify", "email", "hand", "report", "show", "brief", "message", "ping"}
ACTORS = {"max", "claude", "cron", "cloud", "scheduler", "reviewer", "user", "session", "builder", "ci"}
VAGUE = {"result", "results", "output", "it", "change", "this", "that", "answer", "outcome"}


def parse(step: str):
    m = re.match(r"^\s*([A-Z][\w\- ]{0,30}?)\s*:\s*(.+)$", step)
    if m:
        actor, body = m.group(1).strip(), m.group(2)
    else:
        parts = step.split(None, 1)
        actor, body = ("doer", step)
        if len(parts) == 2 and parts[0][:1].isupper() and parts[0].lower() in ACTORS:
            actor, body = parts[0], parts[1]
    ws = words(body)
    verb = ws[0] if ws else ""
    recipient = None
    if verb in HANDOFF:
        cap = re.findall(r"\b([A-Z][a-z]+)\b", body)
        to = re.search(r"\bto\s+([A-Za-z]+)", body)
        recipient = (cap[0] if cap else None) or (to.group(1) if to else None)
    nouns = [w for w in ws[1:] if w not in STOP and len(w) > 2 and (recipient is None or w != recipient.lower())]
    return actor, verb, recipient, nouns


def apply(subject, kind=None, **opts) -> dict:
    kind, steps = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"omniscient-narrator reads a plan (step list), not {kind}")
    if not steps:
        raise ValueError("empty plan")
    knows, maker, findings, gaps, last_art = {}, {}, [], 0, set()
    for i, st in enumerate(steps, 1):
        actor, verb, rcpt, nouns = parse(st)
        mine = knows.setdefault(actor, set())
        used = {w for w in nouns if w not in VAGUE}
        if any(w in VAGUE for w in nouns):
            used |= last_art                               # 'the result' = what the previous step made
        for w in sorted(used):
            if w in maker and maker[w] != actor and w not in mine:
                gaps += 1
                findings.append({"what": f"step {i} GAP: {actor} uses '{w}' made by {maker[w]} and never handed over",
                                 "step": i, "actor": actor, "artifact": w, "maker": maker[w]})
        for w in used:
            maker.setdefault(w, actor)
        mine |= used
        if rcpt:
            knows.setdefault(rcpt, set()).update(used)
        last_art = used or last_art
        findings.append({"what": f"step {i} [{actor}] {st}" + (f" -> {rcpt} now knows {sorted(used)}" if rcpt else ""),
                         "step": i, "actor": actor, "handoff_to": rcpt, "known_after": {a: len(k) for a, k in knows.items()}})
    total = set(maker)
    dark = {a: sorted(total - k) for a, k in knows.items() if total - k}
    for a, missing in sorted(dark.items()):
        findings.append({"what": f"END {a} knows {len(total) - len(missing)}/{len(total)} artifacts; never sees: "
                                 + ", ".join(missing[:8]), "actor": a, "dark": missing})
    solo = sorted(w for w in total if sum(w in k for k in knows.values()) == 1)
    summary = (f"{len(knows)} actor(s) over {len(steps)} steps; {gaps} step(s) use knowledge never handed over; "
               f"{len(solo)}/{len(total)} artifacts known by one actor only")
    return view("omniscient-narrator", kind, findings, summary, actors=sorted(knows), gaps=gaps,
                single_holder=len(solo), artifacts=len(total))


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["plan"])
    ok["probe plan: two actors (doer and Max) with a hand-off at step 6"] = (
        v["stats"]["actors"] == ["Max", "doer"] and any(f.get("handoff_to") == "Max" for f in v["findings"]))
    end = [f for f in v["findings"] if f["what"].startswith("END Max")]
    ok["probe plan: Max ends the plan never seeing the cache or the screener"] = (
        bool(end) and "cache" in end[0]["dark"] and "screener" in end[0]["dark"])
    gap = apply(["Claude: build the risk report", "Max: approve the risk report"])
    ok["planted gap: Max approves a report nobody sent him"] = gap["stats"]["gaps"] >= 1 and any(
        f.get("artifact") == "report" and f.get("actor") == "Max" for f in gap["findings"])
    fixed = apply(["Claude: build the risk report", "Claude: send the risk report to Max", "Max: approve the risk report"])
    ok["planted hand-off closes the gap"] = fixed["stats"]["gaps"] == 0
    ok["'Name: step' prefix names the actor"] = parse("Cloud: fetch the bars")[0] == "Cloud"
    ok["'the result' resolves to the previous step's artifact"] = "main" in [
        f for f in v["findings"] if f.get("handoff_to") == "Max"][0]["what"]
    refused = []
    for bad in (PROBES["text"], PROBES["series"], []):
        try:
            apply(bad)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (text, series, empty plan) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("omniscient-narrator", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
