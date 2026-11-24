"""The delta chain: one block a commit range, appended by code whenever a reply ends with HEAD moved; read from the tail.

    Stop and SessionStart hook:  python -S -B .claude/hooks/delta_chain.py
    python delta_chain.py find <word> [<word> ...] [--repo R]   every older block holding all the words, newest first
    python delta_chain.py backfill [repo]                       seed the chain from git: one block a first-parent commit
    python delta_chain.py --selftest

The chain lives in the git folder beside packet.state's packet (ghm-deltas.md) and is only ever appended. A block:
`## <from>..<to> <date> (<n> commits)`, then the task as the owner last typed it, the commits' subjects and every
file the range changed. Stop appends a block when HEAD is not where the last block ended (the first block starts
where HEAD stood when the session began). SessionStart (not a resume) gives the last block only, cut to TAIL bytes,
and says how to look further back. The task, the transcript and git are read with state_packet's own functions;
standard library only.
"""

import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "packet.state")]   # installed beside state_packet.py, then in GithubMaster
from state_packet import began, git, saved_at, short, transcript  # noqa: E402

TAIL = 900                                                       # bytes of the last block given at a session start
TOP = "# Delta chain (by code; one block a commit range, appended, never edited)\n"
ENDS = re.compile(r"^## \S*\.\.(\S+) ", re.M)


def chain(repo: Path) -> Path | None:
    saved = saved_at(repo)
    return saved.with_name("ghm-deltas.md") if saved else None


def block(repo: Path, start: str, end: str, asked: str) -> str:
    span = [f"{start}..{end}"] if start else ["-1", end]
    commits = git(repo, "log", "--reverse", "--format=%h %s", *span).splitlines()
    files = git(repo, "diff", "--name-only", start, end) if start else git(repo, "show", "--name-only", "--format=", end)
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
    ends = ENDS.findall(text)
    since = began(transcript_path)
    start = ends[-1] if ends else (git(repo, "rev-list", "-1", "--abbrev-commit", f"--before={since}", "HEAD") if since else "")
    if start == head or (ends and git(repo, "rev-parse", start) == git(repo, "rev-parse", head)):
        return ""
    new = block(repo, start, head, transcript(transcript_path)[0])
    at.write_text(text + new, encoding="utf-8")
    return new


def backfill(repo: Path, at: Path | None = None) -> int:
    """One block a first-parent commit, oldest first, for a repo that had history before the chain."""
    at = at or chain(repo)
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
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    run = lambda *a: subprocess.run(["git", *a], cwd=repo, capture_output=True)  # noqa: E731
    run("init", "-q"); run("config", "user.email", "t@t"); run("config", "user.name", "t")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
    run("add", "a.py"); run("commit", "-q", "-m", "start")
    log = repo.parent / (repo.name + ".jsonl")
    log.write_text(json.dumps({"type": "user", "timestamp": "2000-01-01T00:00:00Z",
                               "message": {"content": "add rsi to bars"}}), encoding="utf-8")
    stop = {"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log)}
    for number, name in enumerate(("bars.py", "rsi.py", "streak.py")):
        (repo / name).write_text(f"n = {number}\n", encoding="utf-8")
        run("add", name); run("commit", "-q", "-m", f"add {name}")
        reply(stop)
        reply(stop)                                              # HEAD did not move: no second block
    text = chain(repo).read_text(encoding="utf-8")
    bad += [f"{len(blocks(text))} blocks for three moves of HEAD"] * (len(blocks(text)) != 3)
    bad += ["the first block does not start before the session's first commit"] * ("add a.py" in text or "start" in text.split("## ")[1])
    bad += ["the oldest move is not found from the chain"] * (len(find(text, ["bars.py"])) != 1 or "add rsi" not in find(text, ["bars.py"])[0])
    given = json.dumps(reply({"hook_event_name": "SessionStart", "cwd": str(repo), "source": "clear"}))
    bad += ["a start was not given the last block alone"] * ("streak.py" not in given or "rsi.py," in given or "3 deltas" not in given)
    bad += ["a resume was given the chain (its context is whole)"] * (reply({**stop, "hook_event_name": "SessionStart", "source": "resume"}) is not None)
    seeded = backfill(repo, repo / "seed.md")
    bad += [f"backfill made {seeded} blocks for 4 commits"] * (seeded != 4 or len(blocks((repo / "seed.md").read_text(encoding="utf-8"))) != 4)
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
        print(f"{backfill(Path(args[1] if len(args) > 1 else '.'))} blocks written")
        sys.exit(0)
    if args[:1] == ["find"]:
        where = Path(args[args.index("--repo") + 1]) if "--repo" in args else Path(".")
        words = [w for w in args[1:] if w != "--repo" and w != str(where)]
        at = chain(where)
        hits = find(at.read_text(encoding="utf-8"), words) if at and at.is_file() else []
        print("\n\n".join(hits) or "no block holds all of: " + " ".join(words))
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.read() or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                            # a chain that cannot be added to is no reason to stop
        pass
    sys.exit(0)
