"""deck mm: the weekly look back: reopened, andon, holds, failed runs, revoked (M&M)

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
COVERED_BY = ('tests/test_xbreed4.py',)


def mm(a, as_json):
    from deck.see import insight
    r = insight.mm(core.state(), float(_flag(a, "--days", 7)))
    if as_json:
        _json(r)
        return 0
    print(f"M&M, last {r['days']:g} days")
    for k in ("reopened", "andon", "holds", "revoked", "kaizen"):
        if r[k]:
            print(f"{k.upper()}:")
            print("\n".join("  " + x for x in r[k][-8:]))
    if r["failed_count"]:
        print(f"FAILED RUNS: {r['failed_count']} ({', '.join(r['failed_runs'])})")
    if not any(r[k] for k in ("reopened", "andon", "holds", "revoked", "kaizen", "failed_count")):
        print("nothing went wrong that Deck saw")
    return 0


run = mm
