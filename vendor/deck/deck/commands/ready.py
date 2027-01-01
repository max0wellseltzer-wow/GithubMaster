"""deck ready: tasks that can start now, most unblocking first; the ones still waiting

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "step"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def ready(a, as_json):
    from deck.see import insight
    go, wait = insight.ready(core.state(max_age=60))
    if as_json:
        _json({"ready": [{"id": t["id"], "title": t["title"], "unblocks": n} for t, n in go],
               "waiting": [{"id": t["id"], "title": t["title"], "waits": w} for t, w in wait]})
        return 0
    for t, n in go:
        print(f"go   {t['id']:>4} {t['status']:<6} {t['title']}" + (f"  (unblocks {n})" if n else ""))
    for t, w in wait:
        print(f"wait {t['id']:>4} {t['title']}  after {', '.join(w)}")
    if not go and not wait:
        print("nothing open in the focus project")
    return 0


run = ready
