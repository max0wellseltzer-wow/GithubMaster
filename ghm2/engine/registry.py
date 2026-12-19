"""The verb registry. A verb is a function taking the words after it and returning an exit code.

Verbs live in ghm2/verbs/*.py and register themselves with @verb("name", ...). The registry imports every
module there once, then dispatches. Unknown words get the one refusal the contract pins.
"""

from __future__ import annotations

import importlib
import pkgutil
import sys

VERBS: dict = {}
HELP: dict = {}


def verb(*names: str, help: str = ""):
    def keep(function):
        for name in names:
            VERBS[name] = function
        HELP[names[0]] = help
        return function
    return keep


def load() -> None:
    import verbs
    for module in pkgutil.iter_modules(verbs.__path__):
        importlib.import_module(f"verbs.{module.name}")


def usage() -> str:
    width = max(map(len, HELP)) + 2
    return "ghm2: the ghm surface, rebuilt. Commands:\n" + "\n".join(
        f"  ghm {name:{width}}{text}" for name, text in sorted(HELP.items()))


def main(argv: list) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    load()
    if argv[:1] in ([], ["-h"], ["--help"], ["help"]):
        print(usage())
        return 0
    word, rest = argv[0], argv[1:]
    if word not in VERBS:
        from engine.place import refuse
        return refuse(f"REFUSED: {word!r} is not a ghm command. `ghm help` lists them.")
    try:
        return VERBS[word](rest) or 0
    except SystemExit as stop:
        if isinstance(stop.code, str):
            sys.stdout.flush()
            sys.stderr.write(stop.code + "\n")
            return 1
        return stop.code or 0
    finally:
        sys.stdout.flush()
