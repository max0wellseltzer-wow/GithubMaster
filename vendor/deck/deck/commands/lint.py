"""deck lint: smells in strings: curl|sh, sudo, a lone cd, unfilled {vars}, unconfirmed publish

Moved unchanged from deck/base/extras.py. Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog, people, store
from deck.run import runner  # noqa: F401

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed4.py',)


def lint(a, as_json):
    from deck.see import insight
    strings = runner.all_strings()
    names = a or sorted(strings)
    rows = []
    for n in names:
        if n not in strings:
            print(f"no string {n}")
            return 2
        rows += [(n, i, w) for i, w in insight.lint(strings[n])]
    if as_json:
        _json([{"string": n, "step": i, "smell": w} for n, i, w in rows])
    else:
        print("\n".join(f"{n} step {i}: {w}" if i else f"{n}: {w}" for n, i, w in rows) or "no smells")
    return 1 if rows else 0


run = lint
