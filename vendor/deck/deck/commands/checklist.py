"""deck checklist: surgical time-out before work: everything that must be true, in one breath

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
JOB = "step"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed3.py',)


def checklist(a, as_json):
    from deck.see import insight
    s = core.state(max_age=60)
    t = _task_or_active(s, a)
    rows = insight.checklist(s, t)
    if as_json:
        _json([{"ok": o, "item": c} for o, c in rows])
    else:
        print(f"TIME-OUT {t['id']} {t['title']}")
        print("\n".join(f" [{'x' if o else ' '}] {c}" for o, c in rows))
    return 0 if all(o for o, _ in rows) else 1


run = checklist
