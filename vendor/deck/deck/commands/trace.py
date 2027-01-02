"""deck trace: contact tracing: who edited what between a string's last pass and its break

Moved unchanged from deck/base/extras.py. Its EXAMPLES are its test."""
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
EXAMPLES = [([], "deck trace STRING")]
COVERED_BY = ()


def trace(a, as_json):
    from deck.see import insight
    if not a:
        print("deck trace STRING")
        return 2
    r = insight.trace(core.state(), a[0])
    if as_json:
        _json(r)
        return 0
    if not r["broken"]:
        print(f"{a[0]} has not broken since its last pass")
        return 0
    print(f"{a[0]}: last pass {r['last_ok'] or 'never'}, broke at {r['first_bad']}. Edits in between:")
    for x in r["sessions"]:
        print(f"  {x['sid']} {x['label'] or ''} {x['task'] or '-'}: {', '.join(x['files'])}")
    if not r["sessions"]:
        print("  none Deck saw (the cause is outside Deck's sessions)")
    return 0


run = trace
