"""deck workset: the files a task or session read and edited (cards name them)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_memory.py',)


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory, workset
    s = core.state()
    arg = a[0] if a else ""
    if arg and arg[:1].upper() == "T" and arg[1:].isdigit():
        rows = memory.task_files(s, core._task(s, arg)["id"], 12)
    else:
        sid = arg or _sid()
        hits = [k for k in s["sessions"] if sid and k.startswith(sid)] or ([sid] if sid else [])
        rows = workset.files(hits, 12)
    _json([{"path": f, "edits": e, "reads": r} for f, e, r in rows]) if as_json else \
        p("\n".join(f"{e:>4}e {r:>4}r  {f}" for f, e, r in rows) or "no files recorded yet")
    return 0
