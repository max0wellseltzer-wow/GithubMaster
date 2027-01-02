"""deck shipped: last mile: committed, pushed, tracked

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed4.py',)


def shipped(a, as_json):
    from deck.see import insight
    rows = insight.shipped(os.path.abspath(_flag(a, "--dir", os.getcwd())))
    if as_json:
        _json([{"ok": o, "check": c} for o, c in rows])
    else:
        print("\n".join(f"{'ok ' if o else 'NO '} {c}" for o, c in rows))
    return 0 if all(o for o, _ in rows) else 1


run = shipped
