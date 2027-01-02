"""deck errors: the errors Deck caught and kept going (hooks fail open; this is where the why goes)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import errlog

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_hardening.py',)


def errors(a, as_json):
    if a[:1] == ["clear"]:
        errlog.clear()
        print("error log cleared")
        return 0
    rows = errlog.recent(int(a[0]) if a and a[0].isdigit() else 20)
    if as_json:
        _json(rows)
        return 0
    if not rows:
        print("no errors caught")
        return 0
    for r in rows:
        print(f"{r.get('t', '')} {r.get('where', '')}: {r.get('type', '')}: {r.get('msg', '')}"
              + (f" ({r['at']})" if r.get("at") else ""))
    print(f"(whole log: {errlog.path()}; deck errors clear once read)")
    return 0


run = errors
