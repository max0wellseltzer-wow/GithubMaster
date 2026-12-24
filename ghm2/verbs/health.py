"""doctor, ready and uninstall: is a workspace whole, are its programs here, and taking GithubMaster out."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from engine import health, ledger, place, programs, rehearsal, tools
from engine.registry import VERBS, verb


@verb("doctor", help="[<folder>...]: whether a workspace's pieces are present, current and running")
def doctor(args: list) -> int:
    if "--settings" in args:
        folders = [a for a in args if not a.startswith("--")] or ["."]
        found = []
        for folder in folders:
            path = Path(folder) / ".claude" / "settings.json"
            text = path.read_text(encoding="utf-8-sig", errors="replace") if path.is_file() else "{}"
            found += health.shape(text, f"{folder}/.claude/settings.json")
        print("\n".join(found) or "SETTINGS OK")
        return 1 if found else 0
    folders = [Path(a) for a in args if not a.startswith("--")] or [Path.cwd()]
    bad = 0
    for folder in folders:
        found = health.faults(folder.resolve())
        bad += len(found)
        print(f"{folder}: " + ("alive" if not found else f"{len(found)} faults"))
        print("".join(f"    {line}\n" for line in found), end="")
    print(f"{'ALIVE' if not bad else 'NOT ALIVE'}: {bad} faults")
    return 1 if bad else 0


@verb("ready", help="[<folder>|--all] [--install-tools]: the programs the pieces run")
def ready(args: list) -> int:
    install = "--install-tools" in args
    if "--all" in args:
        gaps = {name: ["--all"] for name in programs.programs() if not programs.there(name)}
        where, fixer = "--all", "ghm ready"
    else:
        folders = [a for a in args if not a.startswith("--")]
        repo = Path(folders[0] if folders else Path.cwd()).resolve()
        gaps = programs.missing(tools.pieceset(repo))
        where, fixer = repo.as_posix(), None
    if gaps and install:
        print("\n".join(tools.install(gaps)))
        gaps = ({name: users for name, users in gaps.items() if not programs.there(name)} if "--all" in args
                else programs.missing(tools.pieceset(repo)))
    if gaps:
        print(programs.banner(gaps, where, fixer))
    print("ALL READY" if not gaps else f"NOT READY: {', '.join(gaps)}")
    return 1 if gaps else 0


@verb("uninstall", help="<folder> [--yes] | --self [--yes]: GithubMaster's pieces out; without --yes only shows")
def uninstall(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm uninstall", description="Take GithubMaster out of a workspace, or off this PC.")
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--self", dest="whole", action="store_true", help="GithubMaster off this PC, each tracked workspace first")
    ap.add_argument("--yes", action="store_true", help="do it; without this, only show what would be done")
    given = ap.parse_args(args)
    if not given.whole:
        if not given.repo:
            raise SystemExit("REFUSED: name the workspace: ghm uninstall <repo> [--yes], or ghm uninstall --self")
        return rehearsal.excise(given.repo.resolve(), given.yes)
    bad = sum(bool(rehearsal.excise(repo, given.yes)) for repo in ledger.known() if repo.is_dir() and ledger.is_workspace(repo))
    if bad:
        raise SystemExit("STOPPED: a workspace could not be cleaned (above). GithubMaster stays on this PC.")
    data = place.data()
    if not given.yes:
        print(f"WOULD ALSO remove {data} and the file-manager entries. Nothing was changed: add --yes to do it.")
        return 0
    if "shell-integration" in VERBS:
        VERBS["shell-integration"](["remove"])
    if place.home() == data / "home":
        shutil.rmtree(data, ignore_errors=True)
    else:
        for name in ("workspaces.txt", "home.txt", "token", "source.txt"):
            (data / name).unlink(missing_ok=True)
    print("GithubMaster's files are off this PC. Last step, the command itself:\n  uv tool uninstall githubmaster"
          "\n  (or, if pip installed it: python -m pip uninstall githubmaster)")
    return 0
