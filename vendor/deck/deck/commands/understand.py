"""deck understand: reverse brief: say what you think you are doing; Deck checks it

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
COVERED_BY = ('tests/test_xbreed3.py',)


def understand(a, as_json):
    from deck.see import insight
    if not a:
        print("deck understand TEXT: what you think you are doing, in a line")
        return 2
    rows = insight.understand(core.state(), _flag(a, "--session") or _sid(), " ".join(a))
    if as_json:
        _json([{"ok": o, "check": c} for o, c in rows])
    else:
        print("\n".join(f"{'ok ' if o else 'NO '} {c}" for o, c in rows))
    return 0 if all(o for o, _ in rows) else 1


run = understand
