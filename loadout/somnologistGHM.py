"""somnologistGHM, GithubMaster's sleep doctor (GHM marks a tool that lives in GithubMaster). Finds work that fell
asleep and was never woken or put to rest: worktrees and branches that sessions started and left. It reads only: it
removes nothing, ever; a needle is a command for a person to run.

    python <GithubMaster>/loadout/somnologistGHM.py <repo> [<repo> ...]   one line per finding, exit 1 if any
    python <GithubMaster>/loadout/somnologistGHM.py --start <repo>        the same for a SessionStart hook: silent
                                                                         when nothing sleeps, never exit 1, a finding
                                                                         told to one session and not again for a day
    python <GithubMaster>/loadout/somnologistGHM.py --selftest

Sessions start many worktrees and branches (`claude -w`, `.claude/worktrees/<name>`). The leftovers cost disk,
confuse later sessions (which copy is current?) and hold locks. Not duplicated: watch_retro.py lists unmerged
branches once a week; claimGHM.py tracks which session builds what. This one finds what is asleep right now.

Findings (each line reads `<point>  <what>  needle: <command>`):
  sleeping    a worktree (not the main one) whose last commit AND newest file are older than SLEEP_DAYS
  ghost       a worktree registered but its folder is gone
  rested      local branches fully merged into the default branch, checked out nowhere (RESTED_NAMED named)
  drifted     a local branch whose upstream is gone
              (neither when the branch was made or moved in the last SLEEP_DAYS: that is new work)
  dreaming    a folder under .claude/worktrees/ that is no registered worktree (a leftover copy)
  heavy sleep sleeping worktrees and dreaming folders together over HEAVY bytes
--start skips the size scan (and so `heavy sleep`) when there are more than FAST_MAX worktrees.
Cost to a session: 0 bytes while nothing sleeps; one line per finding, once a day.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acupuncturistGHM import answer, ask, git  # noqa: E402   the clinic's one git helper

SLEEP_DAYS = 3
HEAVY = 500_000_000         # bytes
SCAN_CAP = 5000             # files looked at for the newest mtime
RESTED_NAMED = 10
FAST_MAX = 20
SKIP = {".git", "node_modules", ".venv"}
TOLD = "somnologist-told.json"      # in the repository's shared git folder, so its worktrees share it
REMIND = 24 * 3600




def common(repo: Path) -> Path | None:
    """The git folder every worktree of the repository shares: where what was told is kept."""
    out, code = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(out) if code == 0 and out else None


def size(path: Path) -> int:
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != ".git"]
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def newest(path: Path) -> float:
    """Newest file mtime under path, skipping .git, node_modules, .venv, after at most SCAN_CAP files."""
    best, seen = 0.0, 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for name in files:
            if name == ".git":                  # a worktree's pointer file, rewritten by git itself
                continue
            try:
                best = max(best, os.lstat(os.path.join(root, name)).st_mtime)
            except OSError:
                pass
            seen += 1
            if seen >= SCAN_CAP:
                return best
    return best


def mb(n: float) -> str:
    return f"{n / 1_000_000:.0f} MB" if n >= 1_000_000 else f"{n / 1000:.0f} KB"


def line(point: str, what: str, needle: str) -> str:
    return f"{point.ljust(12)}{what}  needle: {needle}"


def worktrees(repo: Path) -> list[dict]:
    out, code = git(repo, "worktree", "list", "--porcelain")
    found, cur = [], {}
    for row in (out.splitlines() + [""] if code == 0 else []):
        if not row:
            if cur:
                found.append(cur)
            cur = {}
        elif row.startswith("worktree "):
            cur["path"] = row[9:]
        elif row.startswith("branch "):
            cur["branch"] = row[7:].removeprefix("refs/heads/")
        elif row == "detached":
            cur["branch"] = "(detached)"
        elif row.startswith("prunable"):
            cur["prunable"] = True
    return found


def default_branch(repo: Path) -> str | None:
    out, code = git(repo, "symbolic-ref", "-q", "--short", "refs/remotes/origin/HEAD")
    if code == 0 and out:
        return out
    for name in ("main", "master"):
        if git(repo, "rev-parse", "-q", "--verify", f"refs/heads/{name}")[1] == 0:
            return name
    return None


def moved(shared: Path | None, name: str, tip: str) -> float:
    """When a branch last moved or was made: the last line of its reflog, else its tip's commit date."""
    try:
        return float((shared / "logs" / "refs" / "heads" / name).read_text(encoding="utf-8", errors="replace")
                     .splitlines()[-1].partition("\t")[0].split()[-2])
    except (OSError, IndexError, ValueError, TypeError):
        return float(tip) if tip.isdigit() else 0.0


