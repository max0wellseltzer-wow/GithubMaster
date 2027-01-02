"""deck gemba: go and see: the last N files a session read or edited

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
COVERED_BY = ('tests/test_xbreed7.py',)


def gemba(a, as_json):
    from deck.see import insight
    if not a:
        print("deck gemba SID [N]")
        return 2
    s = core.state()
    sid = next((k for k in s["sessions"] if k.startswith(a[0])), a[0])
    rows = insight.gemba(sid, int(a[1]) if len(a) > 1 else 10)
    if as_json:
        _json([{"t": t, "kind": k, "file": f} for t, k, f, _ in rows])
        return 0
    se = s["sessions"].get(sid, {})
    print(f"{sid[:8]} {se.get('status', '?')} on {se.get('task') or '-'}")
    for t, k, f, _ in rows:
        print(f"  {_t.strftime('%H:%M:%S', _t.gmtime(t))} {'edit' if k == 'e' else 'read'} {f}")
    if not rows:
        print("  nothing recorded")
    return 0


run = gemba
