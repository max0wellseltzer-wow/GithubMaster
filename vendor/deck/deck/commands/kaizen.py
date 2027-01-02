"""deck kaizen: a process fix noticed while working; the list of them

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
COVERED_BY = ('tests/test_xbreed4.py',)


def kaizen(a, as_json):
    s = core.state()
    if a:
        print(core.change("log_add", who=_who(), text="kaizen: " + " ".join(a)))
        return 0
    rows = [x for x in s["log"] if x["text"].startswith("kaizen: ")]
    print("\n".join(f"{x['t'][:10]} {x['who']}: {x['text'][8:]}" for x in rows) or "no kaizen lines (deck kaizen TEXT)")
    return 0


run = kaizen
