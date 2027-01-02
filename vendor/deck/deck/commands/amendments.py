"""deck amendments: every config change, who and when (DECK_HOME/amendments.jsonl)

Tests that run it: COVERED_BY."""
import json  # noqa: F401

from deck.base import args as deck_args
from deck.base import store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed3.py',)


def amendments(a, as_json):
    n = int(a[0]) if a and a[0].isdigit() else 15
    rows = []
    try:
        with open(store.path("amendments.jsonl"), encoding="utf-8") as f:
            rows = [json.loads(x) for x in f if x.strip()][-n:]
    except (OSError, ValueError):
        pass
    if as_json:
        _json(rows)
        return 0
    for r in rows:
        print(f"{r['t']} {r['who']}: {r['key']} {json.dumps(r.get('old'))} -> {json.dumps(r.get('new'))}")
    if not rows:
        print("no config changes recorded yet")
    return 0


run = amendments
