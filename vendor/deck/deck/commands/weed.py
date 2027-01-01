"""deck weed: notes shown N+ times (5) and never opened; --yes (Max) archives them

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed4.py',)


def weed(a, as_json):
    from deck.see import insight
    from deck.remember import memory
    yes = _bool(a, "--yes")
    keys = insight.weed(core.state(), int(_flag(a, "--shown", 5)))
    if not yes:
        print(("weed (shown, never opened): " + ", ".join(keys) + "  (the user: --yes archives them)") if keys else "nothing to weed")
        return 0
    if _max_only("weed --yes"):
        return 2
    for k in keys:
        core.change("note_tag", key=k, add=[memory.ARCHIVED])
    print(f"archived {len(keys)}" + (f": {', '.join(keys)}" if keys else ""))
    return 0


run = weed
