"""deck erratum: a correction pinned to a note without rewriting it (deck get shows it)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "KEY TEXT"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def erratum(a, as_json):
    if len(a) < 2:
        print("deck erratum KEY TEXT")
        return 2
    print(core.change("note_erratum", key=a[0], text=" ".join(a[1:]), who=_who()))
    return 0


run = erratum
