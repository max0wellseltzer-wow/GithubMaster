"""deck budget: Max: gate failures a project may spend in 7 days; past it, the brief says fix only

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core, store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed5.py',)


def budget(a, as_json):
    from deck.see import insight
    cfg = store.config()
    if a:
        if _max_only("budget"):
            return 2
        cfg["error_budget"] = 0 if a[0] == "off" else int(a[0])
        store.save_config(cfg)
    n = int(cfg.get("error_budget") or 0)
    s = core.state()
    spent = insight.gate_failures(s, s.get("focus") or "")
    print(f"error budget: {spent} gate failures in 7 days" + (f" of {n}" + (" SPENT" if spent > n else "") if n else " (no budget: deck budget N)"))
    return 0


run = budget
