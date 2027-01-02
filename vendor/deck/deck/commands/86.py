"""deck 86: Max: take a string off the menu (refused unless --yes)

Tests that run it: COVERED_BY."""
from deck.base import args as deck_args
from deck.run import runner
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = "[NAME REASON | NAME --off]"
JOB = "more"
EXAMPLES: list = []
COVERED_BY = ('tests/test_restored.py',)


def eighty_six(a, as_json):
    cfg = store.config()
    board = dict(cfg.get("eighty_six") or {})
    if a:
        if _max_only("86"):
            return 2
        if _bool(a, "--off"):
            board.pop(a[0], None)
        else:
            if a[0] not in runner.all_strings():
                print(f"no string {a[0]}")
                return 2
            board[a[0]] = " ".join(a[1:]) or "off for now"
        cfg["eighty_six"] = board
        store.save_config(cfg)
    print("\n".join(f"86 {k}: {v}" for k, v in sorted(board.items())) or "nothing 86'd")
    return 0


run = eighty_six
