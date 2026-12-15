"""The delta chain: one block a commit range, appended by code whenever a reply ends with HEAD moved; read from the tail.

    Stop and SessionStart hook:  python -S -B .claude/hooks/delta_chain.py
    python delta_chain.py find <word> [<word> ...] [--repo R]   every older block holding all the words, newest first
    python delta_chain.py backfill [repo]                       seed the chain from git: one block a first-parent commit
    python delta_chain.py --selftest

The chain lives in the git folder beside packet.state's packet (ghm-deltas.md) and is only ever appended. A block:
`## <from>..<to> <date> (<n> commits)`, then the task as the owner last typed it, the commits' subjects and every
file the range changed. Stop appends a block when HEAD is not where the last block ended (the first block starts
where HEAD stood when the session began, at the repo's first commit when the session made it; with no transcript,
the first reply's end only notes where HEAD stands). SessionStart (not a resume) gives the last block only, cut to TAIL bytes,
and says how to look further back. The task, the transcript and git are read with state_packet's own functions;
standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "packet.state")]   # installed beside state_packet.py, then in GithubMaster
from state_packet import began, git, saved_at, short, transcript  # noqa: E402

TAIL = 900                                                       # bytes of the last block given at a session start
COST = 1030                                                      # TAIL with the header and the find line: all a start gets
TOP = "# Delta chain (by code; one block a commit range, appended, never edited)\n"
ENDS = re.compile(r"^## \S*\.\.(\S+) ", re.M)
BASE = re.compile(r"^HEAD at (\S+) when the chain began", re.M)   # no session start known: where the first block starts


def chain(repo: Path) -> Path | None:
    saved = saved_at(repo)
    return saved.with_name("ghm-deltas.md") if saved else None


def block(repo: Path, start: str, end: str, asked: str) -> str:
    span = f"{start}..{end}" if start else end                  # no start: every commit up to end (a repo born in the session)
    commits = git(repo, "log", "--reverse", "--format=%h %s", span).splitlines()
    files = git(repo, "diff", "--name-only", start, end) if start else "\n".join(
        dict.fromkeys(git(repo, "log", "--reverse", "--name-only", "--format=", end).split()))
    return (f"\n## {start or 'root'}..{end} {time.strftime('%Y-%m-%d %H:%M')} ({len(commits)} commits)\n"
            f"asked: {short(asked, 300) or '(not from a session)'}\n"
            f"commits: {'; '.join(commits)}\nfiles: {', '.join(files.splitlines()) or 'none'}\n")


def blocks(text: str) -> list[str]:
    return ["## " + part.strip() for part in text.split("\n## ")[1:]]


def append(repo: Path, transcript_path: str | None, at: Path | None = None) -> str:
    """Add the block for HEAD's move since the chain's last block; '' when HEAD has not moved."""
    at = at or chain(repo)
    head = git(repo, "rev-parse", "--short", "HEAD")
    if at is None or not head:
        return ""
    text = at.read_text(encoding="utf-8") if at.is_file() else TOP
    ends, base, since = ENDS.findall(text), BASE.findall(text), began(transcript_path)
    if not ends and not base and not since:                      # where HEAD stood at the start is not known: note it now
        at.write_text(text + f"HEAD at {head} when the chain began\n", encoding="utf-8")
        return ""
    start = (ends or base)[-1] if ends or base else git(repo, "rev-list", "-1", "--abbrev-commit", f"--before={since}", "HEAD")
    if start == head or (ends and git(repo, "rev-parse", start) == git(repo, "rev-parse", head)):
        return ""
    new = block(repo, start, head, transcript(transcript_path)[0])
    at.write_text(text + new, encoding="utf-8")
    return new


def backfill(repo: Path, at: Path | None = None) -> int:
    """One block a first-parent commit, oldest first, for a repo that had history before the chain; never over a chain."""
    at = at or chain(repo)
    if at is None or at.is_file():
        return 0
    rows = git(repo, "log", "--first-parent", "--reverse", "--format=%h %p").splitlines()
    text = TOP + "".join(block(repo, (row.split() + [""])[1], row.split()[0], "") for row in rows)
    at.write_text(text, encoding="utf-8")
    return len(rows)


def find(text: str, words: list[str]) -> list[str]:
    return [b for b in reversed(blocks(text)) if all(w.lower() in b.lower() for w in words)]


def reply(told: dict) -> dict | None:
    repo = Path(told.get("cwd") or ".")
    if told.get("hook_event_name") == "Stop":
        append(repo, told.get("transcript_path"))
        return None
    at = chain(repo)
    if told.get("hook_event_name") != "SessionStart" or told.get("source") == "resume" or not (at and at.is_file()):
        return None
    every = blocks(at.read_text(encoding="utf-8"))
    if not every:
        return None
    last = every[-1].encode("utf-8")
    said = last[:TAIL].decode("utf-8", "ignore") + (" …" if len(last) > TAIL else "")
    return {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext":
            f"Last of {len(every)} deltas in the chain (by code):\n{said}\nOlder ones: "
            "python -S -B .claude/hooks/delta_chain.py find <word> [<word> ...]"}}


def selftest() -> int:
    import os
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    GIT = ["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
           "-c", "core.safecrlf=false", "-c", "user.name=t", "-c", "user.email=t@t"]   # 2026-12-04: nothing from the machine's git config
    run = lambda *a: subprocess.run([*GIT, *a], cwd=repo, capture_output=True)  # noqa: E731
    run("init", "-q", "--template=")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run("add", "a.py")
    subprocess.run([*GIT, "commit", "-q", "-m", "start"], cwd=repo, capture_output=True,
                   env={**os.environ, "GIT_COMMITTER_DATE": "2000-01-01T00:00:00Z"})
    log = repo.parent / (repo.name + ".jsonl")                   # the session began after "start", before the rest
    log.write_text(json.dumps({"type": "user", "timestamp": "2010-01-01T00:00:00Z",
                               "message": {"content": "add rsi to bars"}}), encoding="utf-8")
    stop = {"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)}
    reply(stop)                                                  # HEAD did not move since the session began: no block
    bad += ["a block was written with HEAD where the session began"] * bool(blocks(chain(repo).read_text(encoding="utf-8"))
                                                                             if chain(repo).is_file() else [])
    (repo / "pre.py").write_text("p = 0\n", encoding="utf-8")
    run("add", "pre.py"); run("commit", "-q", "-m", "add pre.py")
    for number, name in enumerate(("bars.py", "rsi.py", "streak.py")):
        (repo / name).write_text(f"n = {number}\n", encoding="utf-8")
        run("add", name); run("commit", "-q", "-m", f"add {name}")
        reply(stop)
        reply(stop)                                              # HEAD did not move: no second block
    text = chain(repo).read_text(encoding="utf-8")
    bad += [f"{len(blocks(text))} blocks for three moves of HEAD"] * (len(blocks(text)) != 3)
    bad += ["the first block's two commits are not both in it"] * ("files: bars.py, pre.py" not in blocks(text)[0] or "2 commits" not in blocks(text)[0])
    bad += ["the first block does not start before the session's first commit"] * ("add a.py" in text or "start" in text.split("## ")[1])
    bad += ["the oldest move is not found from the chain"] * (len(find(text, ["bars.py"])) != 1 or "add rsi" not in find(text, ["bars.py"])[0])
    given = json.dumps(reply({"hook_event_name": "SessionStart", "cwd": str(repo), "source": "clear"}))
    bad += ["a start was not given the last block alone"] * ("streak.py" not in given or "rsi.py," in given or "3 deltas" not in given)
    bad += ["a resume was given the chain (its context is whole)"] * (reply({**stop, "hook_event_name": "SessionStart", "source": "resume"}) is not None)
    chain(repo).write_text(text + "\n## a..b " + "x" * 2000 + "\n", encoding="utf-8")
    given = reply({"hook_event_name": "SessionStart", "cwd": str(repo), "source": "clear"})["hookSpecificOutput"]["additionalContext"]
    bad += [f"a long last block gave {len(given.encode())} bytes, over {COST}"] * (len(given.encode()) > COST)
    bad += [f"backfill wrote over a live chain ({backfill(repo)} blocks)"] * (backfill(repo) != 0 or chain(repo).read_text(encoding="utf-8") != text + "\n## a..b " + "x" * 2000 + "\n")
    seeded = backfill(repo, repo / "seed.md")
    bad += [f"backfill made {seeded} blocks for 5 commits"] * (seeded != 5 or len(blocks((repo / "seed.md").read_text(encoding="utf-8"))) != 5)
    born = Path(tempfile.mkdtemp())                              # a repo whose first commit is the session's
    git_born = lambda *a: subprocess.run([*GIT, *a], cwd=born, capture_output=True)  # noqa: E731
    git_born("init", "-q", "--template=")
    for name in ("f1.py", "f2.py", "f3.py"):
        (born / name).write_text("y = 1\n", encoding="utf-8")
        git_born("add", name); git_born("commit", "-q", "-m", f"commit {name[1]}")
    append(born, str(log), born / "chain.md")
    bad += ["a repo born in the session: the first block lacks its first commits"] * (len(find((born / "chain.md").read_text(encoding="utf-8"), ["files: f1.py, f2.py, f3.py", "3 commits"])) != 1)
    append(born, None, born / "bare.md")
    bad += ["with no transcript the first reply's end wrote a block"] * bool(blocks((born / "bare.md").read_text(encoding="utf-8")))
    (born / "f4.py").write_text("y = 4\n", encoding="utf-8"); git_born("add", "f4.py"); git_born("commit", "-q", "-m", "commit 4")
    append(born, None, born / "bare.md")
    bad += ["with no transcript a later move of HEAD was not one block of its own commit"] * (
        [b.count("commit ") for b in blocks((born / "bare.md").read_text(encoding="utf-8"))] != [1])
    bad += ["outside git it did something"] * (append(Path(tempfile.mkdtemp()), None) != "")
    for item in bad:
        print("  " + item)
    print("DELTA CHAIN FAILED" if bad else "DELTA CHAIN OK (three moves, three blocks; the tail given; the oldest found)")
    return 1 if bad else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args[:1] == ["backfill"]:
        print(f"{backfill(Path(args[1] if len(args) > 1 else '.'))} blocks written (none when a chain is already there)")
        sys.exit(0)
    if args[:1] == ["find"]:
        where = Path(args[args.index("--repo") + 1]) if "--repo" in args else Path(".")
        words = [w for w in args[1:] if w != "--repo" and w != str(where)]
        at = chain(where)
        hits = find(at.read_text(encoding="utf-8"), words) if at and at.is_file() else []
        print("\n\n".join(hits) or "no block holds all of: " + " ".join(words))
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        answer = reply(event)
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                            # a chain that cannot be added to is no reason to stop
        pass
    sys.exit(0)
