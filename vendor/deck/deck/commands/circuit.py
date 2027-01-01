"""deck circuit: Max: refuse a session's run of a string after N failures in a row (M passes close it)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core, store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def circuit(a, as_json):
    from deck.work import guard
    cfg = store.config()
    if a:
        if _max_only("circuit"):
            return 2
        cfg["circuit_after"] = 0 if a[0] == "off" else int(a[0])
        if "--close" in a:
            cfg["circuit_close_after"] = max(1, int(_flag(a, "--close", 1)))
        store.save_config(cfg)
    n = int(cfg.get("circuit_after") or 0)
    m = int(cfg.get("circuit_close_after") or 1)
    print(f"circuit breaker: {'open after ' + str(n) + ' failures in a row' if n else 'off (deck circuit N)'}"
          + (f", closed again only after {m} passes in a row" if n and m > 1 else ""))
    s = core.state()
    for name in sorted({r.get("string") for r in s.get("runs", []) if r.get("string")}):
        c = guard.circuit(s, name, after=n)
        if c["state"] != "closed":
            print(f"  {c['state']:<9} {name}: {c['fails']} failures, log {c['log']}")
    return 0


run = circuit
