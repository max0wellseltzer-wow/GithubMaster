"""Where things are: the clone (home), its loadout of pieces, this PC's data folder, the owner file.

Everything is read from the environment at call time, never frozen at import, so a sandbox (`ghm play`, the
surface bench) that sets HOME and GHM_DATA before running ghm2 is honoured everywhere.
"""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

GHM2 = Path(__file__).resolve().parents[1]
CLONE = GHM2.parent
VERSION = "0.1.0"


def home() -> Path:
    """The GithubMaster whose pieces a workspace's hooks name: $GHM_HOME, else the clone ghm2 sits in."""
    given = os.environ.get("GHM_HOME")
    return Path(given).resolve() if given else CLONE


def loadout() -> Path:
    return home() / "loadout"


def data() -> Path:
    """This PC's GithubMaster data: workspaces.txt, chains.txt, backups/, token."""
    return Path(os.environ.get("GHM_DATA") or Path.home() / ".githubmaster")


def owner_file() -> Path:
    return Path.home() / ".claude" / "ghm-owner.txt"


def sdk(name: str):
    """A module of the piece SDK in loadout/ (settings_merge, hookkit, readyGHM...), imported from home."""
    for folder in (loadout(), loadout() / "kits"):
        if str(folder) not in sys.path:
            sys.path.append(str(folder))
    return importlib.import_module(name)


def say(text: str = "", end: str = "\n") -> None:
    sys.stdout.write(text + end)


def refuse(text: str, code: int = 1) -> int:
    """A refusal: to stderr, the way SystemExit(<text>) prints it, and its exit code."""
    sys.stdout.flush()
    sys.stderr.write(text + "\n")
    return code
