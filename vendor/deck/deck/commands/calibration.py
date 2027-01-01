"""deck calibration: forecasts with a probability, judged, scored (Brier)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def calibration(a, as_json):
    from deck.see import insight
    r = insight.calibration(core.state())
    if as_json:
        _json(r)
        return 0
    if not r["n"]:
        print("no judged forecasts yet (deck predict ID TEXT --p 0.8, then deck outcome ID yes|no)")
        return 0
    print(f"{r['n']} judged forecasts. Brier: 0 is perfect, 0.25 is a coin flip")
    for title, key in (("by who", "by"), ("by model", "model"), ("when it said", "buckets")):
        print(title + ":")
        for k, x in r[key].items():
            print(f"  {k:<20} n={x['n']:<3} brier {x['brier']:<6} said {x['said']:<5} right {x['right']}")
    return 0


run = calibration
