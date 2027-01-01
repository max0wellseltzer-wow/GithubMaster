"""deck brief: the short page a session reads first (focus, active task, you, queue)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py', 'tests/test_panel.py', 'tests/test_xbreed.py')


def run(a: list, as_json: bool) -> int:
    s = core.state(max_age=60)
    if as_json:
        se = s["sessions"].get(_sid(), {})
        t = core.session_task(s, _sid())
        nxt = core.next_step(t)
        _json({"focus": s["focus"], "active": core.active(s), "you": se or None,
               "your_task": t["id"] if t else None, "next": {"n": nxt[0], **nxt[1]} if nxt else None,
               "hooks_note": runner.hooks_note(_sid()) or None})
    else:
        p(core.brief(s, _sid()))
        note = runner.hooks_note(_sid())
        if note:
            p(note)
    return 0
