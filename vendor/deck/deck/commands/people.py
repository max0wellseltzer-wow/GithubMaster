"""deck people: more than one person: roles (deck/base/people.py)

Tests that run it: COVERED_BY."""
from deck.commands._kit import *  # noqa: F401,F403  what cli.py's dispatch had in reach

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_people.py',)


def shared(cmd: str, a: list, as_json: bool) -> int:
    """The body people, whoami share (one branch of cli.py's dispatch before)."""
    sub = a[0] if a and cmd == "people" else ""
    if sub == "add" and len(a) >= 2:
        role = a[2] if len(a) > 2 else "member"
        if role == "owner" and not core.state().get("people") and people.same(a[1]) != people.me():
            p(c("person_set", name=people.me(), role="owner") + " (you: whoever is not listed may only read)")
        p(c("person_set", name=a[1], role=role))
    elif sub in ("remove", "rm") and len(a) >= 2:
        yes = _bool(a, "--yes") and not runner.is_agent()
        p(c("person_del", name=a[1], **({"alone": True} if yes else {})))
    elif cmd == "whoami":
        p(f"{people.me()} ({people.role(core.state())})")
    else:
        for ln in people.lines(core.state()):
            p(ln)
    return 0


def run(a: list, as_json: bool) -> int:
    return shared("people", a, as_json)
