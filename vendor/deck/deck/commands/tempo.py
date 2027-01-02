"""deck tempo: step ticks per day; flags a slowing beat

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
EXAMPLES = [([], "   0")]
COVERED_BY = ()


def tempo(a, as_json):
    from deck.see import insight
    r = insight.tempo(core.state(), int(_flag(a, "--days", 7)))
    if as_json:
        _json(r)
        return 0
    for d, n in r["days"].items():
        print(f"{d}  {'|' * n} {n}")
    print(f"median {r['median']} ticks/day" + ("; SLOWING: today is under half of it" if r["slowing"] else ""))
    return 0


run = tempo
