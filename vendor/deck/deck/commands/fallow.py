"""deck fallow: projects nobody touched in N weeks (4)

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
EXAMPLES = [([], "fallow")]
COVERED_BY = ()


def fallow(a, as_json):
    from deck.see import insight
    rows = insight.fallow(core.state(), float(_flag(a, "--weeks", 4)))
    if as_json:
        _json([{"project": p, "last": l, "open": n} for p, l, n in rows])
        return 0
    for p, l, n in rows:
        print(f"{p:<16} last touched {l[:10] or 'never'}  {n} open task(s)")
    if not rows:
        print("no fallow projects")
    return 0


run = fallow
