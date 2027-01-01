"""At Stop, say which memory notes a cloud session would lose: written here, not committed, or committed, not pushed.

    Stop hook:  python -S -B .claude/hooks/memory_cloud.py
    python memory_cloud.py --selftest
    python memory_cloud.py --say <repo> [folder ...]       what it would say now, to see it by hand

A cloud session keeps only what is pushed (finding 10 of ticket 18): a note written under memory/ and left
uncommitted is gone with the container. memory.base already writes the notes inside the repo; this adds the one
thing that is missing, a line at the end of a turn that names what is not safe yet. It is a systemMessage: the
owner sees it, the model's context gets no token from it. It never commits, never pushes, never blocks, and exits 0
on every path (not a git repo, no folder, a broken event, git missing). Said once per session for the same set of
files; a changed set is said again.

The folders are the folders of config/memory-types.txt (`type = folder`, memory.base's file), else memory/ when it
exists. Uncommitted: git status of those folders (untracked files included). Not pushed: commits in @{u}..HEAD that
touch them; with no upstream branch that count is not known and only the uncommitted part is said.
State: one small file per session in the system temp folder. Standard library only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HOME = Path(tempfile.gettempdir()) / "ghm-memory-cloud"
SHOWN = 3                                                     # file names in the line; the rest is a count


def run(repo: Path, *args: str) -> str | None:
    try:
        done = subprocess.run(["git", "-c", "core.quotepath=false", "-C", str(repo), *args], capture_output=True,
                              text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout if done.returncode == 0 else None


def memory_folders(repo: Path) -> list[str]:
    try:
        lines = (repo / "config" / "memory-types.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    found = [m[1].strip().strip("/") for m in (re.match(r"^\s*[^#=\s][^=]*=\s*(\S+)", ln) for ln in lines) if m]
    return found or (["memory"] if (repo / "memory").is_dir() else [])


def unsaved(repo: Path, folders: list[str]) -> tuple[list[str], int]:
    """(files written and not committed, commits touching the folders and not pushed)."""
    state = run(repo, "status", "--porcelain", "-uall", "-z", "--", *folders)
    names, rows = set(), iter((state or "").split("\0"))
    for row in rows:
        if len(row) > 3:
            names.add(row[3:])
            if "R" in row[:2] or "C" in row[:2]:              # -z writes a rename's old path next, bare: not a file to name
                next(rows, None)
    names = sorted(names)
    ahead = run(repo, "log", "--format=%h", "@{u}..HEAD", "--", *folders)
    return names, len(ahead.split()) if ahead else 0


def elsewhere(repo: Path, memory_ahead: int = 0) -> list[str]:
    """Other work a reclaimed container loses: unpushed commits outside memory, worktree branches with no remote, stashes."""
    found = []
    total = run(repo, "log", "--format=%h", "@{u}..HEAD")
    other = (len(total.split()) if total else 0) - memory_ahead
    if other > 0:
        found.append(f"{other} other commit{'s' * (other != 1)} not pushed")
    lone = []
    for row in (run(repo, "worktree", "list", "--porcelain") or "").splitlines():
        if row.startswith("branch refs/heads/"):
            name = row[len("branch refs/heads/"):]
            if run(repo, "rev-parse", "--verify", "-q", "refs/heads/" + name) and not (run(repo, "config", "--get", f"branch.{name}.remote") or "").strip():
                lone.append(name)
    if lone:
        found.append(f"{len(lone)} worktree branch{'es' * (len(lone) != 1)} with no remote ({', '.join(lone[:SHOWN])})")
    stashes = (run(repo, "stash", "list") or "").splitlines()
    if stashes:
        found.append(f"{len(stashes)} stash entr{'ies' if len(stashes) != 1 else 'y'} ({stashes[0].split(':')[0]}: {stashes[0].split(': ', 2)[-1][:40]})")
    return found


def line(names: list[str], ahead: int, extra: list[str] | None = None) -> str:
    parts = []
    if names:
        shown = ", ".join(names[:SHOWN]) + (f" and {len(names) - SHOWN} more" if len(names) > SHOWN else "")
        parts.append(f"{len(names)} memory file{'s' * (len(names) != 1)} not committed ({shown})")
    if ahead:
        parts.append(f"{ahead} commit{'s' * (ahead != 1)} touching memory not pushed")
    parts += extra or []
    return "[memory.cloud: " + " and ".join(parts) + ". A cloud session keeps only what is pushed.]" if parts else ""


def reply(told: dict, home: Path = HOME) -> dict | None:
    if told.get("hook_event_name") != "Stop":
        return None
    repo = Path(os.environ.get("CLAUDE_PROJECT_DIR") or told.get("cwd") or ".")
    top = (run(repo, "rev-parse", "--show-toplevel") or "").strip()
    folders = memory_folders(Path(top)) if top else []
    if not folders:
        return None
    names, ahead = unsaved(Path(top), folders)
    text = line(names, ahead, elsewhere(Path(top), ahead))
    state = home / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    digest = hashlib.sha1(text.encode()).hexdigest()
    try:
        if state.read_text(encoding="utf-8") == digest:
            return None
    except OSError:
        pass                                                  # nothing said yet this session
    try:
        home.mkdir(parents=True, exist_ok=True)
        state.write_text(digest, encoding="utf-8")
    except OSError:
        pass
    return {"systemMessage": text} if text else None


def selftest() -> int:
    import shutil
    # no project of the session's: with one named, every answer below was about that project (reply() asks it first)
    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    # Nor the repository a git command lends what it starts (a hook, `git rebase --exec`, `git bisect run`): with GIT_DIR
    # or GIT_INDEX_FILE set, the fixture's git calls in `work` and the hook's own worked in that repository, so the
    # selftest committed its fixture there and pushed it to that repository's origin. The names that tie git to one
    # repository go: git's own list, less GIT_CONFIG*, which carry settings (the bench's hostile machine is such
    # settings, and stays). `lent` is a lent repository on any machine, and must end as it began.
    lent = Path(tempfile.mkdtemp()) / "lent.git"
    os.environ.update(GIT_DIR=str(lent), GIT_INDEX_FILE=str(lent / "index"))
    for name in subprocess.run(["git", "rev-parse", "--local-env-vars"], capture_output=True, text=True, check=True).stdout.split():
        if not name.startswith("GIT_CONFIG"):
            os.environ.pop(name, None)
    subprocess.run(["git", "init", "-q", "--bare", "--template=", str(lent)], check=True)
    inside = lambda: sorted(p.relative_to(lent).as_posix() for p in lent.rglob("*"))   # noqa: E731
    began = inside()
    bad, root = [], Path(tempfile.mkdtemp())
    home, origin, work = root / "state", root / "origin.git", root / "work"

    def git(*a, where=work):
        # 2026-12-04: the fixture shuts out the machine's signing, hooks, line endings and preferences
        return subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                               "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false", "-c", "core.safecrlf=false",
                               "-c", "core.editor=true", "-c", "commit.verbose=false", "-c", "commit.template=", "-c", "push.default=simple",
                               "-c", "pull.rebase=false", "-c", "pull.ff=true", "-c", "merge.ff=true", "-c", "status.short=false",
                               "-c", "status.branch=false", "-c", "log.showSignature=false", "-c", "diff.noprefix=false",
                               "-c", "color.ui=false", *a], capture_output=True, text=True, check=True).stdout

    def said(session="s1", cwd=None):
        got = reply({"hook_event_name": "Stop", "session_id": session, "cwd": str(cwd or work)}, home)
        return got["systemMessage"] if got else ""
    subprocess.run(["git", "init", "-q", "--bare", "--template=", str(origin)], check=True)
    subprocess.run(["git", "clone", "-q", "--template=", str(origin), str(work)], check=True, capture_output=True)
    (work / "memory").mkdir()
    (work / "memory" / "a.md").write_text("a\n", encoding="utf-8")
    (work / "src.py").write_text("x = 1\n", encoding="utf-8")
    git("add", "."), git("commit", "-qm", "one"), git("push", "-q", "-u", "origin", "HEAD")
    head = git("rev-parse", "HEAD")
    bad += ["it spoke with everything committed and pushed"] * (reply({"hook_event_name": "Stop", "session_id": "s1", "cwd": str(work)}, home) is not None)
    bad += ["a git command that failed was read as an answer"] * (run(work, "rev-parse", "HEAD", "no-such-ref") is not None)
    path = os.environ.get("PATH", "")
    os.environ["PATH"] = str(root / "no-bin")                 # git missing
    try:
        blind = reply({"hook_event_name": "Stop", "session_id": "s1b", "cwd": str(work)}, home)
    except Exception as why:                                  # noqa: BLE001  a crash is the fault looked for
        blind = why
    os.environ["PATH"] = path
    bad += [f"with git missing it did not stay silent: {blind!r}"] * (blind is not None)
    (work / "src.py").write_text("x = 2\n", encoding="utf-8")
    bad += ["it spoke of a file outside the memory folders"] * bool(said("s2"))
    (work / "memory" / "b.md").write_text("b\n", encoding="utf-8")
    other = reply({"hook_event_name": "PostToolUse", "session_id": "s0", "cwd": str(work)}, home)
    bad += ["it spoke on an event that is not Stop"] * (other is not None)
    first = said("s3")
    bad += [f"a new note was not named as not committed: {first!r}"] * ("1 memory file not committed (memory/b.md)" not in first or "commit touching" in first)
    bad += ["the same set was said twice in one session"] * bool(said("s3"))
    bad += ["another session was not told"] * (not said("s4"))
    (work / "memory" / "a.md").write_text("changed\n", encoding="utf-8")
    both = said("s3")
    bad += [f"a changed set was not said again, or a tracked edit was not counted: {both!r}"] * ("2 memory files not committed" not in both)
    for n in range(5):
        (work / "memory" / f"n{n}.md").write_text("n\n", encoding="utf-8")
    many = said("s5")
    bad += [f"more than {SHOWN} names were listed, or the rest not counted: {many!r}"] * ("and 4 more" not in many or many.count(".md") != SHOWN)
    exact = line([f"memory/{n}.md" for n in range(SHOWN)], 0)
    bad += [f"exactly {SHOWN} names said 'more': {exact!r}"] * ("more" in exact)
    bad += ["commits not pushed: one is singular, two plural"] * (
        "1 commit touching" not in line([], 1) or "2 commits touching" not in line([], 2))
    full = line([f"memory/{c}.md" for c in "abc"[:SHOWN]], 0)
    bad += [f"exactly {SHOWN} names were not all shown, with no 'more': {full!r}"] * (" more" in full or full.count(".md") != SHOWN)
    git("add", "memory"), git("commit", "-qm", "notes")
    ahead = said("s6")
    bad += [f"a commit not pushed was not said: {ahead!r}"] * ("1 commit touching memory not pushed" not in ahead or "not committed" in ahead)
    git("push", "-q")
    bad += ["it spoke after everything was pushed"] * bool(said("s7"))
    (work / "src.py").write_text("x = 3\n", encoding="utf-8")
    git("commit", "-qam", "code only")
    code = said("s8")
    bad += [f"a commit that touches no memory was not named as not pushed: {code!r}"] * ("1 other commit not pushed" not in code or "touching memory" in code)
    git("push", "-q")
    git("branch", "side"), git("worktree", "add", "-q", str(root / "wt"), "side")
    side = said("s8b")
    bad += [f"a worktree branch with no remote was not named: {side!r}"] * ("worktree branch with no remote (side)" not in side)
    git("worktree", "remove", "--force", str(root / "wt")), git("branch", "-D", "side")
    (work / "src.py").write_text("x = 4\n", encoding="utf-8")
    git("stash", "push", "-q", "-m", "keepme")
    stash = said("s8c")
    bad += [f"a stash entry was not named: {stash!r}"] * ("1 stash entry (stash@{0}" not in stash or "keepme" not in stash)
    git("stash", "drop", "-q")
    bad += ["it spoke after the stash was dropped"] * bool(said("s8d"))
    bad += ["it moved HEAD or the index"] * (git("rev-parse", "HEAD") == head or git("status", "--porcelain", "memory") != "")
    git("mv", "memory/b.md", "memory/b2.md")
    moved = unsaved(work, ["memory"])[0]
    bad += [f"a staged rename was not named once, by its new name: {moved}"] * (moved != ["memory/b2.md"])
    git("mv", "memory/b2.md", "memory/b.md")
    (work / "config").mkdir()
    (work / "config" / "memory-types.txt").write_text("# types\ndecisions = docs/50-decisions\n", encoding="utf-8")
    (work / "docs" / "50-decisions").mkdir(parents=True)
    (work / "docs" / "50-decisions" / "d.md").write_text("d\n", encoding="utf-8")
    (work / "memory" / "late.md").write_text("late\n", encoding="utf-8")
    listed = said("s9")
    bad += [f"the folders of config/memory-types.txt were not used: {listed!r}"] * ("docs/50-decisions/d.md" not in listed or "late.md" in listed)
    plain = Path(tempfile.mkdtemp())
    lone = root / "lone"                                      # no upstream branch: only the uncommitted part is said
    subprocess.run(["git", "init", "-q", str(lone)], check=True)
    (lone / "memory").mkdir()
    (lone / "memory" / "x.md").write_text("x\n", encoding="utf-8")
    alone = said("s12", cwd=lone)
    bad += [f"with no upstream the note was not named, or a push count was guessed: {alone!r}"] * (
        "1 memory file not committed (memory/x.md)" not in alone or "commit" in alone.replace("not committed", ""))
    bad += ["it spoke outside a git repo"] * bool(said("s10", cwd=plain))
    (work / "config" / "memory-types.txt").unlink()
    shutil.rmtree(work / "memory")
    bad += ["it spoke with no memory folder"] * bool(said("s11"))
    for event in ('not json', '[]', '{"hook_event_name": "Stop", "session_id": 5, "cwd": 7}'):
        done = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve())], input=event, capture_output=True, text=True,
                              cwd=plain, env={**os.environ, "CLAUDE_PROJECT_DIR": str(plain)})
        bad += [f"a broken event {event!r} did not exit 0 silently"] * (done.returncode != 0 or done.stdout.strip() != "")
    done = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve())], input=json.dumps({"hook_event_name": "Stop", "session_id": "m1"}),
                          capture_output=True, text=True, cwd=work, env={**os.environ, "CLAUDE_PROJECT_DIR": str(work), "TMPDIR": str(root)})
    bad += ["its own process did not exit 0"] * (done.returncode != 0)
    bad += ["the selftest worked in the repository a git command had lent it"] * (inside() != began)
    for root_ in (root, plain, lent.parent):
        shutil.rmtree(root_, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("MEMORY CLOUD FAILED" if bad else "MEMORY CLOUD OK (names what a cloud session would lose; once a set; never commits)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["--say"]:
        top = Path(sys.argv[2]).resolve()
        if not run(top, "rev-parse", "--git-dir"):
            print(f"could not look: git cannot read {top}; `git -C \"{top}\" status` says why")
            sys.exit(2)
        folders = sys.argv[3:] or memory_folders(top)
        _n, _a = unsaved(top, folders)
        print(line(_n, _a, elsewhere(top, _a)) or ("nothing to say: memory is committed and pushed" if folders else "no memory folder here: nothing was looked at"))
        sys.exit(0)
    try:
        answer = reply(json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}"))
        if answer:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(json.dumps(answer))
    except Exception:                                         # whatever went wrong, the session ends as it would
        pass
    sys.exit(0)
