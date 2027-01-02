"""deck triage: severity of a queued string; deck queue lists urgent first

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "QID 1|2|3"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def triage(a, as_json):
    if len(a) < 2:
        print("deck triage QID 1|2|3")
        return 2
    print(core.change("queue_triage", qid=a[0], sev=int(a[1])))
    return 0


run = triage
