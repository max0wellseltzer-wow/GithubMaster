"""deck wip: Max: warn at task add past N open tasks in a project (kanban)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed3.py',)


def wip(a, as_json):
    cfg = store.config()
    if a:
        if _max_only("wip"):
            return 2
        cfg["wip_limit"] = 0 if a[0] == "off" else int(a[0])
        store.save_config(cfg)
    n = int(cfg.get("wip_limit") or 0)
    print(f"WIP limit: {n} open tasks per project" if n else "WIP limit off (deck wip N)")
    return 0


run = wip
