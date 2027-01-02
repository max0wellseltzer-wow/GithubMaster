"""deck scoreboard: the week in numbers: tasks, steps, runs, decisions, notes, refusals

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed5.py',)


def scoreboard(a, as_json):
    from deck.see import insight
    r = insight.scoreboard(core.state(), float(_flag(a, "--days", 7)))
    if as_json:
        _json(r)
        return 0
    print(f"SCOREBOARD, last {r['days']:g} days")
    print(f"  tasks done {r['tasks_done']} | steps ticked {r['steps_ticked']} | runs passed {r['runs_passed']}/{r['runs']}")
    print(f"  decisions {r['decisions']} | notes written {r['notes_written']} | reopened {r['reopened']} | refusals {r['refusals']}")
    return 0


run = scoreboard
