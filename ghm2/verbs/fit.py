"""apply and plan: a stack (or a workspace's record) resolved to a lineup, shown, then fitted."""

from __future__ import annotations

import argparse
import shlex
import sys
from pathlib import Path

from engine import catalog, fitter, ledger, place
from engine.registry import verb


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ghm apply", description="Apply a stack to a workspace. With no folder: the guide.")
    ap.add_argument("repo", type=Path, nargs="?")
    ap.add_argument("stack", nargs="?")
    ap.add_argument("--with", dest="extra", action="append", default=[], metavar='"<piece> <arguments>"')
    ap.add_argument("--without", action="append", default=[], metavar="<piece>")
    ap.add_argument("--plan", action="store_true", help="print what would be installed, and install nothing")
    ap.add_argument("--install-tools", action="store_true", help="first install the programs the pieces run")
    ap.add_argument("--measured", action="store_true", help="with --plan: the stack's bench row")
    return ap


def guide() -> list[str]:
    import textwrap
    wrap = lambda text: textwrap.fill(text, 116, initial_indent=" " * 6, subsequent_indent=" " * 6)  # noqa: E731
    name = ledger.owner()
    out = ["GithubMaster sets up a folder for Claude sessions out of pieces. A stack is a named list of pieces.",
           f'Sessions and notes call the person this PC belongs to "{name}". '
           + ("To be called by name" if name == ledger.NOBODY else "To change that") + ": ghm owner <name>", "",
           "A NEW OR EMPTY FOLDER is made by a start:"]
    for script in sorted((place.loadout() / "starts").glob("*/*/*.py")):
        if script.name != "install.py":
            out += [f'  ghm new {script.stem} <folder> --purpose "<one sentence>"', wrap(catalog.blurb(script))]
    out += ["", "A FOLDER THAT EXISTS gets a stack:"]
    for name in catalog.stacks():
        out += [f"  {name}   ({catalog.plural(len(catalog.lineup([name])))})", wrap(catalog.purpose(name))]
    return out + ["", "  see what a stack would install, installing nothing:  ghm plan <folder> <stack>",
                  "  install it:                                          ghm apply <folder> <stack>",
                  '  leave a piece out; add one, or give it arguments:    --without <piece>   --with "<piece> <arguments>"',
                  "  bring the folder up to date, with the same choices:  ghm apply <folder>"]


def measured(name: str) -> str:
    table = place.home() / "workshop" / "bench" / "STACKS.md"
    try:
        lines = table.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    head = next((line for line in lines if line.startswith("| stack |")), "")
    row = next((line for line in lines if line.startswith(f"| **stack {name}** |")), "") or \
        next((line for line in lines if line.startswith(f"| **{name}** |")), "")
    if not head or not row:
        return ""
    got = dict(zip([c.strip() for c in head.strip("|").split("|")], [c.strip() for c in row.strip("|").split("|")]))
    keep = [f"{key} {got[key]}" for key in ("holds", "read at start", "per shell command", "per edit", "per reply end") if got.get(key)]
    return f"measured ({table.name}, benchGHM): " + "; ".join(keep) if keep else ""


def apply_to(repo: Path, stack: str | None, extra_words: list, without_words: list, plan_only=False, tools=False) -> tuple[int, list]:
    """The whole apply: returns (exit code, stacks applied). Shared with `chain on`, init and update."""
    repo = repo.resolve()
    handle = fitter.lock(repo)
    try:
        fitter.check_settings(repo, plan_only)
        had = catalog.Record.read(repo)
        given = {catalog.typed(words[0]): words[1:] for words in map(shlex.split, extra_words) if words}
        extra = {**had.extra, **{p: a for p, a in given.items() if a or p not in had.extra}}
        without = list(dict.fromkeys([p for p in had.without if p not in given] + [catalog.typed(w) for w in without_words]))
        names = [stack] if stack else had.stacks
        if not names:
            print("\n".join(guide()) + "\n")
            raise SystemExit(f"REFUSED: {repo} has no stack in {catalog.RECORD}, so name one of the stacks above. Nothing was installed.")
        rows = catalog.lineup(names, extra, without)
        record = catalog.Record(list(dict.fromkeys(had.stacks + names)), extra, without)
        header = f"{repo}: stack {', '.join(names)}, {catalog.plural(len(rows))}, in this order"
        code = fitter.fit(repo, rows, record, plan_only, tools, header)
        if not code and not plan_only:
            print("STACK OK " + ", ".join(names))
        return code, names
    finally:
        if handle:
            handle.close()


@verb("apply", help="<folder> [<stack>]: install a stack, or bring the recorded one up to date")
def apply(args: list) -> int:
    a = _parser().parse_args(args)
    if a.repo is None:
        print("\n".join(guide()))
        return 0
    place.sdk("settings_merge").own_repo()
    code, _ = apply_to(a.repo, a.stack, a.extra, a.without, a.plan, a.install_tools)
    if not code and not a.plan:
        ledger.remember(a.repo)
    return code


@verb("plan", help="<folder> <stack>: what a stack would install; installs nothing")
def plan(args: list) -> int:
    a = _parser().parse_args(args)
    if a.repo is None:
        print("\n".join(guide()))
        return 0
    code, _ = apply_to(a.repo, a.stack, a.extra, a.without, plan_only=True)
    if a.measured and a.stack:
        line = measured(a.stack)
        if line:
            print(line)
    return code
