"""deck quorum: Max: N sessions failing the same string since its last pass pull the andon

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed7.py',)


def quorum(a, as_json):
    if a:
        if _max_only("quorum"):
            return 2
        cfg = store.config()
        if a[0] == "off":
            cfg.pop("quorum", None)
            msg = "quorum sensing off"
        else:
            cfg["quorum"] = max(2, int(a[0]))
            msg = f"quorum {cfg['quorum']}: that many sessions failing one string pulls the andon"
        store.save_config(cfg)
        print(msg)
        return 0
    print(f"quorum: {store.config().get('quorum') or 'off'}")
    return 0


run = quorum
