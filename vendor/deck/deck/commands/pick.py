"""deck pick: copy step N of task FROM (or flow FROM) onto task ID

Tests that run it: COVERED_BY."""

from deck.base import args as deck_args
from deck.base import core

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed5.py',)


def pick(a, as_json):
    from deck.work import flows
    if len(a) < 3 or not a[2].isdigit():
        print("deck pick ID FROM N  (FROM: a task id or a flow name)")
        return 2
    s = core.state()
    n = int(a[2])
    try:
        src = core._task(s, a[1])["steps"]
    except KeyError:
        src = [core._step(x) for x in flows.get(a[1]).get("steps", [])]
    if not 1 <= n <= len(src):
        print(f"{a[1]} has {len(src)} steps, not {n}")
        return 2
    st = src[n - 1]
    print(core.change("step_copy", tid=a[0], text=st["text"], run=st.get("run", "")))
    return 0


run = pick