def points(repo: Path, now: float | None = None, fast: bool = False) -> list[str]:
    """Every sleeper in one repository, one line each. fast=True skips the size scan when there are many worktrees."""
    now = time.time() if now is None else now
    repo = Path(repo).resolve()
    wts = worktrees(repo)
    if not wts:
        return []
    main = Path(wts[0]["path"])
    sizes = not (fast and len(wts) > FAST_MAX)
    found, weight = [], 0
    registered = {str(Path(w["path"]).resolve()) for w in wts}
    live = [w for w in wts[1:] if not w.get("prunable") and Path(w["path"]).is_dir()]
    asked = {w["path"]: ask(Path(w["path"]), "log", "-1", "--format=%ct") for w in live}   # every worktree's git at once
    for w in wts[1:]:
        path = Path(w["path"])
        if w not in live:
            found.append(line("ghost", f"{path.name} is registered but its folder is gone", "`git worktree prune`"))
            continue
        ct = answer(asked[w["path"]])[0]
        last = float(ct) if ct.isdigit() else 0.0
        if (now - last) / 86400 > SLEEP_DAYS:      # a recent commit wakes it already: no file scan (1.4 s of 1.6, 11 worktrees)
            last = max(last, newest(path))
        age = (now - last) / 86400
        if age <= SLEEP_DAYS:
            continue
        dirty = bool(git(path, "status", "--porcelain")[0])
        disk = size(path) if sizes else 0
        weight += disk
        found.append(line("sleeping", f"{path.name} ({w.get('branch', '?')}) idle {int(age)} days"
                          + (f", {mb(disk)}" if sizes else "") + (", has uncommitted changes" if dirty else ""),
                          f"`git worktree remove {path}`" + (f" after checking `git -C {path} status`" if dirty else "")))
    base = default_branch(repo)
    out_, code = git(repo, "for-each-ref", "--format=%(refname:short) %(committerdate:unix) %(upstream:track)", "refs/heads")
    rows = [row.split() for row in out_.splitlines()] if code == 0 else []
    shared = common(repo)
    # a branch made or moved in the last days is someone's new work, not a leftover: a merged tip is also what a
    # branch made a second ago looks like
    awake = {row[0] for row in rows if (now - moved(shared, row[0], row[1])) / 86400 <= SLEEP_DAYS}
    gone = [row[0] for row in rows if row[-1] == "[gone]" and row[0] not in awake]
    held = {w.get("branch") for w in wts} | awake
    for name in gone:
        found.append(line("drifted", f"{name} has lost its upstream", f"`git branch -D {name}` after checking it"))
    if base:
        merged = git(repo, "for-each-ref", "--merged", base, "--format=%(refname:short)", "refs/heads")[0].split()
        short = base.split("/", 1)[1] if base.startswith("origin/") else base
        done = [b for b in merged if b not in held and b not in (base, short) and b not in gone]
        if done:
            more = f" and {len(done) - RESTED_NAMED} more" if len(done) > RESTED_NAMED else ""
            names = " ".join(done[:RESTED_NAMED])
            found.append(line("rested", f"{len(done)} branches are merged into {base}: {names}{more}",
                              f"`git branch -d {names}`"))
    root = main / ".claude" / "worktrees"
    for d in sorted(root.iterdir()) if root.is_dir() else []:
        if d.is_dir() and str(d.resolve()) not in registered:
            disk = size(d) if sizes else 0
            weight += disk
            found.append(line("dreaming", f"{d.name} under .claude/worktrees/ is no registered worktree"
                              + (f" ({mb(disk)})" if sizes else ""), f"look, then remove it: `{d}`"))
    if sizes and weight > HEAVY:
        found.append(line("heavy sleep", f"sleeping worktrees and leftover folders hold {mb(weight)}",
                          "remove the biggest sleepers above"))
    return found


