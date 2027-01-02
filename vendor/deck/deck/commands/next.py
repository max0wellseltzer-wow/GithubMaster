"""deck next: the next step; --go runs its string and ticks it when it passes

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "step"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_cmd_bt.py', 'tests/test_deck.py', 'tests/test_operate.py')


def run(a: list, as_json: bool) -> int:
    go = _bool(a, "--go")
    s = core.state(max_age=60)
    tid = _flag(a, "--task")
    t = core._task(s, tid) if tid else core.session_task(s, _sid())
    if not t:
        p("no active task (the user: deck start ID)")
        return 2
    nxt = core.next_step(t)
    if as_json:
        _json({"task": t["id"], "title": t["title"], "next": {"n": nxt[0], **nxt[1]} if nxt else None,
               "steps_done": sum(x["done"] for x in t["steps"]), "steps": len(t["steps"])})
        return 0
    if not nxt:
        p(f"{t['id']}: all {len(t['steps'])} steps done. Finish: deck done {t['id']} NOTE")
        return 0
    n, st = nxt
    p(f"{t['id']} step {n}/{len(t['steps'])}: {st['text']}" + (f"  [runs {st['run']}]" if st.get("run") else "")
      + (f"  [else {st['fallback']}]" if st.get("fallback") else "") + (f"  [when {st['when']}]" if st.get("when") else "")
      + (f"  [tree {st['tree']}]" if st.get("tree") else ""))
    if not go:
        p(f"  done by hand: deck step-done {n}" + (" | run it: deck next --go" if st.get("run") or st.get("tree") else ""))
        return 0
    from deck.step import bt
    node = bt.step_node(st)
    if not node:
        p(f"  no string to run; do it, then: deck step-done {n}")
        return 0
    moved = store.mistaken("step_done", {"tid": t["id"]})  # --task T2: asked before the string runs, not after it
    if moved:
        p(moved)
        return 2
    by = ("claude " + _sid()[:8]) if runner.is_agent() else people.me()
    if node == {"run": st.get("run")}:  # a plain string step: as before
        code = runner.run(st["run"], {}, by=by)
    elif st.get("when") and not bt.cond(st["when"]):
        p(f"  condition {st['when']} not met: step skipped")
        t["id"], n = core.still(t, n)
        p(c("step_done", tid=t["id"], n=n))  # passed over, not done: its file is not asked for
        return 0
    else:
        code = {"ok": 0, "queued": 3}.get(bt.run_node(node, f"{t['id']} step {n}", by=by, echo=p), 1)
    if code == 0:
        p(core.tick(*core.still(t, n)))
    elif code == 3:
        p("  queued; tick it when the queue item is done: deck step-done " + str(n))
    return code
