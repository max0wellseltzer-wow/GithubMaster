"""deck done: one active task per project; starting one parks that project's other

Moved unchanged from deck/base/cli.py's dispatch. Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "work"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_archive.py', 'tests/test_deck.py', 'tests/test_kernel.py')


def gate(st: dict, tid: str, echo=print, yes: bool = False) -> tuple:
    """(0, "") when the task's gate passed or it has none, else (exit code, why it is not done). Asked by every door
    that closes a task: the task_done op does not run it, as it is replayed on other machines. yes: the user pressed the
    button, their yes to a gate that says confirm."""
    task = core._task(st, tid)
    name = task.get("gate")
    code, waits = _elsewhere(task, name, yes, echo) if name else (0, "")
    if code is None:
        code = runner.run(name, {}, yes=yes, by=("claude " + _sid()[:8]) if runner.is_agent() else people.me(), echo=echo)
    return code, "" if not code else (
        f"{tid} not done: its gate {name} " + (f"is queued for the user{waits}. When it has passed, " if code == 3 else
                                               "failed. Fix it and ") + "run deck done again"
        + ("" if runner.is_agent() else " (or deck done --force)"))


def _elsewhere(task: dict, name: str, yes: bool, echo) -> tuple:
    """A gate that cannot run here and now (it runs on another machine, or needs the user's yes): (0, "") when its last
    run since the task started passed, (3, its row) when it waits in the queue already, (None, "") to go and ask for it.
    A pass from before an edit counts for nobody. For a session only a run that the user let go from the queue counts, not
    one another session started; where Deck saw nothing of what the session did, it asks for one more, once."""
    spec, s = runner.all_strings().get(name) or {}, core.state()
    try:
        why = runner.check(name, spec, yes)
    except Exception:  # noqa: BLE001 a string that cannot be read: run() says so
        return None, ""
    if why.startswith("queue:"):
        new = runner.canary(name, spec) if spec.get("where", "any") in ("any", runner.here()) else ""
    elif why and spec.get("confirm") and not yes:
        new = runner.check(name, spec, True)
    else:
        return None, ""
    since = max([task.get("started") or task.get("created") or ""]
                + [x[:19] for x in task.get("notes", []) if x[19:].startswith(" reopened: ")])
    runs = [r for r in s.get("runs", []) if r.get("string") == name and not r.get("args") and since <= (r.get("t") or "")]
    last, let = (runs or [{}])[-1], [r for r in runs if r.get("ok") and re.search(r"\bqueue Q\d", r.get("by") or "")]
    if not new and last.get("ok") and (not runner.is_agent() or last in let):
        from deck.handoff import hooks
        from deck.remember import workset
        sids = {sid for sid, x in s["sessions"].items() if x.get("task") == task["id"]} | {_sid()} - {""}
        began = core.utc_secs(last.get("start") or last["t"]) + 1  # an edit's time is rounded to the second
        edit = next((r[2] for sid in sids for r in reversed(workset.rows_of(sid)) if r[1] == "e" and r[0] > began
                     and not hooks.passing(r[2])), "")
        passed = f"gate {name} passed on {last.get('host')} at {last['t']} UTC (run {last.get('id')})"
        if not edit and (not runner.is_agent() or len(let) > 1 or workset.rows_of(_sid())):
            echo(passed)
            return 0, ""
        echo(f"{passed}, before " + (f"{edit} was edited" if edit else "what this session may have changed since: Deck does not see its edits"))
    row = next((q for q in s["queue"] if core.queued(q) == (name, {}) and q["status"] in ("waiting", "approved", "running")), None)
    if not row:
        return None, ""
    echo(f"{row['id']} {name} is in the queue already: {row['status']}")
    return 3, f" ({row['id']}, {row['status']})"


def run(a: list, as_json: bool) -> int:
    from deck.remember import memory
    force, yes = _bool(a, "--force"), _bool(a, "--yes")
    st = core.state()
    tid = core._task(st, a[0])["id"]
    if force and runner.is_agent() and core._task(st, tid).get("gate"):
        p("deck done --force is the user's only; the gate must pass")
        return 2
    code, why = (0, "") if force else gate(st, tid, yes=yes and not runner.is_agent())
    if code:
        p(why)
        return 1 if code != 3 else 3
    files, tid = [f for f, _, _ in memory.task_files(st, tid, 8)], core.still(core._task(st, tid))[0]  # by now, after the gate
    p(c("task_done", tid=tid, note=" ".join(a[1:]), files=files))
    p(f"episode-{tid} saved: how this task went, recalled by the next task like it")
    from deck.work import crossbred
    fc = crossbred._forecasts().get(tid)
    fin = crossbred._secs(core._task(core.state(), tid).get("finished", ""))
    if fc and fin:  # the forecast, scored the moment it can be
        took = max(0.0, fin - fc["t"]) / 60
        p(f"forecast {fc['min']:g} min, took {took:.0f}: {took / max(fc['min'], 0.1):.1f}x (deck forecast)")
    for x in memory.distil(core.state(), core.change):
        p(f"lesson: {x} (those episodes archived; deck get KEY reads them)")
    from deck.work import momentum
    p(momentum.win(core.state(), tid))
    return 0
