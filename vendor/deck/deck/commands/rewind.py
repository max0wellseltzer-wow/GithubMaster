"""deck rewind: Max: step-done records the git commit; where step N stood

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.base import core
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[ID] N"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def rewind(a, as_json):
    if not a:
        print("deck rewind [ID] N")
        return 2
    s = core.state()
    t = core._task(s, a[0]) if len(a) > 1 else _task_or_active(s, [])
    n = int(a[-1])
    if not 1 <= n <= len(t["steps"]) or not t["steps"][n - 1].get("sha"):
        print(f"{t['id']} step {n} has no save point")
        return 2
    sha = t["steps"][n - 1]["sha"]
    print(f"{t['id']} step {n} was ticked at {sha[:12]}. Deck changes nothing; to look or go back:")
    print(f"  git diff {sha[:12]}            what changed since")
    print(f"  git stash && git reset --hard {sha[:12]}   go back (the user decides)")
    return 0


run = rewind
