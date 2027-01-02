"""deck card: the card a fresh session would get (as of its last Stop)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    from deck.handoff import card
    sid, d = (a[0] if a else _sid()), store.path("cards")
    hit = next((x for x in sorted(os.listdir(d)) if sid and x.startswith(sid)), "") if os.path.isdir(d) else ""
    if hit:
        with open(os.path.join(d, hit), encoding="utf-8") as f:
            p(f.read())
    else:
        p(card.build(core.state(), sid, "", os.getcwd()))
    return 0
