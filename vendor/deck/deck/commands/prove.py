"""deck prove: check every note's proof and pointers again; say which notes changed state and which are wrong

  deck prove                 each proving command older than its half-life is run again, each `file:line` and
                             commit a note names is followed through git; one line per note that changed state
  deck prove KEY...          those notes, their commands run again whatever their age
  deck prove history [KEY]   every recorded change of state (DECK_HOME/memory.chain.jsonl), oldest first
  deck prove verify          the chain's hashes, re-computed
Exit 1 when a note is wrong or the chain is broken. It edits no note: a wrong note is a session's or the user's to fix
(deck note KEY NEW TEXT --because WHY, deck review KEY gone). How states are worked out: deck/remember/proof.py.
"""
import os

from deck.base import args
from deck.base import core

USAGE = "[KEY... | history [KEY] | verify] [--json]"
JOB = "remember"
TOOL = None  # no MCP tool: only a person or a session at this machine's shell makes a stored command run
EXAMPLES = [([], "0 notes checked"), (["verify"], "chain"), (["history"], "no change of state")]


def run(a: list, as_json: bool) -> int:
    from deck.remember import proof, review
    if a[:1] == ["verify"]:
        ok, n, _head, why = proof.verify()
        print(f"memory chain: {n} lines, " + ("every hash holds" if ok else f"BROKEN: {why}"))
        return 0 if ok else 1
    if a[:1] == ["history"]:
        rows = proof.history(a[1] if len(a) > 1 else "")
        if as_json:
            args.out_json(rows)
            return 0
        for r in rows:
            print(f"{r['key']}: {r['was']} -> {r['now']}" + (f" ({r['why']})" if r.get("why") else ""))
        if not rows:
            print("no change of state recorded")
        return 0
    s = core.state()
    missing = [k for k in a if k not in s["notes"]]
    if missing:
        print("no note " + ", ".join(missing))
        return 2
    try:
        r = proof.sweep(s, os.getcwd(), a or None, by=args.who())
    except ValueError as e:  # a broken chain: nothing is appended under a break
        print(f"deck prove: {e}")
        return 1
    if as_json:
        args.out_json({**r, "wrong": [{"key": k, "why": w} for k, w in r["wrong"]]})
        return 1 if r["wrong"] else 0
    c = r["counts"]
    print(f"{r['checked']} notes checked: {c['proven']} proven, {c['stale']} stale, {c['wrong']} wrong, "
          f"{c['unproven']} unproven; {r['ran']} command{'s' if r['ran'] != 1 else ''} run")
    for x in r["changed"]:
        print(f"  {x['key']}: {x['was']} -> {x['now']}" + (f" ({x['why']})" if x.get("why") else ""))
    for k, why in r["wrong"]:
        print(f"WRONG {k}: {why}  (deck get {k}; fix it with deck note {k} NEW TEXT --because WHY, or deck review {k} gone)")
    due = review.due(s)
    if due:
        print(f"{len(due)} note{'s' if len(due) != 1 else ''} due for a look by a person or a session: deck review")
    return 1 if r["wrong"] else 0
