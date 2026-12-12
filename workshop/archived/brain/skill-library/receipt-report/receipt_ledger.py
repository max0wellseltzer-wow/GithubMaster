"""Render and lint the receipt-report ledger: honest first line, item | state | proof table, the four looks, NOT RUN.

Input is a dict (or JSON file) {"items": [{"item": str, "state": "DONE|RUNNING|BLOCKED|NOT STARTED", "proof": str}],
"looks": {"max messages": str, "mailbox and branches": str, "git and tests": str, "running jobs": str},
"not_run": [str], "handoff": [str]}. The tool computes the first line from the states (it is "Done" only when every
item is DONE), renders the markdown ledger, and lists problems: a state word that is not one of the four, a DONE with
no proof (no commit id, test count or receipt), a RUNNING with no way to see it, a BLOCKED that names no one, a missing
look, an empty NOT RUN section, and a report longer than one screen (40 lines).

Usage:
    python receipt_ledger.py report.json        # prints the report, then PROBLEMS; exit 1 if any
    python receipt_ledger.py --selftest
Library:
    from receipt_ledger import render, lint
"""
import json
import re
import sys

STATES = ("DONE", "RUNNING", "BLOCKED", "NOT STARTED")
LOOKS = ("max messages", "mailbox and branches", "git and tests", "running jobs")
SCREEN_LINES = 40
# a DONE proof must contain a commit-ish hash, a test/receipt count, or a receipt/file reference
_PROOF = re.compile(r"\b[0-9a-f]{7,40}\b|\b\d+\s*(?:/\s*\d+\s*)?(?:tests?|passed|checks?|PASS)\b|receipt|\.\w{1,5}\b",
                    re.IGNORECASE)


def first_line(items):
    open_items = [i for i in items if i.get("state") != "DONE"]
    if not items:
        return "Not done: the ledger is empty"
    if not open_items:
        return "Done"
    first = open_items[0]
    more = "" if len(open_items) == 1 else " (+%d more open)" % (len(open_items) - 1)
    return "Not done: %s is %s%s" % (first.get("item", "?"), str(first.get("state", "?")).lower(), more)


def lint(report):
    probs = []
    items = report.get("items", [])
    for it in items:
        name, state, proof = it.get("item", "?"), it.get("state"), (it.get("proof") or "").strip()
        if state not in STATES:
            probs.append("%s: state %r is not one of %s" % (name, state, "/".join(STATES)))
            continue
        if state == "DONE" and not _PROOF.search(proof):
            probs.append("%s: DONE without a receipt (commit id, test count, receipt or file)" % name)
        if state == "RUNNING" and not proof:
            probs.append("%s: RUNNING without how to see it" % name)
        if state == "BLOCKED" and not proof:
            probs.append("%s: BLOCKED without naming on whom" % name)
    looks = {k.lower(): v for k, v in (report.get("looks") or {}).items()}
    for look in LOOKS:
        if not str(looks.get(look, "")).strip():
            probs.append("look missing: %s (print what it found, even 'nothing')" % look)
    if not report.get("not_run"):
        probs.append("NOT RUN section is empty (say what was not run, or 'nothing skipped')")
    if len(render(report).splitlines()) > SCREEN_LINES:
        probs.append("report longer than one screen (%d lines); move details to a dated file" % SCREEN_LINES)
    return probs


def render(report):
    items = report.get("items", [])
    out = [first_line(items), "", "| item | state | proof |", "|---|---|---|"]
    for it in items:
        out.append("| %s | %s | %s |" % (it.get("item", "?"), it.get("state", "?"), (it.get("proof") or "-")))
    out.append("")
    looks = {k.lower(): v for k, v in (report.get("looks") or {}).items()}
    out.append("Four looks: " + "; ".join("%s: %s" % (k, looks.get(k, "NOT LOOKED")) for k in LOOKS))
    out.append("Not run: " + ("; ".join(report.get("not_run") or []) or "-"))
    for h in report.get("handoff") or []:
        out.append("- Max: " + h)
    return "\n".join(out)


def _selftest():
    ok = True

    def check(cond, desc):
        nonlocal ok
        print(("PASS " if cond else "FAIL ") + desc)
        ok = ok and bool(cond)

    looks = {k: "nothing new" for k in LOOKS}
    good = {"items": [{"item": "parser", "state": "DONE", "proof": "commit a1b2c3d, 14 tests"},
                      {"item": "backfill", "state": "RUNNING", "proof": "python tools/jobs.py"}],
            "looks": looks, "not_run": ["full check not run"], "handoff": ["approve delete list"]}
    check(lint(good) == [], "a complete ledger has no problems")
    check(render(good).splitlines()[0] == "Not done: backfill is running", "first line says not done while RUNNING")
    all_done = dict(good, items=[good["items"][0]])
    check(render(all_done).splitlines()[0] == "Done", "first line says Done only when every item is DONE")
    bad = {"items": [{"item": "x", "state": "DONE", "proof": "looks good"},
                     {"item": "y", "state": "mostly done", "proof": ""},
                     {"item": "z", "state": "BLOCKED", "proof": ""}],
           "looks": {"git and tests": "clean"}, "not_run": []}
    p = lint(bad)
    check(any("x: DONE without a receipt" in s for s in p), "catches a DONE with no receipt")
    check(any("'mostly done' is not one of" in s for s in p), "catches a line with no allowed state word")
    check(any("z: BLOCKED without" in s for s in p), "catches a BLOCKED that names no one")
    check(sum(s.startswith("look missing") for s in p) == 3, "catches the three missing looks")
    check(any("NOT RUN" in s for s in p), "catches an empty NOT RUN section")
    long = dict(good, items=[{"item": "i%d" % i, "state": "DONE", "proof": "receipt r%d" % i} for i in range(50)])
    check(any("one screen" in s for s in lint(long)), "catches a report longer than one screen")
    return ok


def main(argv):
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    with open(argv[0], encoding="utf-8") as f:
        report = json.load(f)
    print(render(report))
    probs = lint(report)
    print("\nPROBLEMS:" if probs else "\nPROBLEMS: none")
    for p in probs:
        print("- " + p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
