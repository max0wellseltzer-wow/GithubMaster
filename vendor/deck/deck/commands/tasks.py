"""deck tasks: tasks [--all]

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_deck.py', 'tests/test_panel.py')


def run(a: list, as_json: bool) -> int:
    s = core.state()
    show_all = _bool(a, "--all")
    if as_json:
        _json([t for t in s["tasks"] if show_all or (t["status"] != "done" and t["project"] == s["focus"])])
        return 0
    for t in s["tasks"]:
        if show_all or (t["status"] != "done" and t["project"] == s["focus"]):
            d = sum(x["done"] for x in t["steps"])
            p(f"{t['id']:>4} {t['status']:<6} {t['title']}  [{d}/{len(t['steps'])}]" +
              (f"  only {' '.join(t['paths'])}" if t["paths"] else ""))
    return 0
