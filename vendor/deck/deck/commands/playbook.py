"""deck playbook: flows ranked by done, reopened, lead time, gate pass rate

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


def playbook(a, as_json):
    from deck.see import insight
    rows = insight.playbook(core.state())
    if as_json:
        _json(rows)
        return 0
    for r in rows:
        print(f"{r['flow']:<18} {r['tasks']:>3} tasks {r['done']:>3} done {r['reopened']:>2} reopened  lead "
              + (f"{r['lead_h']} h" if r["lead_h"] is not None else "-") + "  gate "
              + (f"{int(r['gate_pass'] * 100)}%" if r["gate_pass"] is not None else "-"))
    print("" if rows else "no tasks made from flows yet", end="\n" if not rows else "")
    return 0


run = playbook
