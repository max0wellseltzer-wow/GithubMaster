"""deck links: a note's [[links]] and backlinks (a [[key]] in a handoff counts as a use)

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed3.py',)


def links(a, as_json):
    from deck.remember import links as lk
    s = core.state()
    if not a or a[0] not in s["notes"]:
        print("deck links KEY (an existing note)")
        return 2
    out_, in_ = lk.of(s["notes"][a[0]]["text"]), lk.backlinks(s, a[0])
    if as_json:
        _json({"links": out_, "backlinks": in_, "missing": [k for k in out_ if k not in s["notes"]]})
        return 0
    print(f"{a[0]} -> " + (", ".join(k + ("" if k in s["notes"] else " (missing)") for k in out_) or "-"))
    print(f"{a[0]} <- " + (", ".join(in_) or "-"))
    return 0


run = links
