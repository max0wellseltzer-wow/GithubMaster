"""deck reconcile: done tasks with no commit touching their paths: done on paper only?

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
EXAMPLES = [(["--days", "1"], "done tasks")]
COVERED_BY = ()


def reconcile(a, as_json):
    from deck.see import insight
    root = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    rows = insight.reconcile(core.state(), root, float(_flag(a, "--days", 30)))
    if as_json:
        _json([{"task": t["id"], "commits_touching_paths": n} for t, n in rows])
        return 0
    for t, n in rows:
        print(f"{'ok ' if n else 'NO '} {t['id']} {t['title'][:60]}  " + (f"{n} file(s) changed in its paths" if n
              else "no commit touched its paths between start and done"))
    print("" if rows else "no done tasks with paths in that window", end="\n" if not rows else "")
    return 0 if all(n for _, n in rows) else 1


run = reconcile
