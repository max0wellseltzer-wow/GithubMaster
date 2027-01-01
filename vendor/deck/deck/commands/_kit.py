"""What a command moved out of cli.py's dispatch had in reach there, so its body moved unchanged.

`from deck.commands._kit import *` gives the standard modules cli.py imported, Deck's leaf modules, the short names
dispatch used (p, c, _flag, _bool, _sid, _who, _json, _active_id) and hooks/flows loaded on first use. A new
plug-in may use it too, or import only what it needs (the scaffold does that).
"""
import json  # noqa: F401
import os  # noqa: F401
import re  # noqa: F401
import shutil  # noqa: F401
import subprocess  # noqa: F401
import sys  # noqa: F401
import time  # noqa: F401

from deck.base import args, core, people, store
from deck.run import lang, runner
from deck.handoff import library
from deck.sessions import live  # noqa: F401


class _OnUse:
    """A module loaded the first time a command touches it (as in cli.py): a read command does not pay for it."""
    def __init__(self, name: str):
        self._name = name

    def __getattr__(self, attr):
        import importlib
        return getattr(importlib.import_module(self._name), attr)


hooks, flows = _OnUse("deck.handoff.hooks"), _OnUse("deck.work.flows")
p = print
c = core.change
_flag, _bool, _sid, _who, _json = args.flag, args.boolean, args.sid, args.who, args.out_json


def _active_id(s) -> str:
    a = core.active(s)
    if not a:
        raise SystemExit("no active task")
    return a["id"]


__all__ = ["json", "os", "re", "shutil", "subprocess", "sys", "time", "args", "core", "lang", "library", "live",
           "people", "runner", "store", "hooks", "flows", "p", "c", "_flag", "_bool", "_sid", "_who", "_json",
           "_active_id"]
