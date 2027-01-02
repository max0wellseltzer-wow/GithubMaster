"""deck recall: memory ranked by match x usefulness x recency (notes, episodes, decisions); a revised note keeps its history

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_memory.py',)


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory
    n = int(_flag(a, "--n", 5) or 5)
    tag = _flag(a, "--tag", "")
    s = core.state()
    hits = memory.rank(s, " ".join(a), n, tag=tag)
    memory.mark([k for _, k in hits], "shown")
    if as_json:
        _json([{"key": k, "score": sc, "text": s["notes"][k]["text"], "tags": s["notes"][k].get("tags", [])}
               for sc, k in hits])
    else:
        p("\n".join(f"{sc:>5} {memory.line(s, k)}{memory.trust_mark(s, k, '')}" for sc, k in hits) or "NOTHING IN MEMORY MATCHES")
    return 0
