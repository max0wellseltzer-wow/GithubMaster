"""deck flows: reusable workflows: the steps a kind of task goes through (task add --flow F --size small|large drops the other size's steps)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_panel.py',)


def run(a: list, as_json: bool) -> int:
    fl = flows.all_flows()
    if as_json:
        _json({k: {"about": v.get("about", ""), "steps": v.get("steps", [])} for k, v in fl.items()})
    for k, v in fl.items() if not as_json else []:
        p(f"{k:<16} {len(v.get('steps', [])):>2} steps  {v.get('about', '')}")
    if not fl and not as_json:
        p("no flows (add TOML files to deck/flows/ or DECK_HOME/flows/)")
    return 0
