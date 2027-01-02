"""deck duck: rubber duck: say the stuck point; Deck logs it and shows what it already knows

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


def duck(a, as_json):
    from deck.see import insight
    if not a:
        print("deck duck TEXT: say what is stuck")
        return 2
    text = " ".join(a)
    core.change("log_add", who=_who(), text=f"duck: {text[:200]}")
    rows = insight.duck(core.state(), text)
    if as_json:
        _json(rows)
    else:
        print("said. What Deck already knows about it:" if rows else "said. Deck knows nothing about it: ask the user.")
        print("\n".join("  " + r for r in rows)) if rows else None
    return 0


run = duck
