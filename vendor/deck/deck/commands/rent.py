"""deck rent: what a session's context pays for: tokens x turns carried, by source

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "see"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_live.py',)


def run(a: list, as_json: bool) -> int:
    from deck.see import rent
    cwd = _flag(a, "--cwd", "")
    saved = os.path.join(store.path("rent"), f"{a[0][:8]}.txt") if a else ""
    if saved and os.path.isfile(saved) and not rent.find(a[0]):  # kept at bloat time, the transcript is gone
        with open(saved, encoding="utf-8") as f:
            p(f.read())
        return 0
    path = rent.find(a[0] if a and not a[0].startswith("--") else "")
    if not path:
        p("deck rent: no transcript found (give a session id or a .jsonl path)")
        return 2
    b = rent.bill(path, cwd=cwd or rent.session_cwd(path) or os.getcwd())
    _json(b) if as_json else p(rent.text(b))
    return 0
