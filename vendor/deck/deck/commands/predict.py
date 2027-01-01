"""deck predict: pre-register what the task will show; the AAR sets it against what happened

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def predict(a, as_json):
    p, model = _flag(a, "--p"), _flag(a, "--model", "")
    if len(a) < 2:
        print("deck predict ID TEXT [--p 0.8] [--model M]")
        return 2
    extra = {}
    if p is not None:
        from deck.handoff import route
        model = model or str(route.value(_sid(), "model", "") or "")
        extra = {"p": float(p), "who": _who(), **({"model": model} if model else {})}
    print(core.change("task_predict", tid=a[0], text=" ".join(a[1:]), **extra))
    return 0


run = predict
