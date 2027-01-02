"""deck undo: Max, local state only: put back the state before the last change

Tests that run it: COVERED_BY."""
import os  # noqa: F401

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_people.py', 'tests/test_xbreed4.py')


def undo(a, as_json):
    d = store.path("undo")
    if _bool(a, "--list"):
        print("\n".join(f"{i}. {f[:-5]}" for i, f in enumerate(reversed(store.undo_copies()), 1)) or "nothing to undo")
        return 0
    if _max_only("undo"):
        return 2
    if store.remote():
        print("deck undo: state is shared through a remote; undo works on local state only")
        return 2
    with store.lock():  # the newest copy is looked for inside: a change made while this waited is the last one now
        snaps = store.undo_copies()
        if not snaps:
            print("nothing to undo")
            return 2
        last = snaps[-1]
        src = os.path.join(d, last)
        state = store._read_json(src, None)
        if not isinstance(state, dict):
            print(f"undo copy {last} is unreadable")
            return 2
        now = store.load_local()  # a number is given out once: a button on the phone may still name what is undone here
        state["next_id"] = max(state.get("next_id") or 1, now["next_id"])
        if now.get("control"):  # cards, asks and shown pages count there
            state.setdefault("control", {})["seq"] = now["control"].get("seq", 0)
        store._write_json(store.path("state.json"), state)
        os.remove(src)
    print(f"undone: {last.split('-', 3)[-1][:-5]} (rev {state.get('rev')}); {len(snaps) - 1} more step(s) back kept")
    return 0


run = undo
