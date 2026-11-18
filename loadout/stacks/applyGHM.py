"""Apply a stack: a named list of pieces, installed in order and recorded in the workspace.

    python C:/GithubMaster/loadout/stacks/applyGHM.py <repo> <stack> [--with "<piece> <arguments>" ...]
    python C:/GithubMaster/loadout/stacks/applyGHM.py <repo>      # the stacks it recorded, again: the update

A stack is <name>.txt beside this file. One piece per line, `<kind>/<thing>/<variant> [arguments]`; `#`
starts a comment; `stack <name>` puts another stack's pieces first. Each piece is installed by its own
install.py, so a stack holds no logic. Installers only add, so applying a stack twice changes nothing, and
applying it again from a newer GithubMaster is how a workspace is updated.
--with gives one piece more arguments for this run: a project's own test command, or --no-graph.
The stacks applied are listed in the workspace's config/stack.txt. A workspace wired by hand with only some
of a piece's hooks is not a stack: applying one would add the rest.
"""

from __future__ import annotations

import argparse
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parent
sys.path.insert(0, str(G / "kits" / "settings" / "settings.base"))
import settings_merge  # noqa: E402

RECORD = "config/stack.txt"
NOTED = "# The stacks applied here."       # the note names where this tool is now, wherever GithubMaster is kept
NOTE = f'{NOTED} To apply them again: python "{(HERE / "applyGHM.py").as_posix()}" <this folder>'


def read_stack(name: str, inside: tuple = ()) -> list[tuple[str, list]]:
    """The pieces of a stack in order, each with its arguments. An included stack's pieces come first."""
    path = HERE / (name + ".txt")
    if not path.is_file() or name in inside:
        raise SystemExit(f"REFUSED: there is no stack named {name!r} in {HERE}.")
    out = []
    for words in (shlex.split(line, comments=True) for line in path.read_text(encoding="utf-8").splitlines()):
        if words:
            out += read_stack(words[1], inside + (name,)) if words[0] == "stack" else [(words[0], words[1:])]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("stack", nargs="?")
    ap.add_argument("--with", dest="extra", action="append", default=[], metavar='"<piece> <arguments>"')
    a = ap.parse_args()
    repo, extra = a.repo.resolve(), {words[0]: words[1:] for words in map(shlex.split, a.extra)}
    record = repo / RECORD
    stacks = [a.stack] if a.stack else [line.strip() for line in record.read_text(encoding="utf-8").splitlines()
                                        if line.strip() and not line.startswith("#")] if record.is_file() else []
    if not stacks:
        raise SystemExit(f"REFUSED: {repo} has no {RECORD}, so name the stack.")
    if record.is_file():         # one note, and a true one: an older note names this tool's old file or old folder
        kept = [line for line in record.read_text(encoding="utf-8").splitlines() if not line.startswith(NOTED)]
        record.write_text("\n".join([NOTE, *kept]) + "\n", encoding="utf-8", newline="\n")
    for name in stacks:
        for piece, arguments in read_stack(name):
            done = subprocess.run([sys.executable, "-B", str(G / piece / "install.py"), str(repo), *arguments,
                                   *extra.get(piece, [])])
            if done.returncode:
                raise SystemExit(f"STOPPED at {piece}: stack {name} is partly applied. Fix what it says and run "
                                 "this again; nothing is installed twice.")
        settings_merge.append_lines(record, [name], NOTE)
        settings_merge.name_in_readme(repo, RECORD, "stacks/applyGHM.py")
    print("STACK OK " + ", ".join(stacks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
