"""deck warmup: run the task's gate now and log the baseline before work begins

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
COVERED_BY = ('tests/test_xbreed4.py',)


def warmup(a, as_json):
    s = core.state()
    t = _task_or_active(s, a)
    if not t.get("gate"):
        print(f"{t['id']} has no gate to warm up (deck gate {t['id']} STRING)")
        return 2
    code = runner.run(t["gate"], {}, by=("claude " + _sid()[:8]) if runner.is_agent() else people.me())
    state = {0: "passes", 1: "FAILS", 3: "queued"}.get(code, f"exit {code}")
    core.change("log_add", who=_who(), text=f"{t['id']} warm-up: gate {t['gate']} {state} before work")
    print(f"baseline: {t['gate']} {state} before any change on {t['id']}")
    return 0


run = warmup
