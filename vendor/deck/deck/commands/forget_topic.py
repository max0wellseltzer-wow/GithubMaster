"""deck forget-topic: the notes about a dead idea; --yes (Max) archives them all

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
COVERED_BY = ('tests/test_xbreed3.py',)


def forget_topic(a, as_json):
    from deck.see import insight
    from deck.remember import memory
    yes = _bool(a, "--yes")
    if not a:
        print("deck forget-topic WORDS [--yes]")
        return 2
    keys = insight.forget_topic(core.state(), " ".join(a))
    if not yes:
        print(("would archive: " + ", ".join(keys) + "  (the user: --yes)") if keys else "no note matches")
        return 0
    if _max_only("forget-topic --yes"):
        return 2
    for k in keys:
        core.change("note_tag", key=k, add=[memory.ARCHIVED])
    core.change("log_add", who=people.me(), text=f"forgot topic {' '.join(a)[:60]}: {len(keys)} notes archived")
    print(f"archived {len(keys)}: {', '.join(keys)}" if keys else "no note matches")
    return 0


run = forget_topic
