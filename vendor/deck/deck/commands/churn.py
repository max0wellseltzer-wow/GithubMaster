"""deck churn: lines added and removed per day: deletion counts as progress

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
EXAMPLES = [([], "lines moved")]
COVERED_BY = ()


def churn(a, as_json):
    from deck.see import insight
    r = insight.churn(os.path.abspath(_flag(a, "--dir", os.getcwd())), float(_flag(a, "--days", 7)))
    if as_json:
        _json(r)
        return 0
    for x in r["days"]:
        print(f"{x['day']}  +{x['added']:<6} -{x['removed']:<6} {x['commits']} commit(s)")
    print(f"total +{r['added']} -{r['removed']}: {r['added'] + r['removed']} lines moved, removed ones count too")
    return 0


run = churn
