"""deck antigoal: what the project must not do; every brief shows it

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed2.py',)


def antigoal(a, as_json):
    rem = _bool(a, "--remove")
    s = core.state()
    proj = a[0] if a and a[0] in s["projects"] else s.get("focus")
    rest = a[1:] if a and a[0] in s["projects"] else a
    if not proj:
        print("no project: deck project add NAME")
        return 2
    if not rest:
        print(f"{proj} must not: " + ("; ".join(s["projects"][proj].get("antigoals") or []) or "(nothing)"))
        return 0
    print(core.change("project_antigoal", name=proj, text=" ".join(rest), remove=rem))
    return 0


run = antigoal
