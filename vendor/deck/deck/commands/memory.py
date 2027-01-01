"""deck memory: how memory evolves: used, cold, stale, near duplicates, episodes

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "remember"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_memory.py', 'tests/test_roadmap.py')


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory
    if a[:1] in (["archive"], ["restore"]) and len(a) > 1:
        add, rem = ([memory.ARCHIVED], []) if a[0] == "archive" else ([], [memory.ARCHIVED])
        p(c("note_tag", key=a[1], add=add, remove=rem))
    elif a[:1] == ["push"]:
        p(memory.push_stats(core.change, force=True) or "no memory use to push yet")
    elif a[:1] == ["distil"]:
        p("\n".join("lesson: " + x for x in memory.distil(core.state(), core.change)) or
          "no group of 3+ similar episodes yet")
    elif a[:1] == ["eval"]:
        e = memory.evaluate()
        _json(e) if as_json else p(memory.eval_text(e))
    elif a[:1] == ["forget"] and len(a) > 1:  # this session's recall starts over (it was given nothing yet)
        path = memory._given_path(a[1])
        if os.path.isfile(path):
            os.remove(path)
        p(f"recall for {a[1][:8]} starts over")
    else:
        r = memory.report(core.state())
        _json(r) if as_json else p(memory.report_text(r))
    return 0
