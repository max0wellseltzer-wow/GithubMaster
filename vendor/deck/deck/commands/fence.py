"""deck fence: Max: before a session removes lines, tell it the commit that added them and notes on the file

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def fence(a, as_json):
    if a:
        if _max_only("fence"):
            return 2
        cfg = store.config()
        if a[0] == "on":
            cfg["fence"] = True
        else:
            cfg.pop("fence", None)
        store.save_config(cfg)
        print("fence " + ("on: before a session removes lines it is told the commit that added them and the notes on "
                          "the file, once per file" if a[0] == "on" else "off"))
        return 0
    print("fence: " + ("on" if store.config().get("fence") else "off (the user: deck fence on)"))
    return 0


run = fence
