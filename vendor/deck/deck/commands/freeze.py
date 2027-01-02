"""deck freeze: (freeze guard [REPO] [--off]: your terminal too) main stays still while a session resolves conflicts against it: taken by the hooks, ends when the resolution lands (deck/sessions/freeze.py)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "sessions"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_freeze.py',)


def run(a: list, as_json: bool) -> int:
    from deck.sessions import freeze
    remote, branch = _flag(a, "--remote", freeze.remote_of()), _flag(a, "--branch", freeze.branches()[0])
    sid = _flag(a, "--sid", "") or _sid() or "max"
    sub = a[0] if a and not a[0].startswith("--") else "who"
    if sub == "guard":
        if runner.is_agent():
            p("deck freeze guard: the user's (it changes a repo's git hooks)")
            return 3
        out = freeze.guard(next((x for x in a[1:] if not x.startswith("--")), os.getcwd()), "--off" not in a)
        p(out)
        return 2 if out.startswith("refused") else 0
    if sub == "release" and "--force" in a and runner.is_agent():
        p("deck: --force is the user's; a session releases only its own freeze")
        return 2
    got = (freeze.hold(sid, os.getcwd(), branch, remote) if sub == "hold" else
           freeze.release(sid, os.getcwd(), branch, remote, force="--force" in a) if sub == "release" else
           freeze.who(os.getcwd(), branch, remote))
    if as_json:
        _json(got)
    elif sub == "hold":
        p(f"{branch} frozen for you, epoch {got['epoch']}" if got["won"]
          else f"{branch} already frozen by {got['sid'][:8]} (epoch {got['epoch']})")
    elif sub == "release":
        p(f"{branch} released (epoch {got['epoch']})" if got["released"] else f"not yours: {got['sid'][:8]} holds it")
    else:
        p(f"{branch} free ({got['why']})" if got["free"] else
          f"{branch} frozen by {got['sid'][:8]} (epoch {got['epoch']}, since "
          f"{time.strftime('%H:%M UTC', time.gmtime(got['at']))})")
    return 0 if got.get("won", got.get("released", True)) else 3
