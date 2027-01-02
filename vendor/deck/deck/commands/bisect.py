"""deck bisect: the commit that broke it, in a temp worktree

Tests that run it: COVERED_BY."""
import os  # noqa: F401

from deck.base import args as deck_args
from deck.base import core, errlog

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "fix"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed.py',)


def bisect(a, as_json):
    from deck.fix import firstbad as bs
    good, bad = _flag(a, "--good"), _flag(a, "--bad", "HEAD")
    d, name = _flag(a, "--dir", os.getcwd()), _flag(a, "--string")
    timeout = float(_flag(a, "--timeout", 1800))
    if a[:1] == ["--"]:
        a = a[1:]
    cmd = bs.string_cmd(name) if name else " ".join(a)
    if not good or not cmd:
        print("deck bisect --good REV [--bad REV] [--dir D] (--string NAME | CMD...)")
        return 2
    r = bs.run(good, bad, cmd, os.path.abspath(d), timeout)
    if as_json:
        _json(r)
    else:
        print(r["text"])
        for f in r.get("files", []):
            print("  " + f)
    if r.get("ok"):
        try:
            core.change("log_add", who=_who(), text=f"bisect: {r['text'][:150]}")
        except Exception as e:  # noqa: BLE001 the finding is printed either way
            errlog.note("bisect log", e)
    return 0 if r.get("ok") else 1


run = bisect
