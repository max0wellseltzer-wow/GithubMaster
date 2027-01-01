"""deck task: tasks [--all]

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_bank.py', 'tests/test_best4.py')


def run(a: list, as_json: bool) -> int:
    if a[0] == "add":
        a = a[1:]
        paths = (_flag(a, "--paths", "") or "").replace(",", " ").split()
        steps = _flag(a, "--step", many=True)
        proj = _flag(a, "--project")
        fname = _flag(a, "--flow", "")
        no_route = _bool(a, "--no-route")
        if not fname and not no_route:  # the flow dial: code picks a flow for the title
            from deck.handoff import route
            got = route.decide(" ".join(x for x in a if not x.startswith("--")), "", only=["flow"])
            v = got["route"].get("flow", "none")
            if v != "none" and v in flows.all_flows():
                fname = v
        if fname:
            f = flows.get(fname)
            from deck.handoff import route
            size = _flag(a, "--size", "") or {"trivial": "small", "architecture": "large"}.get(
                route.risk_of(" ".join(x for x in a if not x.startswith("--"))), "")
            steps = flows.scaled(f.get("steps", []), size) + steps
            paths = paths or list(f.get("paths", []))
        p(c("task_add", title=" ".join(a), project=proj, paths=paths, steps=steps, flow=fname))
        lim = int(store.config().get("wip_limit") or 0)
        if lim:  # kanban WIP limit: a warning, the task is still added
            st = core.state()
            pj = proj or st["focus"]
            n_open = sum(t["status"] != "done" and t["project"] == pj for t in st["tasks"])
            if n_open > lim:
                p(f"  WIP {n_open} open in {pj}, over the limit of {lim}: finish before starting (deck ready, deck pulse)")
    elif a[0] == "paths":
        p(c("task_edit", tid=a[1], paths=a[2:]))
    return 0
