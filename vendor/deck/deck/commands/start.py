"""deck start: one active task per project; starting one parks that project's other

Moved unchanged from deck/base/cli.py's dispatch. Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = "ID|next [--force]"
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_bank.py', 'tests/test_best4.py')


def run(a: list, as_json: bool) -> int:
    if a and a[0] == "next":  # the first open task of the focus project (a trigger can chain tasks with it)
        st = core.state()
        nxt = next((x for x in st["tasks"] if x["status"] == "todo" and x["project"] == st["focus"]), None)
        if not nxt:
            p(f"no open task left in {st['focus'] or 'the focus project'}")
            return 0
        a[0] = nxt["id"]
    force = _bool(a, "--force")
    if force and runner.is_agent():
        p("deck start --force is the user's only (it starts a task before what it waits for is done)")
        return 2
    p(c("task_start", tid=a[0], **({"force": True} if force else {})))
    from deck.work import crossbred
    rot = crossbred.rotation(a[0], _sid()) if runner.is_agent() else ""  # crop rotation: a hint only
    if rot:
        p(rot)
    r = crossbred.residue_of(core.state())
    if r and r["open_steps"]:  # attention residue: the task just left, named once
        p(f"left behind: {r['id']} stopped before \"{r['open_steps'][0]}\" (it is recorded; deck residue)")
    return 0
