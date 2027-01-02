"""deck sabbath: Max: a weekday no session runs strings

Tests that run it: COVERED_BY."""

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


def sabbath(a, as_json):
    if a:
        if _max_only("sabbath"):
            return 2
        cfg = store.config()
        if a[0] == "off":
            cfg.pop("sabbath", None)
            msg = "no sabbath"
        elif a[0].lower() in runner.DAYS:
            cfg["sabbath"] = a[0].lower()
            msg = f"sabbath on {a[0].title()}: no session runs strings that day"
        else:
            print("deck sabbath DAY|off")
            return 2
        store.save_config(cfg)
        print(msg)
        return 0
    print(f"sabbath: {store.config().get('sabbath') or 'none'}")
    return 0


run = sabbath
