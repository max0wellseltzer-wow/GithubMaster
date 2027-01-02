"""deck audit: double entry: each ticked step and its evidence (runs, edits, log lines)

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def audit(a, as_json):
    from deck.see import insight
    s = core.state()
    t = _task_or_active(s, a)
    rows = insight.audit(s, t)
    if as_json:
        _json([{"step": n, "text": x, "evidence": e} for n, x, e in rows])
        return 0
    for n, x, e in rows:
        print(f"{'ok ' if e else 'NO '} {n}. {x[:60]}  " + (", ".join(e) if e else "ticked with no evidence Deck saw"))
    print("" if rows else f"{t['id']}: no ticked steps", end="\n" if not rows else "")
    return 0 if all(e for _, _, e in rows) else 1


run = audit
