"""The records verbs: what sessions spent (usage, pulse), many PRs at once (fleet), the repo's own past (almanac,
fortune), word-math (spell), and the context switchboard (context, run as its piece's own instrument)."""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from engine import fleet, history, ledgerbook, place, spells
from engine.registry import verb


@verb("usage", help="<folder> [--week]: what its sessions spent")
def usage(args: list) -> int:
    ap = argparse.ArgumentParser(prog="ghm usage", description="what a workspace's sessions spent, from Claude Code's transcripts")
    ap.add_argument("repo")
    ap.add_argument("--last", type=int, default=15, help="sessions shown (default 15)")
    ap.add_argument("--week", action="store_true", help="one row per week")
    ap.add_argument("--anatomy", nargs="?", const="", metavar="SESSION",
                    help="where one session's context came from (the newest, or the one whose id starts with SESSION)")
    ap.add_argument("--replies", action="store_true", help="the owner's replies a session could have prevented")
    a = ap.parse_args(args)
    repo = Path(a.repo).resolve()
    holder, folders = ledgerbook.holders(repo)
    if a.replies:
        paths = sorted((p for folder in folders for p in folder.glob("*.jsonl")), key=lambda p: p.stat().st_mtime)
        print("\n".join(ledgerbook.replies(paths[-a.last:])))
        return 0
    rows = ledgerbook.sittings(repo)
    if not rows:
        print(f"No Claude Code transcripts found for {repo.as_posix()}, its worktrees or any folder above it.")
        return 0
    if holder != repo:
        print(f"No session began in {repo.as_posix()}. These began in {holder.as_posix()}, which holds it "
              "(a session over several repos); what they spent is not split by repo.\n")
    if a.anatomy is not None:
        paths = sorted((p for folder in folders for p in folder.glob("*.jsonl") if p.stem.startswith(a.anatomy)),
                       key=lambda p: p.stat().st_mtime)
        print("\n".join(ledgerbook.anatomy(paths[-1])) if paths else f"No session whose id starts with {a.anatomy!r}.")
        return 0
    shown = rows[-a.last:]
    print("\n".join(ledgerbook.table(ledgerbook.weekly(rows), False) if a.week else ledgerbook.table(shown, True)))
    unread = sum(row["unread"] for row in rows)
    if unread:
        print(f"\n{unread} transcript lines could not be read (the format may have changed); they are left out.")
    print("\n" + "\n".join(ledgerbook.scoreboard(rows if a.week else shown)))
    return 0


@verb("pulse", help="[<folder>]: where the last session leaked usage against the norm")
def pulse(args: list) -> int:
    pick = args[args.index("--session") + 1] if "--session" in args[:-1] else ""
    rest = [a for a in args if not a.startswith("--") and a != pick]
    repo = Path(rest[0] if rest else Path.cwd()).resolve()
    name, said = ledgerbook.pulse(repo, pick=pick)
    if not name:
        print("pulseGHM: no session transcript for this workspace" + (f" starting {pick}" if pick else ""))
    elif not said:
        print(f"pulseGHM: session {name}: the pulse is even")
    else:
        print(f"pulseGHM: session {name} leaked at {len(said)} point(s):\n" + "\n".join("  " + line for line in said))
    return 0


@verb("fleet", help="census|collisions|leaks: many sessions' pull requests at once")
def fleet_verb(args: list) -> int:
    return fleet.main(args)


def _cut_short_told() -> bool:
    """A one-commit copy of a two-commit repo is told "cannot tell"; with the rest fetched it counts 2."""
    with tempfile.TemporaryDirectory() as tmp:
        repo, short = Path(tmp) / "repo", Path(tmp) / "short"
        history._git(Path(tmp), "init", "-q", str(repo))
        for name in ("one", "two"):
            history._git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", "commit", "-q",
                         "--allow-empty", "--no-verify", "-m", name)
        history._git(repo, "clone", "-q", "--depth", "1", repo.resolve().as_uri(), str(short))
        told = history.almanac_lines(history.almanac(short))
        history.commits_of(short)
        history._git(short, "fetch", "-q", "--unshallow")
        return "cannot tell" in told[0] and history.almanac(short)["commits"] == 2


@verb("almanac", help="[--json] [--repo <folder>]: records from a repo's git history")
def almanac(args: list) -> int:
    ap = argparse.ArgumentParser(prog="almanacGHM.py", description="GithubMaster's almanac, from its own git history.")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--repo", default=str(place.home()))
    ap.add_argument("--today")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(args)
    if a.selftest:
        ok = history.almanac_lines({"commits": 0}) == ["GithubMaster almanac: no commits yet."] and _cut_short_told()
        print("ALMANAC OK" if ok else "ALMANAC FAILED")
        return 0 if ok else 1
    r = history.almanac(Path(a.repo), datetime.date.fromisoformat(a.today) if a.today else None)
    print(json.dumps(r, indent=1) if a.json else "\n".join(history.almanac_lines(r)))
    return 0


@verb("fortune", help="[--seed N|--today]: one lesson from the repo's own notes")
def fortune(args: list) -> int:
    ap = argparse.ArgumentParser(prog="fortuneGHM.py", description="a fortune cookie from the repo's own hard-won lessons")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--all-sources", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(args)
    root = place.home()
    if a.selftest:
        ok = history.fortune(root, 1) == history.fortune(root, 1)
        print("FORTUNE OK" if ok else "FORTUNE FAILED")
        return 0 if ok else 1
    if a.all_sources:
        found, total = history.lessons(root), 0
        for source, items in sorted(found.items(), key=lambda kv: -len(kv[1])):
            print(f"{len(items):4d}  {source}")
            total += len(items)
        print(f"{total:4d}  total in {len(found)} sources")
        return 0
    got = history.fortune(root, a.seed, a.today)
    if not got:
        print("no lessons found")
        return 1
    print(f'"{got[1]}" ({got[0]})')
    return 0


@verb("spell", help="'<a-b-c = word>' --meaning \"<line>\": word-math")
def spell(args: list) -> int:
    return spells.main(args)


@verb("context", help="[show|adopt|on|quiet|off|cap|budget|move|lever|rent|release ...]: every hook a slot with a switch")
def context(args: list) -> int:
    board = place.loadout() / "kits" / "limit" / "switchboard" / "switchboard.base" / "switchboard.py"
    sys.stdout.flush()
    return subprocess.run([sys.executable, "-B", str(board), *(args or ["show"])]).returncode


@verb("latest", help="[<folder>]: is this the newest GithubMaster, and which preset is on")
def latest(args: list) -> int:
    sys.stdout.flush()
    return subprocess.run([sys.executable, "-B", str(place.loadout() / "latestGHM.py"), *args]).returncode