def report(repo: Path, found: list[str], now: float | None = None) -> str:
    """What a session start is told: each finding once, and again after REMIND if it is still there."""
    now = time.time() if now is None else now
    keep = common(repo)
    try:
        told = json.loads((keep / TOLD).read_text(encoding="utf-8")) if keep else {}
    except (OSError, ValueError):
        told = {}
    key = lambda text: re.sub(r"[\d.]+", "#", text)
    told = {k: at for k, at in told.items() if isinstance(at, (int, float)) and now - at < REMIND} if isinstance(told, dict) else {}
    new = [text for text in found if key(text) not in told]
    if new and keep:
        try:
            (keep / (TOLD + ".tmp")).write_text(json.dumps({**told, **{key(t): now for t in new}}, indent=1), encoding="utf-8")
            os.replace(keep / (TOLD + ".tmp"), keep / TOLD)
        except OSError:
            pass                       # what cannot be remembered is told again next time: the safe way round
    if not new:
        return ""
    return "\n".join([f"somnologistGHM: {len(new)} THING{'S' if len(new) > 1 else ''} FELL ASLEEP. Name them to the owner "
                      "in one line; run a needle only when the owner agrees:"] + ["  " + t for t in new])


def start() -> int:
    """The SessionStart hook. Examines the repository holding the session's folder (the event's cwd)."""
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (ValueError, OSError):
        event = {}
    event = event if isinstance(event, dict) else {}
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    try:
        at = Path(event.get("cwd") or (args[0] if args else os.getcwd()))
        repo = Path(git(at, "rev-parse", "--show-toplevel")[0] or at).resolve()
        said = report(repo, points(repo, fast=True))
    except Exception as error:                   # never stops a session from starting
        said = f"somnologistGHM: could not examine this workspace: {type(error).__name__}: {error}"
    if said:
        print(said)
    return 0


