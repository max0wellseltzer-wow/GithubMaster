"""deck flaky: strings whose runs flip between pass and fail, or are broken

Its EXAMPLES are its test."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES = [([], "runs")]
COVERED_BY = ()


def flaky(a, as_json):
    from deck.work import guard
    rows = guard.flaky(core.state())
    if as_json:
        _json([dict(zip(("string", "runs", "fail", "flips", "verdict"), r)) for r in rows])
        return 0
    for n, k, f, fl, v in rows:
        print(f"{v:<9} {n:<20} {k:>3} runs  {int(f * 100):>3}% fail  {int(fl * 100):>3}% flips")
    if not rows:
        print("not enough runs yet (3 per string)")
    return 0


run = flaky
