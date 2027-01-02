"""deck andon: stop the line: every working session held until Max clears it

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core, people
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_kernel.py', 'tests/test_people.py', 'tests/test_xbreed.py')


def andon(a, as_json):
    if not a:
        st = core.state().get("andon")
        print(f"STOPPED by {st['who']} at {st['t']}: {st['text']}" if st else "the line is running")
        return 0
    if a[0] == "clear":
        if _max_only("andon clear"):
            return 2
        print(core.change("andon_clear", who=people.me(), note=" ".join(a[1:])))
        return 0
    print(core.change("andon_pull", who=_who(), text=" ".join(a), by=deck_args.actor()))
    return 0


run = andon
