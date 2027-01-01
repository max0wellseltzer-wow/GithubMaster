"""deck debt: technical debt with interest (age x weight)

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core, store

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def debt(a, as_json):
    s = core.state()
    if a[:1] == ["pay"] and len(a) > 1:
        print(core.change("debt_pay", did=a[1], note=" ".join(a[2:]), who=_who()))
        return 0
    if a:
        w = int(_flag(a, "--weight", 1))
        print(core.change("debt_add", text=" ".join(a), weight=w, who=_who()))
        return 0
    now = store.now()
    rows = sorted(s.get("debts") or [], key=lambda x: -(core.minutes_since(x["t"], now) / 1440 + 1) * x.get("weight", 1))
    if as_json:
        _json(rows)
        return 0
    for x in rows:
        age = core.minutes_since(x["t"], now) / 1440
        print(f"{x['id']:>5} owed {(age + 1) * x.get('weight', 1):7.1f}  (w{x.get('weight', 1)}, {age:.0f} d)  {x['text']}")
    print("" if rows else "no debt recorded (deck debt TEXT [--weight N])", end="\n" if not rows else "")
    return 0


run = debt
