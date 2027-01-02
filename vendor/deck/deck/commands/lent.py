"""deck lent: Max: give a string up; asks are refused and counted

Tests that run it: COVERED_BY."""
import time as _t  # noqa: F401

from deck.base import args as deck_args
from deck.run import runner
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed7.py',)


def lent(a, as_json):
    if a:
        if _max_only("lent"):
            return 2
        cfg = store.config()
        d = dict(cfg.get("lent") or {})
        if "--off" in a:
            d.pop(a[0], None)
            msg = f"{a[0]} back from Lent"
        else:
            days = float(a[1]) if len(a) > 1 else 7
            d[a[0]] = _t.strftime("%Y-%m-%d", _t.gmtime(_t.time() + days * 86400))
            msg = f"{a[0]} given up until {d[a[0]]}; runs refused and counted (the user: --yes runs it)"
        cfg["lent"] = d
        store.save_config(cfg)
        print(msg)
        return 0
    asks = runner.lent_asks()
    d = store.config().get("lent") or {}
    for n, until in sorted(d.items()):
        print(f"{n:<16} until {until}  asked {asks.get(n, 0)} time(s)")
    if not d:
        print("nothing given up (the user: deck lent STRING [DAYS])")
    return 0


run = lent
