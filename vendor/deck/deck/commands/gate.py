"""deck gate: dependencies, done gates, budgets

Tests that run it: COVERED_BY."""
import json  # noqa: F401

from deck.base import args as deck_args
from deck.base import core
from deck.run import runner

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py', 'tests/test_kernel.py', 'tests/test_xbreed.py')


def gate(a, as_json):
    if not a:
        print("deck gate ID STRING | deck gate ID --off")
        return 2
    off = _bool(a, "--off")
    if off and runner.is_agent():
        print("deck gate --off: the user's only (a session does not lower its own bar)")
        return 2
    name = "" if off else (a[1] if len(a) > 1 else "")
    if not off and not name:
        print(json.dumps(core._task(core.state(), a[0]).get("gate") or "no gate"))
        return 0
    if name and name not in runner.all_strings():
        print(f"no string {name}: deck strings")
        return 2
    print(core.change("task_gate", tid=a[0], string=name))
    return 0


run = gate
