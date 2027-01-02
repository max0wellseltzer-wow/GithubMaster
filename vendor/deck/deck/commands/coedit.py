"""deck coedit: files that change with FILE (a commit missing one is flagged)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_roadmap.py',)


def run(a: list, as_json: bool) -> int:
    from deck.remember import workset
    if not a:
        p("deck coedit FILE: the files that change with it")
        return 2
    rows = workset.partners(a[0].replace("\\", "/"), int(_flag(a, "--support", 2) or 2), 0.5)
    _json([{"file": o, "together": k, "of": n} for o, k, n in rows]) if as_json else \
        p("\n".join(f"{o}  ({k}/{n} sessions)" for o, k, n in rows) or f"nothing changes with {a[0]} often (yet)")
    return 0
