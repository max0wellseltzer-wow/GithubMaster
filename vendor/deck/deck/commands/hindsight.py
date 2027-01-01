"""deck hindsight: what a failed or parked attempt did achieve, saved as a note recall offers

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def hindsight(a, as_json):
    from deck.remember import memory
    s = core.state()
    if not a:
        print("deck hindsight ID [TEXT]")
        return 2
    t = core._task(s, a[0])
    files = [f for f, e, _ in memory.task_files(s, t["id"], 8) if e]
    if len(a) == 1:
        done = [x["text"] for x in t.get("steps", []) if x["done"]]
        print(f"{t['id']} ({t['status']}): what did this attempt achieve, as a goal of its own?")
        print("  steps done: " + ("; ".join(done) or "none"))
        print("  files edited: " + (", ".join(files) or "none seen"))
        print(f"  save it: deck hindsight {t['id']} TEXT")
        return 0
    print(core.change("task_hindsight", tid=t["id"], text=" ".join(a[1:]), who=_who(), files=files))
    return 0


run = hindsight
