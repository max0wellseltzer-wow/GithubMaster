"""deck tag: snapshot the state; what moved since a snapshot

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401
from deck.base.extras import _tagdir

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def tag(a, as_json):
    import re as _re
    if not a or not _re.fullmatch(r"[\w.-]+", a[0]):
        print("deck tag NAME (letters, digits, . _ -)")
        return 2
    store._write_json(os.path.join(_tagdir(), a[0] + ".json"), core.state())
    print(f"tagged {a[0]} at rev {core.state()['rev']}; later: deck diff {a[0]}")
    return 0


run = tag
