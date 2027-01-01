"""deck watershed: the tests that change in the same commits as FILE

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
EXAMPLES = [([], "deck watershed FILE")]
COVERED_BY = ()


def watershed(a, as_json):
    from deck.see import insight
    if not a:
        print("deck watershed FILE [--dir D]")
        return 2
    rows = insight.watershed(os.path.abspath(_flag(a, "--dir", os.getcwd())), a[0])
    if as_json:
        _json([{"test": f, "commits": n} for f, n in rows])
        return 0
    for f, n in rows[:15]:
        print(f"{n:>4}  {f}")
    if not rows:
        print(f"no test changed with {a[0]} in recent commits")
    return 0


run = watershed
