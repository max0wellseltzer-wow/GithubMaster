"""deck step-done: progress inside a task (ID defaults to the active task)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "step"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_bank.py', 'tests/test_best4.py', 'tests/test_deck.py')


def run(a: list, as_json: bool) -> int:
    tid, n = (a[0], a[1]) if len(a) > 1 else (_active_id(core.state()), a[0])
    s = core.state()
    st, why = core.step_at(core._task(s, tid), n), core.step_lacks(s, tid, n)
    if why:
        p(why)
        return 1
    p(core.tick(tid, n, _who() if st.get("verify") else ""))
    if store.config().get("savepoints"):  # save point: the commit the work stood at (deck rewind)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout.strip() \
            if shutil.which("git") else ""
        if sha:
            c("step_sha", tid=tid, n=n, sha=sha)
    return 0
