"""deck plan: say the job's stages FIRST (and its deadline): Deck allots the slot (or gives it to a much shorter job) before tokens burn; --bid P offers priority points when Max forces the auction

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    due = float(_flag(a, "--due", 0) or 0)
    bid = _flag(a, "--bid", None)
    n = a[0] if a and a[0].isdigit() else ""
    rest = [x for i, x in enumerate(a) if x not in ("--due", "--bid") and (i == 0 or a[i - 1] not in ("--due", "--bid"))]
    names = [x.strip() for x in " ".join(rest[1:] if n else rest).split(";") if x.strip()]
    if not n and not names:
        p('deck plan N ["stage; stage; ..."] [--due MIN] [--bid POINTS]  (or just the stages: N is their count)')
        return 2
    p(live.call("plan", _sid(), stages=int(n or len(names)), names=names, due=due,
                **({"bid": float(bid)} if bid is not None else {}))["text"])
    return 0
