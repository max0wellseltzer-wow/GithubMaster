"""deck sham: break the task's code on purpose in a temp worktree; a gate that passes is decorative

Tests that run it: COVERED_BY."""
import os  # noqa: F401

from deck.base import args as deck_args
from deck.base import core
from deck.base.extras import _task_or_active

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_best4.py',)


def _is_tid(x: str) -> bool:
    import re
    return bool(re.fullmatch(r"[A-Za-z]+\d+", x)) and any(t["id"] == x.upper() or t["id"] == x for t in core.state()["tasks"])


def sham(a, as_json):
    from deck.fix import firstbad as bs
    from deck.see import insight
    s = core.state()
    tries, timeout = int(_flag(a, "--tries", 3)), float(_flag(a, "--timeout", 600))
    root = os.path.abspath(_flag(a, "--dir", os.getcwd()))
    if a[:1] == ["--"]:
        a = a[1:]
    t = core._task(s, a[0]) if a and _is_tid(a[0]) else _task_or_active(s, [])
    rest = a[1:] if a and _is_tid(a[0]) else a
    cmd = " ".join(rest) or (bs.string_cmd(t["gate"]) if t.get("gate") else "")
    if not cmd:
        print(f"{t['id']} has no gate (deck gate {t['id']} STRING), and no CMD was given")
        return 2
    r = insight.sham(t, root, cmd, tries, timeout)
    if as_json:
        _json(r)
        return 0 if r.get("ok") else 1
    print(r["text"])
    if not r.get("ok"):
        return 1
    for x in r["rows"]:
        print(f"  {'caught  ' if x['caught'] else 'SURVIVED'} {x['file']}:{x['line']}  {x['was']}  ->  {x['now']}")
    core.change("task_sham", tid=core.still(t)[0], tried=r["tried"], survived=r["survived"],
                where=[f"{x['file']}:{x['line']}" for x in r["rows"] if not x["caught"]])
    if r["survived"]:
        print("a gate that passes broken code checks nothing there: add a test that fails on the SURVIVED lines")
    return 1 if r["survived"] else 0


run = sham
