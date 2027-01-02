"""deck splits: minutes per step across the flow's tasks: median and best

Moved unchanged from deck/base/extras.py. Its EXAMPLES are its test."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "deck splits FLOW")]
COVERED_BY = ()


def splits(a, as_json):
    from deck.see import insight
    if not a:
        print("deck splits FLOW")
        return 2
    rows = insight.splits(core.state(), a[0])
    if as_json:
        _json([dict(zip(("step", "text", "median_min", "best_min", "runs"), r)) for r in rows])
        return 0
    for n, tx, med, best, k in rows:
        print(f"{n:>2}. {tx[:60]:<60} median {med:>6} min  best {best:>6}  ({k})")
    if not rows:
        print(f"no timed steps yet for flow {a[0]} (steps ticked from now on carry their time)")
    return 0


run = splits