def selftest() -> int:
    """Each finding planted in a throwaway repo is found alone; a clean one shows none; a start tells once."""
    os.environ.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")   # fixtures answer to no machine's git config (2026-12-05)
    import shutil
    import tempfile
    global HEAVY
    cases = []
    old = time.time() - 10 * 86400
    stamp = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(old))
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, remote = Path(tmp) / "repo", Path(tmp) / "remote.git"
        repo.mkdir()
        c = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        git(Path(tmp), "init", "-q", "--bare", str(remote))
        git(repo, "init", "-q", "-b", "main")
        git(repo, *c, "commit", "-q", "--allow-empty", "-m", "a")
        git(repo, "remote", "add", "origin", str(remote))
        git(repo, "push", "-q", "-u", "origin", "main")
        names = lambda: [p[:12].strip() for p in points(repo)]
        cases.append(("a clean repo shows nothing", names() == []))
        wt = repo / ".claude" / "worktrees" / "nap"
        git(repo, "worktree", "add", "-q", "-b", "nap", str(wt))
        cases.append(("a fresh worktree is not asleep", names() == [])
                     )
        (wt / "f.txt").write_text("x")
        env = {**os.environ, "GIT_COMMITTER_DATE": stamp, "GIT_AUTHOR_DATE": stamp}
        git(wt, "add", "f.txt")
        subprocess.run(["git", *c, "commit", "-q", "-m", "old"], cwd=wt, env=env, capture_output=True)
        os.utime(wt / "f.txt", (old, old))
        for sub in (wt,):
            for f in sub.iterdir():
                if f.name != ".git":
                    os.utime(f, (old, old))
        got = points(repo)
        cases.append(("an old worktree is sleeping", [p[:12].strip() for p in got] == ["sleeping"]
                      and "git worktree remove" in got[0] and "status" not in got[0]))
        (wt / "u.txt").write_text("y")
        os.utime(wt / "u.txt", (old, old))
        got = points(repo)
        cases.append(("uncommitted changes add the check", len(got) == 1 and "git -C" in got[0]))
        HEAVY = 1
        cases.append(("a heavy sleep is summed", names() == ["sleeping", "heavy sleep"]))
        HEAVY = 500_000_000
        git(repo, "worktree", "remove", "--force", str(wt))
        git(repo, "branch", "-D", "nap")
        gh = repo / ".claude" / "worktrees" / "ghost"
        git(repo, "worktree", "add", "-q", "-b", "gh", str(gh))
        shutil.rmtree(gh)
        got = points(repo)
        cases.append(("a vanished worktree is a ghost", [p[:12].strip() for p in got] == ["ghost"]
                      and "git worktree prune" in got[0]))
        git(repo, "worktree", "prune")
        git(repo, "branch", "-D", "gh")
        aged = lambda name: subprocess.run(["git", *c, "branch", name], cwd=repo, env=env, capture_output=True)  # noqa: E731
        git(repo, "branch", "feature-next")
        cases.append(("a branch made just now for new work is not asleep", names() == []))
        git(repo, "branch", "-D", "feature-next")
        aged("done")
        got = points(repo)
        cases.append(("a merged branch is rested", [p[:12].strip() for p in got] == ["rested"] and "done" in got[0]))
        git(repo, "branch", "-d", "done")
        git(repo, "push", "-q", "origin", "main:gone")
        git(repo, "branch", "--track", "lost", "origin/gone")
        git(repo, *c, "checkout", "-q", "lost")
        subprocess.run(["git", *c, "commit", "-q", "--allow-empty", "-m", "l"], cwd=repo, env=env, capture_output=True)
        git(repo, "checkout", "-q", "main")
        git(remote, "branch", "-D", "gone")
        git(repo, "fetch", "-q", "-p")
        kept = (common(repo) / "logs/refs/heads/lost").read_bytes()
        git(repo, "update-ref", "--create-reflog", "refs/heads/lost", "lost~1")
        git(repo, "update-ref", "--create-reflog", "refs/heads/lost", "lost@{1}")
        cases.append(("a branch still worked on has not drifted", names() == []))
        (common(repo) / "logs/refs/heads/lost").write_bytes(kept)
        got = points(repo)
        cases.append(("a branch whose upstream is gone has drifted", [p[:12].strip() for p in got] == ["drifted"]
                      and "branch -D lost" in got[0]))
        git(repo, "branch", "-D", "lost")
        (repo / ".claude" / "worktrees" / "stray").mkdir(parents=True)
        got = points(repo)
        cases.append(("an unregistered folder is dreaming", [p[:12].strip() for p in got] == ["dreaming"]))
        first, second = report(repo, got), report(repo, got)
        later = report(repo, got, now=time.time() + REMIND + 1)
        cases.append(("a start tells a finding once, and again a day later", bool(first) and second == "" and bool(later)))
        (common(repo) / TOLD).unlink(missing_ok=True)
        hook = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--start"], capture_output=True, text=True,
                              input=json.dumps({"cwd": str(repo / ".claude"), "source": "startup"}), timeout=120)
        cases.append(("the SessionStart hook (stdin event, a subfolder's cwd) prints the finding",
                      hook.returncode == 0 and "FELL ASLEEP" in hook.stdout and "dreaming" in hook.stdout))
        shutil.rmtree(repo / ".claude")
        cases.append(("clean again", names() == []))
        plain = Path(tmp) / "plain"
        plain.mkdir()
        cases.append(("a folder that is no git checkout is examined without error", points(plain) == []))
        gone = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(Path(tmp) / "gone")], capture_output=True, text=True, timeout=120)
        cases.append(("a folder that is not there is refused, not called healthy",
                      gone.returncode == 2 and gone.stdout.startswith("REFUSED:")))
    problems = [label for label, held in cases if not held]
    for text in problems:
        print("  " + text, file=sys.stderr)
    print("SOMNOLOGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    if "--start" in sys.argv:
        sys.exit(start())
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    gone = [arg for arg in args if not Path(arg).is_dir()]
    if gone:
        print(f"REFUSED: {gone[0]} is not a folder")
        sys.exit(2)
    total = 0
    for folder in map(Path, args):
        found = points(folder)
        total += len(found)
        print(f"{folder}: " + ("awake" if not found else f"{len(found)} findings"))
        print("".join(f"    {text}\n" for text in found), end="")
    print(__doc__ if not args else f"{'AWAKE' if not total else 'ASLEEP'}: {total} findings")
    sys.exit(1 if total else 0)
