"""deck nearmiss: refusals by kind and by file: where sessions almost went wrong

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def nearmiss(a, as_json):
    from deck.see import insight
    r = insight.nearmiss()
    if as_json:
        _json(r)
        return 0
    print(f"{r['total']} refusals" + (": " + ", ".join(f"{k} {v}" for k, v in r["kinds"]) if r["kinds"] else ""))
    for f, n in r["files"]:
        print(f"  {n:>3} {f}")
    return 0


run = nearmiss
