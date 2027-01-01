"""deck ratchet: numbers that may only get better (Max adds)

Tests that run it: COVERED_BY."""
import json  # noqa: F401
import os  # noqa: F401

from deck.base import args as deck_args
from deck.base import store
from deck.base.extras import _max_only

_flag, _bool, _who, _sid, _json = deck_args.flag, deck_args.boolean, deck_args.who, deck_args.sid, deck_args.out_json

USAGE = ""
JOB = "more"
TOOL = None  # its MCP tools, if any, are in deck/interfaces/mcp.py
EXAMPLES: list = []
COVERED_BY = ('tests/test_xbreed6.py',)


def ratchet(a, as_json):
    from deck.fix import ratchet as rt
    sub = a[0] if a else ""
    if sub == "add":
        if _max_only("ratchet add"):
            return 2
        if len(a) < 4 or a[2] not in ("up", "down"):
            print("deck ratchet add NAME up|down CMD")
            return 2
        cfg = store.config()
        r = dict(cfg.get("ratchets") or {})
        r[a[1]] = {"dir": a[2], "cmd": " ".join(a[3:]), "cwd": os.getcwd()}
        cfg["ratchets"] = r
        store.save_config(cfg)
        print(f"ratchet {a[1]}: {'higher' if a[2] == 'up' else 'lower'} is better; deck ratchet check {a[1]}")
        return 0
    if sub == "check":
        names = a[1:] or sorted(rt.defs())
        bad = 0
        for n in names:
            ok, msg = rt.check(n)
            print(("ok   " if ok else "FAIL ") + msg)
            bad += not ok
        return 1 if bad else 0
    b = rt.bests()
    for n, d in sorted(rt.defs().items()):
        print(f"{n:<14} {d['dir']:<4} best {(b.get(n) or {}).get('best', '-')}  {d['cmd']}")
    if not rt.defs():
        print("no ratchets (the user: deck ratchet add NAME up|down CMD)")
    return 0


run = ratchet
