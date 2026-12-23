"""The verbs that only read or name things: where, version, contract, brief, run, list, track, untrack, owner."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from engine import ledger, place
from engine.registry import verb

BRIEF = """\
1. /clear              one task per session: start each task fresh
2. /effort medium      or high for a bug hunt, a design, a change across files. Set it now, never mid-task
3. Paste and fill in:

Goal: <one sentence: what should be different when this is done>
Done when: <the check that proves it: a test, a command and its output, a file>
Where: <the files or folder, if you know them; else "find it with the graph">
Don't: <what not to touch, change or try>
Then: <commit and push | open a draft PR | only tell me>
Stuck: <name the one thing that blocks the Done check, then stop and ask; never guess past it>
"""


@verb("where", help="the folder GHM runs from")
def where(args: list) -> int:
    print(place.home().as_posix())
    return 0


@verb("version", "--version", help="githubmaster <version>")
def version(args: list) -> int:
    print(f"githubmaster {place.VERSION}")
    return 0


@verb("contract", help="CONTRACT.md: what every command takes, prints and writes")
def contract(args: list) -> int:
    page = place.home() / "CONTRACT.md"
    if not page.is_file():
        return place.refuse(f"REFUSED: {page.as_posix()} is missing: run `ghm setup --force`")
    print(page.read_text(encoding="utf-8"), end="")
    return 0


@verb("brief", help="the brief to fill in before a task")
def brief(args: list) -> int:
    print(BRIEF, end="")
    return 0


WORKSHOP = {"bench": "bench/benchGHM.py", "lab": "lab/labGHM.py", "flow": "build/flowGHM.py"}


@verb("run", help="bench | lab | flow: the workshop's tools (a clone only)")
def run(args: list) -> int:
    if not args or args[0] not in WORKSHOP:
        return place.refuse("REFUSED: 'run' is not a ghm command. `ghm help` lists them.")
    program = place.home() / "workshop" / WORKSHOP[args[0]]
    if not program.is_file():
        return place.refuse(f"REFUSED: the {args[0]} comes with a clone of GithubMaster, not with the package.")
    return subprocess.run([sys.executable, "-B", str(program), *args[1:]]).returncode


@verb("list", help="the workspaces this PC knows")
def listing(args: list) -> int:
    rows = "".join(f"{'ok  ' if path.is_dir() else 'GONE'} {path}\n" for path in ledger.known())
    print(rows or "no workspace tracked yet: ghm init")
    return 0


@verb("track", help="<folder>: know a workspace")
def track(args: list) -> int:
    if not args:
        return place.refuse("REFUSED: 'track' is not a ghm command. `ghm help` lists them.")
    ledger.remember(Path(args[0]))
    print(f"tracked {Path(args[0]).resolve()}")
    return 0


@verb("untrack", help="<folder>: forget a workspace")
def untrack(args: list) -> int:
    if not args:
        return place.refuse("REFUSED: 'untrack' is not a ghm command. `ghm help` lists them.")
    ledger.forget(Path(args[0]))
    print(f"untracked {Path(args[0]).resolve()}")
    return 0


@verb("owner", help="<name>: what this PC's owner is called")
def owner(args: list) -> int:
    if not args:
        return place.refuse("REFUSED: 'owner' is not a ghm command. `ghm help` lists them.")
    name = ledger.christen(" ".join(args))
    print(f'On this PC the owner is now called "{name}". A workspace takes the name the next time a stack is applied to it.')
    return 0
