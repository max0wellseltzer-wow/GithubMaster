"""deck setlist: the ready tasks in order with their timeboxes and a running total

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


def setlist(a, as_json):
    from deck.see import insight
    rows = insight.setlist(core.state(max_age=60))
    if as_json:
        _json([{"id": t["id"], "title": t["title"], "min": m, "total": tot} for t, m, tot in rows])
        return 0
    for t, m, tot in rows:
        print(f"{t['id']:>4} {(f'{m:g}' if m else '?'):>5} min  {(f'{tot:g}' if tot is not None else '?'):>6} total  {t['title']}")
    print("" if rows else "nothing ready", end="\n" if not rows else "")
    if rows and any(m is None for _, m, _ in rows):
        print("? = no timebox (deck timebox ID MIN)")
    return 0


run = setlist
