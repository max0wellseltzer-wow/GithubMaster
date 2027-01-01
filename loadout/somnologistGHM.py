"""somnologistGHM, GithubMaster's sleep doctor (GHM marks a tool that lives in GithubMaster). Finds work that fell
asleep and was never woken or put to rest: worktrees and branches that sessions started and left. It reads only, and a
needle is a command for a person to run; the one exception is --end, which removes a session's own finished worktrees.

    python <GithubMaster>/loadout/somnologistGHM.py <repo> [<repo> ...]   one line per finding, exit 1 if any
    python <GithubMaster>/loadout/somnologistGHM.py --start <repo>        the same for a SessionStart hook: silent
                                                                         when nothing sleeps, never exit 1, a finding
                                                                         told to one session and not again for a day.
                                                                         Branches only: a leftover folder is never
                                                                         brought to the owner (Max, 2027-01-01)
    python <GithubMaster>/loadout/somnologistGHM.py --end                 a SessionEnd hook: see tidy(); prints nothing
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
Cost to a session: 0 bytes while nothing sleeps; one line per finding, once a day. --end: 0 bytes, always.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from acupuncturistGHM import answer, ask, git  # noqa: E402   the clinic's one git helper

SLEEP_DAYS = 3
HEAVY = 500_000_000         # bytes
SCAN_CAP = 5000             # files looked at for the newest mtime
RESTED_NAMED = 10
SKIP = {".git", "node_modules", ".venv"}
TOLD = "somnologist-told.json"      # in the repository's shared git folder, so its worktrees share it
REMIND = 24 * 3600
LIVE = 24 * 3600            # another session's transcript written this recently may still be at work
CACHES = re.compile(r"(?:^|/)(?:__pycache__|\.(?:pytest|ruff|mypy)_cache|graphify-out)/|\.pyc$")      # ignored files a tool makes again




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


def points(repo: Path, now: float | None = None, folders: bool = True) -> list[str]:
    """Every sleeper in one repository, one line each. folders=False: branches only, what a session start may say."""
    now = time.time() if now is None else now
    repo = Path(repo).resolve()
    wts = worktrees(repo)
    if not wts:
        return []
    main = Path(wts[0]["path"])
    found, weight = [], 0
    registered = {str(Path(w["path"]).resolve()) for w in wts}
    live = [w for w in wts[1:] if folders and not w.get("prunable") and Path(w["path"]).is_dir()]
    asked = {w["path"]: ask(Path(w["path"]), "log", "-1", "--format=%ct") for w in live}   # every worktree's git at once
    for w in wts[1:] if folders else []:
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
        disk = size(path)
        weight += disk
        found.append(line("sleeping", f"{path.name} ({w.get('branch', '?')}) idle {int(age)} days"
                          + f", {mb(disk)}" + (", has uncommitted changes" if dirty else ""),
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
    for d in sorted(root.iterdir()) if folders and root.is_dir() else []:
        if d.is_dir() and str(d.resolve()) not in registered:
            disk = size(d)
            weight += disk
            found.append(line("dreaming", f"{d.name} under .claude/worktrees/ is no registered worktree"
                              + f" ({mb(disk)})", f"look, then remove it: `{d}`"))
    if weight > HEAVY:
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


def made(transcript: str) -> dict:
    """{name: (from, to)}: the worktrees under .claude/worktrees/ this session's own commands added, and when each command
    ran. One it also tried to remove is left out: it is still there because git or Claude Code said no, and that stands."""
    calls, done, tried = [], {}, ""
    at = lambda row: datetime.fromisoformat(str(row.get("timestamp")).replace("Z", "+00:00")).timestamp()  # noqa: E731
    with open(transcript, encoding="utf-8", errors="replace") as lines:
        for text in lines:
            if "worktree" not in text and not any(call in text for call, *_ in calls if call not in done):
                continue
            row = json.loads(text)
            parts = (row.get("message") or {}).get("content")
            for part in [p for p in parts if isinstance(p, dict)] if isinstance(parts, list) else []:
                command = str((part.get("input") or {}).get("command") or "") if part.get("type") == "tool_use" else ""
                if re.search(r"\bworktree\s+add\b", command):
                    calls.append((part["id"], at(row), re.findall(r"\.claude[\\/]+worktrees[\\/]+([\w.-]+)", command)))
                if re.search(r"\bworktree\s+(remove|prune)\b|\brm\b|\brmdir\b|Remove-Item", command):
                    tried += command + "\n"
                if part.get("type") == "tool_result":
                    done[part.get("tool_use_id")] = at(row)
    return {name: (since, done[call]) for call, since, names in calls if call in done for name in names
            if not re.search(rf"(?<![\w.-]){re.escape(name)}(?![\w-])", tried)}


def spare(tree: Path) -> bool:
    """Nothing in this worktree would be lost with it: no change, no file git does not hold (caches aside), no step half
    done, and its commit is in the default branch."""
    own, code = git(tree, "rev-parse", "--absolute-git-dir")
    state, asked = git(tree, "status", "--porcelain", "--ignored", "--untracked-files=all")
    flags, listed = git(tree, "ls-files", "-v")
    head, known = git(tree, "rev-parse", "HEAD")
    if code or asked or listed or known:
        return False
    if any(not (row.startswith("!! ") and CACHES.search(row[3:].strip('"'))) for row in state.splitlines()):
        return False
    if any(row[:1] != "H" for row in flags.splitlines()):      # skip-worktree, assume-unchanged: git status hides their changes
        return False
    if any((Path(own) / mark).exists() for mark in ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "BISECT_LOG", "rebase-merge",
                                                    "rebase-apply", "locked", "index.lock", "ghm-shutdown")):
        return False
    base = default_branch(tree)
    if not base or not git(tree, "for-each-ref", "--contains", head, "--format=%(refname)", f"refs/remotes/{base}",
                           f"refs/heads/{base.removeprefix('origin/')}")[0]:
        return False
    branch = git(tree, "symbolic-ref", "-q", "HEAD")[0]        # its own log stays, and keeps what was amended or rebased
    kept = git(tree, "log", "-g", "--format=%H", branch)[0].split() if branch else []
    past = set(git(tree, "log", "-g", "--format=%H", "HEAD")[0].split()) - set(kept)
    return not past or git(tree, "rev-list", "-n1", *past, "--not", "--branches", "--remotes") == ("", 0)


def busy(repo: Path, tree: Path, mine: str, now: float) -> bool:
    """Another session, alive in the last LIVE seconds, ran in this worktree or named it. A tool's output that lists it
    (`git worktree list`) does not count."""
    import usageGHM
    name = re.compile(rf"worktrees[\\/]+{re.escape(tree.name)}(?![\w-])")
    ran = re.compile(rf'"cwd":\s*"[^"]*worktrees[\\/]+{re.escape(tree.name)}(?![\w-])')
    for folder in usageGHM.project_dirs(repo):
        for path in folder.glob("*.jsonl"):
            if path.stem != mine and now - path.stat().st_mtime < LIVE:
                with open(path, encoding="utf-8", errors="replace") as lines:
                    if any(ran.search(text) or ("tool_result" not in text and name.search(text)) for text in lines):
                        return True
    return False


def tidy(event: dict, now: float | None = None) -> list[str]:
    """A session has ended: its own finished worktrees are removed, and nobody is told. One goes only when every line holds:
      - this session's own command made it, under the main checkout's .claude/worktrees/, and never tried to remove it;
      - the session did not end inside it, and no other session of the last day ran in it or named it;
      - spare(): no change, no untracked or ignored file but caches, and its commit is in the default branch.
    `git worktree remove` without --force does it, so git's own refusal (a change a moment ago, a lock) stands too. The
    branch stays. Anything in doubt, and any error, leaves the folder where it is, unsaid."""
    now = time.time() if now is None else now
    if event.get("reason") in ("clear", "resume"):             # the same person goes on in the same place
        return []
    mine = made(str(event["transcript_path"]))
    at = Path(event["cwd"]).resolve()
    trees = worktrees(at) if mine else []
    if not trees:
        return []
    main, gone = Path(trees[0]["path"]).resolve(), []
    home = Path(git(main, "rev-parse", "--path-format=absolute", "--git-common-dir")[0])
    for tree in (Path(w["path"]).resolve() for w in trees[1:]):
        if tree.parent != main / ".claude" / "worktrees" or tree.name not in mine or tree == at or tree in at.parents:
            continue
        since, until = mine[tree.name]
        own = Path(git(tree, "rev-parse", "--absolute-git-dir")[0] or home)
        try:                                                    # git writes this file once, when it makes the worktree
            born = (own / "commondir").stat().st_mtime
        except OSError:
            continue
        if since - 2 <= born <= until + 2 and spare(tree) and not busy(main, tree, str(event.get("session_id")), now):
            if git(main, "worktree", "remove", str(tree))[1] == 0:
                gone.append(tree.name)
    return gone


def heard() -> dict:
    """The event Claude Code hands a hook, {} without one."""
    try:
        event = {} if sys.stdin.isatty() else json.load(sys.stdin)
    except (ValueError, OSError):
        event = {}
    return event if isinstance(event, dict) else {}


def end() -> int:
    """The SessionEnd hook."""
    try:
        tidy(heard())
    except Exception:                            # in doubt the folder stays, and nobody is told: the rule this is for
        pass
    return 0


def start() -> int:
    """The SessionStart hook. Examines the repository holding the session's folder (the event's cwd)."""
    event = heard()
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    try:
        at = Path(event.get("cwd") or (args[0] if args else os.getcwd()))
        repo = Path(git(at, "rev-parse", "--show-toplevel")[0] or at).resolve()
        said = report(repo, points(repo, folders=False))
    except Exception as error:                   # never stops a session from starting
        said = f"somnologistGHM: could not examine this workspace: {type(error).__name__}: {error}"
    if said:
        print(said)
    return 0


def ended(tmp: Path, c: list) -> list:
    """tidy() on worktrees a session made: the finished one goes, and every one that holds something, or is not its own, stays."""
    repo, cases = (tmp / "ended").resolve(), []
    os.environ["CLAUDE_CONFIG_DIR"] = str(tmp / "claude")
    talks = tmp / "claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))
    for folder in (repo, talks):
        folder.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    (repo / ".gitignore").write_text("__pycache__/\n.env\n.claude/\n", encoding="utf-8")
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    git(repo, "add", ".gitignore", "a.txt")
    git(repo, *c, "commit", "-qm", "a")
    stamp = lambda at: datetime.fromtimestamp(at).astimezone().isoformat()  # noqa: E731

    def commit(tree: Path, name: str) -> None:
        (tree / name).write_text("x", encoding="utf-8")
        git(tree, "add", name)
        git(tree, *c, "commit", "-qm", name)

    def case(label: str, goes: bool, work=None, *, other: dict | None = None, command: str = "", add: str = "", late: int = 0, more: str = "", **event) -> None:
        name = f"w{len(cases)}"
        tree, rows, since = repo / ".claude" / "worktrees" / name, [], time.time()
        add = (add or "git worktree add -q -b {n} .claude/worktrees/{n}").format(n=name)
        git(repo, *add.split()[1:])
        (work or (lambda _: None))(tree)
        for n, line in enumerate([add, *([command.format(n=name)] if command else [])]):
            rows += [{"timestamp": stamp(since + late), "message": {"role": "assistant", "content": [
                         {"type": "tool_use", "id": f"t{n}", "name": "Bash", "input": {"command": line}}]}},
                     {"timestamp": stamp(since + late + 1), "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": f"t{n}"}]}}]
        mine, theirs = talks / "me.jsonl", talks / "other.jsonl"
        mine.write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8")
        theirs.write_text(json.dumps(other or {}).replace("{n}", name) + "\n", encoding="utf-8")
        if more == "old":
            os.utime(theirs, (time.time() - 2 * LIVE,) * 2)
        said = {"session_id": "me", "transcript_path": str(mine), "cwd": str(repo), "reason": "other", **event}
        said["cwd"] = said["cwd"].replace("{n}", name)
        if more == "hook":
            ran = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve()), "--end"], input=json.dumps(said), capture_output=True, text=True, timeout=120)
            quiet = (ran.returncode, ran.stdout, ran.stderr) == (0, "", "")
        else:
            quiet = isinstance(tidy(said), list)
        cases.append((f"session end: {label}", quiet and tree.is_dir() != goes))
        if tree.is_dir():
            git(repo, "worktree", "unlock", str(tree))
            git(repo, "worktree", "remove", "--force", str(tree))

    def merged(tree: Path) -> None:
        commit(tree, tree.name)
        git(repo, *c, "merge", "-q", "--no-edit", tree.name)

    def cached(tree: Path) -> None:
        merged(tree)
        (tree / "__pycache__").mkdir()
        (tree / "__pycache__" / "a.pyc").write_text("x", encoding="utf-8")

    def dropped(tree: Path) -> None:
        commit(tree, "lone")
        git(tree, "checkout", "-q", "--detach", "main")

    def hidden(tree: Path) -> None:
        git(tree, "update-index", "--skip-worktree", "a.txt")
        (tree / "a.txt").write_text("changed", encoding="utf-8")

    use = lambda text: {"message": {"content": [{"type": "tool_use", "input": {"command": text}}]}}  # noqa: E731
    case("its own merged worktree goes, and the hook prints nothing", True, merged, more="hook")
    case("caches do not keep it", True, cached)
    case("uncommitted changes stay", False, lambda t: (t / "a.txt").write_text("b", encoding="utf-8"))
    case("an untracked file stays", False, lambda t: (t / "new.txt").write_text("b", encoding="utf-8"))
    case("an ignored file that is no cache stays", False, lambda t: (t / ".env").write_text("b", encoding="utf-8"))
    case("a change hidden from git status stays", False, hidden)
    case("a commit not in the default branch stays", False, lambda t: commit(t, "x"))
    case("a commit on no branch stays", False, dropped, add="git worktree add -q --detach .claude/worktrees/{n}")
    case("a locked one stays", False, lambda t: git(repo, "worktree", "lock", str(t)))
    case("one another session works in stays", False, other={"cwd": str(repo / ".claude/worktrees/{n}"), "type": "tool_result"})
    case("one another session names in a command stays", False, other=use("cd .claude/worktrees/{n}"))
    case("a list another session printed does not keep it", True, other={"message": {"content": [{"type": "tool_result", "content": ".claude/worktrees/{n}"}]}})
    case("a session of days ago does not keep it", True, other=use("cd .claude/worktrees/{n}"), more="old")
    case("one that was there before the session's own add stays", False, late=60)
    case("one the session tried to remove, and was refused, stays", False, command="git worktree remove .claude/worktrees/{n}")
    case("the folder the session ended in stays", False, cwd=str(repo / ".claude/worktrees/{n}"))
    case("/clear removes nothing", False, reason="clear")
    case("one outside .claude/worktrees/ stays", False, add="git worktree add -q -b {n} .claude/{n}")
    cases[-1] = (cases[-1][0], (repo / ".claude" / f"w{len(cases) - 1}").is_dir())
    return cases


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
        cases.append(("a start is told of no folder", points(repo, folders=False) == []))
        first, second = report(repo, got), report(repo, got)
        later = report(repo, got, now=time.time() + REMIND + 1)
        cases.append(("a start tells a finding once, and again a day later", bool(first) and second == "" and bool(later)))
        (common(repo) / TOLD).unlink(missing_ok=True)
        aged("done")
        hook = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--start"], capture_output=True, text=True,
                              input=json.dumps({"cwd": str(repo / ".claude"), "source": "startup"}), timeout=120)
        cases.append(("the SessionStart hook (stdin event, a subfolder's cwd) prints the finding",
                      hook.returncode == 0 and "1 THING FELL ASLEEP" in hook.stdout and "rested" in hook.stdout))
        git(repo, "branch", "-d", "done")
        shutil.rmtree(repo / ".claude")
        cases.append(("clean again", names() == []))
        cases += ended(Path(tmp), c)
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
    if "--end" in sys.argv:
        sys.exit(end())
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
