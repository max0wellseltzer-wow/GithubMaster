"""deck tides: log activity by UTC hour: high and low tide

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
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
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed7.py',)


def tides(a, as_json):
    from deck.see import insight
    rows = insight.tides(core.state(), float(_flag(a, "--days", 14)))
    if as_json:
        _json(dict(rows))
        return 0
    top = max(n for _, n in rows) or 1
    for h, n in rows:
        print(f"{h:02d}:00 UTC {'#' * round(20 * n / top):<20} {n}")
    low = [f"{h:02d}" for h, n in rows if n == min(x for _, x in rows)]
    print("low tide: " + ", ".join(low[:8]) + " UTC")
    return 0


run = tides
