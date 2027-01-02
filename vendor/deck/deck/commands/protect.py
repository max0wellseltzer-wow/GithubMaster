"""deck protect: Max: files no session may write, whatever the task (tripwire)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py', 'tests/test_xbreed2.py', 'tests/test_xbreed3.py')


def protect(a, as_json):
    cfg = store.config()
    globs = list(cfg.get("protect") or [])
    if a:
        if _max_only("protect"):
            return 2
        rem = _bool(a, "--remove")
        globs = [g for g in globs if g not in a] if rem else globs + [g for g in a if g not in globs]
        cfg["protect"] = globs
        store.save_config(cfg)
    print("protected (no session writes them): " + (", ".join(globs) if globs else "nothing"))
    return 0


run = protect
