"""deck errata: a correction pinned to a note without rewriting it (deck get shows it)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[KEY]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def errata(a, as_json):
    s = core.state()
    rows = [(k, e) for k, n in s["notes"].items() for e in n.get("errata") or [] if not a or k == a[0]]
    if as_json:
        _json([{"note": k, **e} for k, e in rows])
        return 0
    for k, e in rows:
        print(f"{e.get('t', '')[:10]}  {k}: {e['text']}" + (f"  ({e['by']})" if e.get("by") else ""))
    if not rows:
        print("no errata")
    return 0


run = errata
