"""deck grow: the seed bank: ideas kept dormant, grown into tasks

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def grow(a, as_json):
    from deck.work import flows
    fl = _flag(a, "--flow", "")
    if not a:
        print("deck grow SID [--flow F]")
        return 2
    x = next((y for y in core.state().get("seeds") or [] if y["id"].upper() == a[0].upper()), None)
    if not x:
        print(f"no seed {a[0]}")
        return 2
    steps = list(flows.get(fl).get("steps", [])) if fl else []
    print(core.change("task_add", title=x["text"][:120], steps=steps, flow=fl))
    core.change("seed_drop", sid=x["id"])
    return 0


run = grow
