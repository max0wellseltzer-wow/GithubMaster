"""deck rail: started tasks with time on the rail, oldest first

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


def rail(a, as_json):
    from deck.see import insight
    rows = insight.rail(core.state())
    if as_json:
        _json([{"task": t["id"], "minutes": m, "done": d, "steps": n} for t, m, d, n in rows])
        return 0
    for t, m, d, n in rows:
        print(f"{t['id']:>5} {m // 60:>3}h{m % 60:02d}  {d}/{n}  {t['status']:<6} {t['title'][:50]}")
    if not rows:
        print("the rail is empty")
    return 0


run = rail
