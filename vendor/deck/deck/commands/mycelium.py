"""deck mycelium: unlinked notes that share rare words: candidates for [[links]]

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
EXAMPLES = [([], "notes")]
COVERED_BY = ()


def mycelium(a, as_json):
    from deck.see import insight
    rows = insight.mycelium(core.state(), int(_flag(a, "--min", 2)))
    if as_json:
        _json([{"a": x, "b": y, "shared": w} for x, y, w in rows])
        return 0
    for x, y, w in rows[:20]:
        print(f"{x} <-> {y}: {', '.join(w[:6])}   (link with [[{y}]])")
    if not rows:
        print("no unlinked notes share rare words")
    return 0


run = mycelium
