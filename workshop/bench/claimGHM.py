"""claim - which session is building which thing right now, so two sessions never build one thing twice.

    python <GithubMaster>/workshop/bench/claimGHM.py claim <what> --session <id> --branch <branch> [--hours 8]
    python <GithubMaster>/workshop/bench/claimGHM.py release <what> --session <id>
    python <GithubMaster>/workshop/bench/claimGHM.py list [--remote] [--hours 8]
    python <GithubMaster>/workshop/bench/claimGHM.py --selftest

Why: on 2026-11-24 two sessions built the same ticket twice because neither knew of the other. A claim is written
before the work starts and released when it ends. A claim older than --hours is shown as STALE and is never deleted;
a stale claim may be claimed or released by anyone.

Where it lives: workshop/vaults/wayfinder/CLAIMS.md, in the codebook form memory.changelog keeps: L1 holds each
item's current claim, L2 every change with the old value and the reason. Writes go through changelog.py's change(),
so two writers in one clone cannot lose each other's line. The value is one line, `claimed <session> <branch> <UTC>`
or `released <session> <UTC>`.

Why a bench tool and not a piece: only GithubMaster's own sessions (its cloud worktrees) use it. No workspace
installs it, so it sits beside the other tools that run on GithubMaster itself.

What is shared: only what is pushed. `claim` and `list` run `git fetch` (best effort, 20 seconds) and read every
remote branch's copy of CLAIMS.md; the latest claim on an item wins. `list --remote` is the form a SessionStart
hook runs (see the ticket for the one line to add to .claude/settings.json).

Cost every session: none. No model, no tokens. A session that runs `list` pays one process and one git fetch.

Quality floor, written before testing: a second session's claim on an item another session holds fresh is refused
every time the selftest asks (2 tries); a stale claim can be claimed again and is listed STALE, never deleted;
`release` by a session that does not hold a fresh claim is refused; the board passes changelog's `check` after
every write; a claim pushed on another branch is read by `list --remote`.

What it cannot stop: a session that never pulls or fetches; two sessions that claim the same item before either has
pushed (both succeed; the second sees the first at its next fetch); a session that claims and dies (the claim goes
STALE after --hours and is shown until someone releases it).

Measured: the selftest, below. Not measured: any saving; this is a coordination tool, with no bench row.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
BOARD = REPO / "workshop" / "vaults" / "wayfinder" / "CLAIMS.md"
BOARD_RELPATH = "workshop/vaults/wayfinder/CLAIMS.md"
STALE_HOURS = 8
FIELD = "claim"
ITEM = re.compile(r"[a-z0-9][a-z0-9._-]{0,80}\Z")


def load_changelog():
    """changelog.py from the memory.changelog piece, found by its folder name under loadout/, then imported by name."""
    found = [p for p in (REPO / "loadout").rglob("changelog.py") if p.parent.name == "memory.changelog"]
    if len(found) != 1:
        raise SystemExit(f"REFUSED: expected one memory.changelog/changelog.py under loadout/, found {len(found)}")
    sys.path.insert(0, str(found[0].parent))
    import changelog as module
    return module


CL = load_changelog()


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0, tzinfo=None)


def stamp(when: datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%S")


def parse(value: str) -> dict | None:
    """`claimed <session> <branch> <at>` or `released <session> <at>`; anything else is None (not a claim)."""
    parts = value.split()
    if len(parts) == 4 and parts[0] == "claimed":
        return {"state": "claimed", "session": parts[1], "branch": parts[2], "at": parts[3]}
    if len(parts) == 3 and parts[0] == "released":
        return {"state": "released", "session": parts[1], "branch": "", "at": parts[2]}
    return None


def age_hours(at: str, now: datetime) -> float:
    return (now - datetime.strptime(at, "%Y-%m-%dT%H:%M:%S")).total_seconds() / 3600


def holds(claim: dict, now: datetime, hours: float) -> bool:
    """A claim that still counts: claimed, and not older than `hours`."""
    return claim["state"] == "claimed" and age_hours(claim["at"], now) <= hours


def fetch_remote() -> str:
    """`git fetch` of origin, best effort. Returns a note for the reader when it could not be done."""
    try:
        done = subprocess.run(["git", "-C", str(REPO), "fetch", "--quiet", "origin"], capture_output=True,
                              text=True, timeout=20)
        return "" if done.returncode == 0 else "could not fetch origin (" + (done.stderr.strip()[:120] or "no reason") + "): the board is what this clone holds"
    except (OSError, subprocess.TimeoutExpired) as err:
        return f"could not fetch origin ({type(err).__name__}): the board is what this clone holds"


def remote_boards(repo: Path = REPO) -> dict:
    """{branch: CLAIMS.md text} for every remote branch that has the file. Read with git show; nothing is checked out."""
    refs = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname)", "refs/remotes/origin"],
                          capture_output=True, text=True, timeout=20).stdout.split()
    out = {}
    for ref in refs:
        if ref.endswith("/HEAD"):
            continue
        shown = subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{BOARD_RELPATH}"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=20)
        if shown.returncode == 0:
            out[ref.split("refs/remotes/origin/", 1)[-1]] = shown.stdout
    return out


def items_of(text: str) -> dict:
    """{item: claim dict} from one board's text, using changelog's own reader. A board it cannot read is empty."""
    book = CL.read(text.lstrip("﻿"))
    if book["faults"]:
        return {}
    return {item: parse(values.get(FIELD, "")) for item, values in book["now"].items() if parse(values.get(FIELD, ""))}


def merged(local_text: str, remotes: dict) -> dict:
    """The board as seen from here: for each item the claim with the latest `at` across this clone and every remote branch."""
    seen = {}
    for source, text in [("local", local_text), *remotes.items()]:
        for item, claim in items_of(text).items():
            claim = dict(claim, seen_on=source)
            if item not in seen or claim["at"] > seen[item]["at"]:
                seen[item] = claim
    return seen


def local_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig") if path.is_file() else ""


def ensure(path: Path) -> None:
    if not path.is_file():
        CL.new(path, "Claims on the work of GithubMaster's own sessions: which session builds which thing now. A claim "
                     "older than its hours is STALE, never deleted (claimGHM.py).", [FIELD])


def claim(what: str, session: str, branch: str, hours: float = STALE_HOURS, path: Path = BOARD,
          remote: bool = True, now: datetime | None = None) -> str:
    """Claim `what` for `session` on `branch`. Refused while another session holds a fresh claim on it, here or on a
    remote branch. Returns one line. Raises SystemExit with REFUSED: when it is refused."""
    now = now or now_utc()
    if not ITEM.match(what):
        raise CL.Refused(f"`{what}` is not a name: lower case letters, digits, '.', '-' or '_' (it is the item's key)")
    for value, label in ((session, "session"), (branch, "branch")):
        if not value or re.search(r"\s", value) or "|" in value or ">" in value:
            raise CL.Refused(f"{label} `{value}` is empty or holds a space, | or >")
    note = fetch_remote() if remote else ""
    others = {} if not remote else remote_boards(REPO)
    current = merged(local_text(path), others).get(what)
    if current and current["session"] != session and holds(current, now, hours):
        raise CL.Refused(f"{what} is held by {current['session']} on {current['branch']} since {current['at']} UTC "
                         f"({age_hours(current['at'], now):.1f} h ago, seen on {current['seen_on']}); not claimed")
    ensure(path)
    value = f"claimed {session} {branch} {stamp(now)}"
    changed = CL.change(path, [(what, FIELD, value)], f"claim by {session} on {branch}", stamp(now))
    return ("claimed" if changed else "already claimed by this session") + f": {what} for {session} on {branch}" + \
        (f"\n{note}" if note else "")


def release(what: str, session: str, hours: float = STALE_HOURS, path: Path = BOARD, now: datetime | None = None) -> str:
    """Release `what`. Only the session that holds it may, or anyone once the claim is stale."""
    now = now or now_utc()
    if not path.is_file():
        raise CL.Refused(f"{BOARD_RELPATH} does not exist: nothing is claimed here")

    def build(book):
        current = parse(book["now"].get(what, {}).get(FIELD, ""))
        if not current or current["state"] != "claimed":
            raise CL.Refused(f"{what} is not claimed in this clone: nothing to release")
        if current["session"] != session and holds(current, now, hours):
            raise CL.Refused(f"{what} is held by {current['session']}, not {session}; only it may release it")
        return [(what, FIELD, f"released {session} {stamp(now)}")]

    changed = CL.change(path, build, f"released by {session}", stamp(now))
    return f"released: {what} by {session}" if changed else "unchanged"


def listing(hours: float = STALE_HOURS, path: Path = BOARD, remote: bool = False, now: datetime | None = None) -> list[str]:
    """Every open claim, the newest first. Each line says the age and whether the claim is STALE."""
    now = now or now_utc()
    lines = []
    note = fetch_remote() if remote else ""
    if note:
        lines.append(note)
    board = merged(local_text(path), remote_boards(REPO) if remote else {})
    open_claims = [(item, c) for item, c in board.items() if c["state"] == "claimed"]
    if not open_claims:
        lines.append("open claims: none")
    for item, c in sorted(open_claims, key=lambda pair: pair[1]["at"], reverse=True):
        stale = "" if holds(c, now, hours) else f" STALE (older than {hours:g} h: release it or claim it)"
        lines.append(f"open: {item} | {c['session']} on {c['branch']} | {c['at']} UTC, {age_hours(c['at'], now):.1f} h{stale} | seen on {c['seen_on']}")
    return lines


def main(argv: list[str]) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="which session builds which thing now (see the module docstring)")
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="verb")
    for name in ("claim", "release"):
        p = sub.add_parser(name)
        p.add_argument("what")
        p.add_argument("--session", required=True)
        if name == "claim":
            p.add_argument("--branch", required=True)
            p.add_argument("--no-remote", action="store_true", help="this clone only; do not fetch")
        p.add_argument("--hours", type=float, default=STALE_HOURS)
    ls = sub.add_parser("list")
    ls.add_argument("--remote", action="store_true", help="also read every fetched remote branch's board")
    ls.add_argument("--hours", type=float, default=STALE_HOURS)
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if a.verb == "claim":
        print(claim(a.what, a.session, a.branch, a.hours, remote=not a.no_remote))
    elif a.verb == "release":
        print(release(a.what, a.session, a.hours))
    elif a.verb == "list":
        print("\n".join(listing(a.hours, remote=a.remote)))
    else:
        ap.print_help()
        return 2
    return 0


def selftest() -> int:
    """Every check here can fail. Runs on a scratch board and a scratch git repo, never on the real board."""
    failed = []

    def check(label: str, ok: bool) -> None:
        print(("ok   " if ok else "FAIL ") + label)
        if not ok:
            failed.append(label)

    def attempt(fn, *args, **kw) -> str:
        try:
            return fn(*args, **kw)
        except SystemExit as err:
            return f"REFUSED: {err}"

    def refused(fn, *args, **kw) -> bool:
        try:
            fn(*args, **kw)
        except SystemExit as err:
            return "REFUSED" in str(err)
        return False

    with tempfile.TemporaryDirectory(prefix="claimGHM-") as tmp:
        board = Path(tmp) / "CLAIMS.md"
        t0 = now_utc() - timedelta(hours=50)   # fake clock: changelog refuses a date more than a day ahead of the real one
        at = lambda hours: t0 + timedelta(hours=hours)  # noqa: E731
        kw = dict(path=board, remote=False)
        out = claim("ticket-23", "s1", "b1", now=t0, **kw)
        check("first claim is written", "claimed: ticket-23 for s1 on b1" in out and board.is_file())
        check("the board passes changelog's check", CL.read(board.read_text(encoding="utf-8"))["faults"] == [])
        check("a second session is refused while the claim is fresh",
              refused(claim, "ticket-23", "s2", "b2", now=at(1), **kw))
        check("the same session may refresh its own claim",
              "ticket-23 for s1" in claim("ticket-23", "s1", "b1", now=at(1), **kw))
        check("a stale claim (9 h, limit 8) can be claimed by another session",
              "s3" in attempt(claim, "ticket-23", "s3", "b3", now=at(10), **kw))
        stale_lines = [line for line in listing(path=board, now=at(30)) if "ticket-23" in line]
        check("a stale claim (20 h old at 30 h) is still listed, marked STALE, and not deleted",
              len(stale_lines) == 1 and "STALE" in stale_lines[0])
        check("a stale claim may be released by a session that does not hold it",
              "released: ticket-23 by s9" in attempt(release, "ticket-23", "s9", path=board, now=at(30)))
        claim("ticket-23", "s3", "b3", now=at(31), **kw)
        check("the holder of a fresh claim releases it", "released: ticket-23 by s3" in attempt(release, "ticket-23", "s3", path=board, now=at(31)))
        check("a released item is not listed", not any("ticket-23" in line for line in listing(path=board, now=at(31))))
        check("release of an unclaimed item is refused", refused(release, "ticket-23", "s3", path=board, now=at(32)))
        claim("ticket-24", "s4", "b4", now=at(40), **kw)
        check("a fresh claim by another session is refused again", refused(claim, "ticket-24", "s5", "b5", now=at(41), **kw))
        check("release by a non-holder of a fresh claim is refused", refused(release, "ticket-24", "s5", path=board, now=at(41)))
        check("a bad item name is refused", refused(claim, "Bad Name", "s1", "b1", now=at(0), **kw))
        check("a value with | is refused", refused(claim, "ticket-25", "s|1", "b1", now=at(0), **kw))
        check("the board still passes changelog's check after all writes",
              CL.read(board.read_text(encoding="utf-8"))["faults"] == [])
        history = CL.read(board.read_text(encoding="utf-8"))["log"]
        check("every change is in the log with its old value", len(history) >= 6 and history[1][3] != "")

        repo = Path(tmp) / "repo"
        repo.mkdir()
        git = lambda *args: subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)  # noqa: E731
        if git("init", "-q", "--template=").returncode == 0:
            git("config", "user.email", "t@example.invalid")
            git("config", "user.name", "selftest")
            # 2026-12-04: shut out the machine's signer, hooks and line-ending choices in this throwaway repo
            for k, v in (("commit.gpgsign", "false"), ("core.hooksPath", os.devnull), ("core.autocrlf", "false"),
                         ("core.safecrlf", "false")):
                git("config", k, v)
            (repo / "workshop" / "vaults" / "wayfinder").mkdir(parents=True)
            rb = repo / BOARD_RELPATH
            CL.new(rb, "remote test", [FIELD])
            CL.change(rb, [("ticket-30", FIELD, f"claimed s7 b7 {stamp(now_utc())}")], "remote test", stamp(now_utc()))
            git("add", "-A")
            git("commit", "-q", "-m", "remote test")
            head = git("rev-parse", "HEAD").stdout.strip()
            git("update-ref", "refs/remotes/origin/b7", head)
            remotes = remote_boards(repo)
            check("a claim pushed on another branch is read from its remote ref", "b7" in remotes)
            seen = merged("", remotes)
            check("merged view shows the remote claim, labelled with its branch",
                  seen.get("ticket-30", {}).get("seen_on") == "b7")
            git("update-ref", "-d", "refs/remotes/origin/b7")
        else:
            check("git is available for the remote-board test", False)

    print("claimGHM selftest: " + ("ALL OK" if not failed else f"{len(failed)} FAILED: " + "; ".join(failed)))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
