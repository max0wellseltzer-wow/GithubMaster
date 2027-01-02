"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when the session left work behind: uncommitted or unpushed changes, or a commit made
                  since it began. Not when it last passed on this tree byte for byte (gate-passed.txt: a stop after
                  only answering cost a ~94 s list again, 2026-12-12), and not where git's own pre-commit hook runs
                  it (--commits): there every commit has met it. A failure sends the session back with the last lines
                  of the check's output (exit 2), up to LIMIT times in one turn. If a check still fails after that,
                  the response is shut down there and Max is shown why (`continue: false`). Every message says how
                  many times the session has been sent back and what happens at the limit.
                  Then it asks about git state, with the four messages of ~/.claude/stop-hook-git-check.sh
                  (uncommitted, untracked, Unverified commits, unpushed), once per state per session: an unchanged
                  state is noted in notice-ledger.jsonl, not sent again (gate-commit-sent.json). Silent while a git
                  command that writes to this checkout is running (found in /proc: Linux only).
    --run         runs the whole list now, whatever the state, and reports each line. Exit 1 on a
                  failure. This is what a git pre-commit hook calls, so a commit made by any route
                  meets the same list. Under a hook (git lends GIT_INDEX_FILE) the staged tree is read before
                  and after: if anything changed it meanwhile (a stash, add, reset or checkout beside a 5-minute
                  gate), the gate fails, since the commit would hold what it did not pass (2026-12-15: a stash
                  run beside the gate made an empty commit).
    --list        prints the commands.
    --guard       PreToolUse hook (Bash, PowerShell, Monitor; installed with --commits): exit 2 for a command that lets a commit skip the git
                  hook: commit/merge --no-verify (or a prefix), commit -n (also -anm), core.hooksPath set by -c,
                  GIT_CONFIG_* or `git config`, commit-tree / update-ref HEAD, or a write to .githooks/.
    --selftest    on a throwaway repo: a clean tree is silent; a new dirty state is sent once; the same state again
                  is silent and noticed; a git commit running is silent and noticed; when the list runs, and when not.

Status: live in this repo's own Stop hook (.claude/settings.json) since 2026-12-06, on Max's yes (neural-lace
ticket 02). The cloud launcher still wires its own ~/.claude/stop-hook-git-check.sh as a second Stop hook
(/root/.claude/launcher-settings.json, outside the repo, edits to it refused); that one still asks every turn.
Cost per Stop with a dirty or unpushed tree: one /proc scan and a few git calls. Not measured.
Replaces: three Stop asks in one transcript (its rows 117, 274 and 410, three separate turn-ends) about a state a
background git commit was probably still settling. That is inferred from the model's next polling command, not
proven. Tokens not counted: up to three model replies in that session.
Not reproduced from the shell script: its ls-remote refinement of the unpushed count (a github.com https origin;
it needs the network). A branch with no remote-tracking ref can therefore get one extra "unpushed" ask, once.
Unpushed is counted as the shell counts it (origin/<branch>, else origin/HEAD), where this file used to read @{u}.
A commit that ends after the last silent Stop is not asked about: nothing is recorded, so the next Stop judges
the state again. With no next Stop, the only trace is the notice-ledger.jsonl line written at the silent Stop.

A guard refuses an action; a check gives a verdict. Each check is one command that exits 0 or does not.
The list is one command per line, run from the repo root, `#` for comments. Only an installer adds a
line (settings_merge.check); the file is in config/do-not-edit.txt and denied to the editing tools,
because a session that can delete a failing check will.
"""

from __future__ import annotations

import calendar
import contextlib
import hashlib
import io
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

GIT_LENDS = ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX")
HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
CHECKS = "config/checks.txt"
TAIL = 30
CHECK_TIMEOUT = 3600       # seconds one check may take (the bench's selftests take ~10 minutes)
LIMIT = 8        # Max, 2026-11-16: keep 8. It is also Claude Code's own cap on a Stop hook sending a session back.
PROC = Path("/proc")                                    # Linux only: where the running commands are. Absent elsewhere.
WRITERS = ("commit", "push", "add", "merge", "rebase", "cherry-pick", "revert", "stash")
NOREPLY = "noreply@anthropic.com"
SIGNED = re.compile(r"gpgsig(-sha256)? ")               # the header line of a signed commit, as the shell script reads it
ASKS = "gate-commit-sent.json"                          # per session: the fingerprint of the state last asked about
UNCOMMITTED = "There are uncommitted changes in the repository. Please commit and push these changes to the remote branch."
UNTRACKED = "There are untracked files in the repository. Please commit and push these changes to the remote branch."
UNVERIFIED_FIX = "Please run 'git config user.email noreply@anthropic.com && git config user.name Claude', then "
RESET = "git commit --amend --no-edit --reset-author"


def commands() -> list[str]:
    path = ROOT / CHECKS
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.strip() if done.returncode == 0 else ""


def ok(*args: str) -> bool:
    """True when git exits 0. `git diff --quiet` exits 1 for a difference: that is the answer, not an error."""
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True).returncode == 0


def run(command: str) -> tuple[bool, str]:
    """Run one check without the variables git lends a commit's hook. With them, a check that runs git in
    another folder (a selftest's throwaway repo) writes into this commit's index and the commit fails."""
    env = {name: value for name, value in os.environ.items() if name not in GIT_LENDS}
    try:                # no stdin and a limit: a check that waits on a question, or never ends, fails instead of every commit hanging
        done = subprocess.run(command, cwd=ROOT, shell=True, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=env, stdin=subprocess.DEVNULL, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"still running after {CHECK_TIMEOUT} seconds: stopped"
    lines = (done.stdout + done.stderr).strip().splitlines()
    hidden = [line for line in lines[:-TAIL] if "FAILED" in line]       # a failure above the tail is still named
    return done.returncode == 0, "\n".join(hidden + lines[-TAIL:])


def run_all() -> int:
    """Every check, in checks.txt order; GHM_GATE_JOBS=N runs up to N side by side, printed in that order all the
    same. One at a time unless asked: a repo's checks may share a database or a port. verifyGHM asks for its own
    (the bench's selftests were 90 s of a 107 s gate, one after another, 2026-12-13)."""
    from concurrent.futures import ThreadPoolExecutor
    failed, listed = 0, commands()
    staged = git("write-tree") if os.environ.get("GIT_INDEX_FILE") else ""   # the tree this commit will hold
    with ThreadPoolExecutor(max(1, int(os.environ.get("GHM_GATE_JOBS") or 1))) as pool:
        results = list(pool.map(run, listed))
    for command, (passed, tail) in zip(listed, results):
        print(("ok      " if passed else "FAILED  ") + command)
        if not passed:
            failed += 1
            print("\n".join("    " + line for line in tail.splitlines()))
    now = git("write-tree") if staged else ""
    if staged and now != staged:
        failed += 1
        print(f"FAILED  the staged files changed while the gate ran (tree {staged[:10]} became {now[:10] or 'unreadable'}): "
              "a stash, add, reset or checkout ran beside it, so the commit would not hold what passed. Wait for the gate; "
              "then stage again and commit again.")
    print(f"GATE FAILED ({failed} of {len(listed)} checks)" if failed else f"GATE OK ({len(listed)} checks)")
    return 1 if failed else 0


def git_folder() -> Path | None:
    """The checkout's git folder: where the gate keeps what must never be tracked or lie about as a stray.
    Asked of git first, read off .git when git does not answer, and None when there is neither. Never the
    repo root: on 2026-11-17 git answered nothing inside a Stop hook and both files landed there."""
    named = git("rev-parse", "--absolute-git-dir")
    dot = ROOT / ".git"
    try:
        return Path(named) if named else dot if dot.is_dir() else Path(
            dot.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
    except (OSError, IndexError):
        return None


def ledger(what: str) -> None:
    """One line in notice-ledger.jsonl. rebuild.notice shows it to Max before his next message."""
    try:
        with open((git_folder() or Path(os.devnull)) / "notice-ledger.jsonl", "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "gate.base", "what": what}) + "\n")
    except OSError:
        pass


def sent_back(event: dict) -> int:
    """How many times in a row this turn has been sent back, counting this one. Kept per session in the
    checkout's git folder; a stop that is not a continuation starts the count again."""
    folder = git_folder()
    session = str(event.get("session_id") or "?")
    try:
        before = json.loads((folder / "gate-sent-back.json").read_text(encoding="utf-8")).get(session, 0) \
            if folder and event.get("stop_hook_active") else 0
    except (OSError, ValueError):
        before = 0
    try:
        if folder:
            (folder / "gate-sent-back.json").write_text(json.dumps({session: before + 1}), encoding="utf-8")
    except OSError:
        pass
    return before + 1


def settling() -> bool:
    """True while a git command that writes to this checkout runs in it: its cwd is the checkout, and its argv has
    git followed by commit, push, add, merge, rebase, cherry-pick, revert or stash (options such as -C are skipped).
    Read from /proc. Where there is no /proc this is False, and the gate behaves as it did before."""
    if not PROC.is_dir():
        return False
    here = str(ROOT.resolve())
    for entry in PROC.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            if os.readlink(entry / "cwd") != here:
                continue
            argv = [part.decode("utf-8", "replace") for part in (entry / "cmdline").read_bytes().split(b"\0") if part]
        except OSError:
            continue
        words = [word for arg in argv for word in arg.split()]
        for i, word in enumerate(words):
            if Path(word).name != "git":
                continue
            rest = words[i + 1:]
            j = 0
            while j < len(rest) and rest[j].startswith("-"):
                j += 2 if rest[j] in ("-C", "-c") else 1
            if j < len(rest) and rest[j] in WRITERS:
                return True
    return False


def upstream_of(branch: str) -> str:
    return f"origin/{branch}" if ok("rev-parse", "-q", "--verify", f"origin/{branch}") else "origin/HEAD"


def count(*args: str) -> int | None:
    """rev-list --count over the given revisions; None when git cannot count them."""
    out = git("rev-list", "--count", *args, "--")
    return int(out) if out.isdigit() else None


def unpushed_commits(branch: str) -> int:
    """Commits not yet on the remote, counted as ~/.claude/stop-hook-git-check.sh counts them, without its ls-remote step."""
    if not branch:
        return 0
    upstream = upstream_of(branch)
    behind = count(f"{upstream}..HEAD") or 0
    if behind and upstream == "origin/HEAD":
        recount = count(f"{upstream}..HEAD", "--not", "--remotes=origin")
        behind = behind if recount is None else recount
    return behind


def branch_moved() -> bool:
    """The shell script's branch_moved_under_checkout. HEAD moved with no reflog message, nothing unpushed, no merge,
    revert or cherry-pick under way, and the staged diff is empty against the commit HEAD moved from. Such staged
    content is not this session's to commit, so it is not asked about."""
    head = git("rev-parse", "-q", "--verify", "HEAD")
    if not head:
        return False
    ref = git("symbolic-ref", "-q", "HEAD") or "HEAD"
    sha, _, subject = git("log", "-g", "-n", "1", "--format=%H %gs", ref, "--").partition(" ")
    if sha != head or subject:
        return False
    if any(git("rev-parse", "-q", "--verify", name) for name in ("MERGE_HEAD", "REVERT_HEAD", "CHERRY_PICK_HEAD")):
        return False
    if git("rev-list", "-n", "1", "HEAD", "--not", "--remotes", "--"):
        return False
    for line in git("log", "-g", "-n", "50", "--format=%H %gs", "HEAD", "--").splitlines():
        sha, _, subject = line.partition(" ")
        if subject:            # the first entry with a reflog message decides, as the shell's `read` loop does
            return ok("merge-base", "--is-ancestor", sha, head) and ok("diff", "--no-ext-diff", "--cached", "--quiet", sha)
    return False


def unverified(upstream: str) -> list[str]:
    """Commits not yet on the remote that GitHub will show as Unverified: no signature, or not noreply@anthropic.com."""
    found = []
    for line in git("log", "--format=%H %ce", "HEAD", "--not", "--remotes", upstream, "--").splitlines():
        sha, _, email = line.partition(" ")
        header = git("cat-file", "commit", sha).split("\n\n", 1)[0].splitlines()
        signed = any(SIGNED.match(row) for row in header)
        if email != NOREPLY or not signed:
            found.append(f"{sha[:7]} {email}")
    return found


def unverified_message(branch: str, found: list[str], upstream: str, local: int) -> str:
    oldest = (git("rev-list", "HEAD", "--not", "--remotes", upstream, "--").splitlines() or [""])[-1]
    if oldest and ok("rev-parse", "-q", "--verify", oldest + "^"):
        onto = oldest + "^"
        ranged = count(f"{onto}..HEAD")
    else:
        onto = "--root"
        ranged = count("HEAD")
    if ranged == local:
        fix = (UNVERIFIED_FIX + f"'{RESET}' for the tip commit, or 'git rebase --exec \"{RESET}\" {onto}' "
               "for earlier commits, then push.")
    else:
        fix = (UNVERIFIED_FIX + f"'{RESET}' for each listed commit (local history is non-linear, so a range rebase "
               "would rewrite published commits), then push.")
    head = (f"There are commit(s) on branch '{branch}' that GitHub will show as Unverified (missing signature, "
            "or committer email is not noreply@anthropic.com):")
    return "\n".join([head, *found, fix])


def git_ask() -> str | None:
    """The messages of ~/.claude/stop-hook-git-check.sh, in its order, for the state now. None where it is silent."""
    if not git("remote"):
        return None
    if ok("rev-parse", "-q", "--verify", "HEAD") and not (ROOT / git("rev-parse", "--git-path", "index")).exists():
        return None
    if not ok("diff", "--no-ext-diff", "--quiet") or (
            not ok("diff", "--no-ext-diff", "--cached", "--quiet") and not branch_moved()):
        return UNCOMMITTED
    if git("ls-files", "--others", "--exclude-standard"):
        return UNTRACKED
    branch = git("branch", "--show-current")
    if not branch:
        return None
    upstream = upstream_of(branch)
    if git("config", "--type=bool", "commit.gpgsign") == "true" and ok("rev-parse", "-q", "--verify", f"origin/{branch}"):
        local = count("HEAD", "--not", "--remotes", upstream)
        if local:
            found = unverified(upstream)
            if found:
                return unverified_message(branch, found, upstream, local)
    behind = unpushed_commits(branch)
    if behind:
        if upstream != "origin/HEAD":
            return f"There are {behind} unpushed commit(s) on branch '{branch}'. Please push these changes to the remote repository."
        return (f"Branch '{branch}' has {behind} unpushed commit(s) and no remote branch. "
                "Please push these changes to the remote repository.")
    return None


def last_asks() -> dict:
    folder = git_folder()
    try:
        data = json.loads((folder / ASKS).read_text(encoding="utf-8")) if folder else {}
    except (OSError, ValueError):
        data = {}
    return data if isinstance(data, dict) else {}


def remember_ask(session: str, state: str) -> None:
    folder = git_folder()
    if not folder:
        return
    asks = last_asks()
    asks[session] = state
    try:
        (folder / ASKS).write_text(json.dumps(asks), encoding="utf-8")
    except OSError:
        pass


def tree() -> str:
    """The work as it stands: HEAD, the diff from it, every untracked file's bytes, and the list itself."""
    digest = hashlib.sha256("\0".join([git("rev-parse", "HEAD"), git("diff", "HEAD", "--binary"), *commands()]).encode())
    for name in sorted(git("ls-files", "--others", "--exclude-standard", "-z").split("\0")):
        try:
            digest.update(name.encode() + b"\0" + (ROOT / name).read_bytes() if name else b"")
        except OSError:
            digest.update(name.encode())
    return digest.hexdigest()


def commit_gated() -> bool:
    """Does git itself run this list before each commit here (--commits, or GithubMaster's own hook)? Then a commit
    has met it already, and the Stop leaves work in progress to the commit."""
    try:
        return "check_gate.py" in (ROOT / git("rev-parse", "--git-path", "hooks") / "pre-commit").read_text(
            encoding="utf-8", errors="replace")
    except OSError:
        return False


def made_here(event: dict) -> bool:
    """Was HEAD committed since this session began (its transcript's first timestamp)? A session that only answers in
    a clean checkout is not made to wait for the list."""
    try:
        with open(str(event.get("transcript_path") or ""), encoding="utf-8", errors="replace") as rows:
            first = next(filter(None, (re.search(r'"timestamp": ?"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)', row) for row in rows)))[1]
        began = calendar.timegm(time.strptime(first, "%Y-%m-%dT%H:%M:%S"))
        return int(git("log", "-1", "--format=%ct") or 0) >= began
    except (OSError, StopIteration, ValueError):
        return False


def stop(event: dict) -> int:
    head = git("rev-parse", "HEAD")
    porcelain = git("status", "--porcelain")
    behind = unpushed_commits(git("branch", "--show-current"))
    gated = commit_gated()
    if not (porcelain or behind) and (gated or not made_here(event)):
        return 0
    if settling():
        ledger("settling: a git command that writes to this checkout is running, so this Stop was silent. "
               "The state is not recorded; the next Stop judges it again.")
        return 0
    if not gated:            # the list first: until 2026-12-24 the ask below left before it, so in a repo with a remote
        sent = run_list(event)   # no Stop ever ran it, and a session was told to push work that failed it
        if sent is not None:
            return sent
    message = git_ask()
    if message:
        state = hashlib.sha256(f"{head}\n{porcelain}\n{behind}".encode("utf-8")).hexdigest()
        session = str(event.get("session_id") or "?")
        if last_asks().get(session) == state:
            ledger("unchanged since the last ask, so not sent again: " + message.splitlines()[0][:160])
            return 0
        remember_ask(session, state)
        ledger("asked about git state: " + message.splitlines()[0][:180])
        print(message, file=sys.stderr)
        return 2
    return (run_list(event) or 0) if gated else 0


def run_list(event: dict) -> int | None:
    """The list, unless it last passed on this very tree. None when it passed; else the hook's exit code, with the
    failure told."""
    done, now = (git_folder() or Path(os.devnull)) / "gate-passed.txt", tree()
    try:                # the list already passed on this exact tree (a stop after only answering: ~94 s again, 2026-12-12)
        if done.read_text(encoding="utf-8") == now:
            return None
    except OSError:
        pass
    for command in commands():
        passed, tail = run(command)
        if passed:
            continue
        times = sent_back(event)
        try:            # the session is told below; Max is not, so rebuild.notice shows him this line before his next message
            with open((git_folder() or Path(os.devnull)) / "notice-ledger.jsonl", "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "gate.base", "what":
                                         f"a check failed: `{command}`: " + (tail.splitlines() or [""])[-1][:200]}) + "\n")
        except OSError:
            pass
        if times > LIMIT:
            print(json.dumps({"continue": False, "stopReason":
                  f"GATE FAILED: `{command}` still fails after the session was sent back {LIMIT} times. "
                  f"This work is not finished.\n{tail}"}))
            return 0
        print(f"CHECK FAILED: `{command}` (sent back {times} of {LIMIT}). Fix what it names before finishing. "
              f"After {LIMIT} the response is shut down and {OWNER} is shown the failure. If it needs a decision "
              f"that is {OWNER}'s, ask them and say so in your final message; do not work around it.\n{tail}",
              file=sys.stderr)
        return 2
    try:
        done.write_text(now, encoding="utf-8")
    except OSError:
        pass
    return None


def refuses(cmd: str) -> str:
    """Why this shell command would let a commit skip the git hook, else ''."""
    if re.search(r"(\.githooks|\.git/hooks)\S*", cmd) and re.search(r"\b(rm|mv|cp|tee|chmod|truncate|ln|install|dd)\s|sed\s+(-\w*i|--in)|>>?\s*\S*hooks", cmd):
        return "it changes the git hook file"
    for part in re.split(r"[;&|\n(){}]+", cmd):
        try:
            w = shlex.split(part)
        except ValueError:
            w = part.split()
        if w[:1] and w[0].rsplit("/", 1)[-1] in ("sh", "bash", "zsh", "dash", "eval") and refuses(" ".join(w[1:])):
            return refuses(" ".join(w[1:]))
        g = next((k for k, a in enumerate(w) if re.sub(r"\.exe$", "", a.rsplit("/", 1)[-1], flags=re.I) == "git"), None)
        keys = [a for a in w if re.match(r"GIT_CONFIG\w*=", a)]
        if g is None:
            if any("hookspath" in a.lower() for a in keys):
                return "GIT_CONFIG_* moves core.hooksPath"
            continue
        i, keys = g + 1, keys + [w[k + 1] for k, a in enumerate(w) if a == "-c" and k + 1 < len(w)]
        while i < len(w) and w[i].startswith("-"):
            i += 2 if w[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
        sub, rest = (w[i] if i < len(w) else ""), w[i + 1:]
        if sub == "config":
            keys += [a for a in rest if not a.startswith("-")][:1] if not {"--get", "--get-all", "--list", "-l"} & set(rest) else []
        if any("hookspath" in a.lower() for a in keys) and rest[-1:] != [".githooks"]:
            return "it moves core.hooksPath"
        if sub == "commit-tree" or (sub == "update-ref" and any(a == "HEAD" or a.startswith("refs/heads/") for a in rest)):
            return f"git {sub} makes a commit without the hook"
        for a in rest[:rest.index("--") if "--" in rest else None]:
            if (a.startswith("--no-v") and "--no-verify".startswith(a.split("=")[0]) and sub in ("commit", "merge")) or (
                    sub == "commit" and re.match(r"-[a-zA-Z]*n", a) and not a.startswith("--") and "n" in re.split("[mFCctuS]", a[1:])[0]):
                return f"`git {sub}` skips the hook (--no-verify)"
    return ""
def selftest_git(case, git_run, repo: Path) -> None:
    """What the ask says, state by state: 23 of 40 planted bugs lived here unseen, the whole Unverified message among them
    (mutantsGHM, 2027-01-02). The repo comes with `main` pushed and is left on another branch."""
    global CHECK_TIMEOUT
    git_run("reset", "-q", "--hard")
    git_run("clean", "-qfd")
    git_run("push", "-q", "origin", "main")
    git_run("remote", "set-head", "origin", "main")  # as a clone has it
    case("nothing to say of a clean, pushed branch", git_ask() is None, str(git_ask()))
    (repo / "new.txt").write_text("n\n", encoding="utf-8")
    case("an untracked file is asked about as one", git_ask() == UNTRACKED, str(git_ask()))
    (repo / "new.txt").unlink()

    def commit(name: str) -> str:
        (repo / name).write_text(name, encoding="utf-8")
        git_run("add", name)
        git_run("-c", "core.logAllRefUpdates=true", "commit", "-qm", name)
        return git("rev-parse", "HEAD")

    git_run("checkout", "-q", "-b", "topic")
    for name in ("t1", "t2"):
        commit(name)
    told = git_ask() or ""
    case("a branch with no remote says so, with its count", "'topic' has 2 unpushed commit(s) and no remote branch" in told, told)
    git_run("push", "-q", "origin", "topic")
    case("a pushed branch is silent", unpushed_commits("topic") == 0 and git_ask() is None, str(git_ask()))
    git_run("checkout", "-q", "-b", "twin")          # its commits are on the remote under another branch's name
    case("commits the remote has under another name are not unpushed", unpushed_commits("twin") == 0, str(unpushed_commits("twin")))
    git_run("checkout", "-q", "topic")
    first = commit("t3")
    told = git_ask() or ""
    case("a branch ahead of its remote says by how many", "There are 1 unpushed commit(s) on branch 'topic'" in told, told)
    git_run("config", "commit.gpgsign", "true")      # read, not used: no commit is made from here on
    told = git_ask() or ""
    case("an unsigned commit is named, with the rebase that mends it from its parent",
         "GitHub will show as Unverified" in told and f"{first[:7]} t@t" in told and f"{first}^" in told and "then push." in told, told)
    git_run("config", "commit.gpgsign", "false")
    lone = unverified_message("topic", ["x"], "origin/topic", 99)
    case("a history a rebase would rewrite gets no rebase", "non-linear" in lone and "--exec" not in lone, lone)
    git_run("checkout", "-q", "--orphan", "rootless")
    git_run("commit", "-qm", "root")
    lone = unverified_message("rootless", ["x"], "origin/HEAD", 1)
    case("a first commit is rebased from --root", lone.count("--root") == 1, lone)

    case("HEAD moved by a commit of this checkout is no moved branch", branch_moved() is False)
    git_run("checkout", "-q", "topic")
    git_run("push", "-q", "origin", "topic")
    old = git("rev-parse", "HEAD")
    new = git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "from elsewhere")
    git_run("push", "-q", "origin", f"{new}:refs/heads/topic")
    git_run("fetch", "-q", "origin")
    (repo / ".git" / "refs" / "heads" / "topic").write_text(new + "\n", encoding="utf-8")      # no reflog line: moved under the checkout
    log = repo / ".git" / "logs" / "refs" / "heads" / "topic"
    with log.open("a", encoding="utf-8") as rows:
        rows.write(f"{old} {new} t <t@t> 1700000000 +0000\n")
    case("a branch moved under the checkout is seen", branch_moved() is True)
    (repo / "t3").write_text("staged\n", encoding="utf-8")
    git_run("add", "t3")
    case("staged work of this session is no moved branch", branch_moved() is False)

    counts = [sent_back({"session_id": "s", "stop_hook_active": on}) for on in (False, True, True, False)]
    case("a stop that goes on counts up, a new one starts again", counts == [1, 2, 3, 1], str(counts))
    case("another session's count is its own", sent_back({"session_id": "other", "stop_hook_active": True}) == 1)
    was, CHECK_TIMEOUT = CHECK_TIMEOUT, 1
    passed, tail = run(f'"{sys.executable}" -c "import time; time.sleep(20)"')
    CHECK_TIMEOUT = was
    case("a check that never ends fails and says so", passed is False and "still running after 1 seconds" in tail, tail)
    passed, tail = run(f'"{sys.executable}" -c "print(\'x FAILED\'); print(\'y\\n\' * 60); raise SystemExit(1)"')
    case("a failure above the tail is still named", not passed and tail.startswith("x FAILED") and len(tail.splitlines()) <= TAIL + 1, tail[:80])
    case("the session is held eight times, as its owner set it", LIMIT == 8)


def selftest() -> int:
    """Cases on a throwaway repo with a bare remote. A clean tree is silent. A new dirty state is sent back once.
    The same state again is silent and noticed. A git commit running in the repo is silent and noticed (where there
    is no /proc that step is skipped, and the case only says so)."""
    import tempfile
    global ROOT
    for name in GIT_LENDS:        # under a git hook git lends this commit's index: the throwaway repo must not use it
        os.environ.pop(name, None)
    failed: list[str] = []

    def case(label: str, passed: bool, detail: str = "") -> None:
        print(("ok      " if passed else "FAILED  ") + label + ("" if passed else f": {detail}"))
        if not passed:
            failed.append(label)

    def stop_once(event: dict) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = stop(event)
        return code, out.getvalue(), err.getvalue()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        remote, repo, nohooks = base / "remote.git", base / "repo", base / "nohooks"
        nohooks.mkdir()

        def git_run(*args: str, cwd: Path = repo) -> None:
            subprocess.run(["git", "-c", f"core.hooksPath={nohooks}", *args], cwd=cwd, capture_output=True, check=True)

        git_run("init", "-q", "--bare", str(remote), cwd=base)
        git_run("init", "-q", str(repo), cwd=base)
        for setting in (("user.name", "t"), ("user.email", "t@t"), ("commit.gpgsign", "false"),
                        ("core.autocrlf", "false"), ("core.safecrlf", "false")):    # a hostile machine turns line ends
            git_run("config", *setting)
        (repo / "a.txt").write_text("one\n", encoding="utf-8")
        git_run("add", "a.txt")
        git_run("commit", "-qm", "first")
        git_run("branch", "-M", "main")
        git_run("remote", "add", "origin", str(remote))
        git_run("push", "-q", "-u", "origin", "main")
        ROOT = repo.resolve()
        event = {"session_id": "selftest", "stop_hook_active": False}

        def ledger_text() -> str:
            path = git_folder() / "notice-ledger.jsonl"
            return path.read_text(encoding="utf-8") if path.is_file() else ""

        code, out, err = stop_once(event)
        case("a clean tree is silent", code == 0 and not out and not err, f"exit {code}, stderr {err[:120]!r}")

        (repo / "a.txt").write_text("two\n", encoding="utf-8")
        code, out, err = stop_once(event)
        case("a new dirty state is sent back once", code == 2 and UNCOMMITTED in err, f"exit {code}, stderr {err[:120]!r}")

        before = ledger_text()
        code, out, err = stop_once(event)
        case("the same state again is silent and noticed",
             code == 0 and not err and "unchanged since the last ask" in ledger_text()[len(before):], f"exit {code}")

        index = str(git_folder() / "index")
        (repo / "config").mkdir()
        (repo / "b.txt").write_text("b\n", encoding="utf-8")
        for check, label, want in (("git add b.txt", "a check that stages a file beside the gate fails it", "GATE FAILED"),
                                   ("git status --short", "a check that leaves the staged files alone passes", "GATE OK")):
            (repo / CHECKS).write_text(check + "\n", encoding="utf-8")
            subprocess.run(["git", "reset", "-q"], cwd=repo, capture_output=True)
            os.environ["GIT_INDEX_FILE"] = index
            said = io.StringIO()
            try:
                with contextlib.redirect_stdout(said):
                    code = run_all()
            finally:
                os.environ.pop("GIT_INDEX_FILE", None)
            case(label, want in said.getvalue() and code == (1 if want == "GATE FAILED" else 0), said.getvalue()[-200:])
        # a failing list is told at the Stop itself, before any "commit and push", and after a commit and push too
        log = base / "t.jsonl"
        log.write_text('{"type":"user","timestamp":"2020-01-01T00:00:00.000Z"}\n', encoding="utf-8")
        event2 = {"session_id": "list", "transcript_path": str(log)}
        (repo / CHECKS).write_text("git grep -q good -- a.txt\n", encoding="utf-8")
        code, out, err = stop_once(event2)
        case("a failing check is told before the ask to commit", code == 2 and "CHECK FAILED" in err and UNCOMMITTED not in err, err[:200])
        git_run("add", "-A")
        git_run("commit", "-qm", "broken")
        git_run("push", "-q", "origin", "main")
        code, out, err = stop_once(event2)
        case("a failing commit that was pushed is told too", code == 2 and "CHECK FAILED" in err, f"exit {code}, {err[:200]}")
        log.write_text('{"type":"user","timestamp":"2099-01-01T00:00:00.000Z"}\n', encoding="utf-8")
        code, out, err = stop_once(event2)
        case("a session that made no commit is not held for an old one", code == 0 and not err, f"exit {code}, {err[:200]}")
        (repo / "a.txt").write_text("good\n", encoding="utf-8")
        code, out, err = stop_once(event2)
        case("once the list passes, the git state is asked about", code == 2 and UNCOMMITTED in err, f"exit {code}, {err[:200]}")
        (repo / "a.txt").write_text("bad\n", encoding="utf-8")
        gated = base / "gated"               # its own hooks folder: a machine may name one for every repo
        gated.mkdir()
        (gated / "pre-commit").write_text("python check_gate.py --run\n", encoding="utf-8")
        git_run("config", "core.hooksPath", str(gated))
        code, out, err = stop_once({**event2, "session_id": "gated"})
        case("where commits meet the list, the Stop leaves it to them", code == 2 and UNCOMMITTED in err, f"exit {code}, {err[:200]}")
        git_run("config", "--unset", "core.hooksPath")
        (repo / CHECKS).unlink()
        subprocess.run(["git", "reset", "-q"], cwd=repo, capture_output=True)

        if PROC.is_dir():
            (repo / "a.txt").write_text("three\n", encoding="utf-8")
            slow = base / "slowhooks"
            slow.mkdir()
            # the hook says it is up, then holds the commit open until it is let go (or ~30 s pass): no guessed sleep
            (slow / "pre-commit").write_text('#!/bin/sh\necho up >&2\ni=0\nwhile [ ! -e "$0.go" ] && [ $i -lt 600 ]; do sleep 0.05; '
                                             'i=$((i+1)); done\n', encoding="utf-8", newline="\n")
            (slow / "pre-commit").chmod(0o755)
            # the hooks folder goes in the environment, not argv: a temp folder with a space in its name would split there
            lent = {**os.environ, "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": str(slow),
                    "GIT_CONFIG_KEY_1": "commit.gpgsign", "GIT_CONFIG_VALUE_1": "false"}
            commit = subprocess.Popen(["git", "commit", "-qam", "slow"], cwd=repo, env=lent,
                                      stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            commit.stderr.readline()            # "up", or nothing if the commit ended without its hook
            before = ledger_text()
            code, out, err = stop_once(event)
            (slow / "pre-commit.go").touch()
            commit.communicate(timeout=60)
            case("a git commit running in the repo is silent and noticed",
                 code == 0 and not err and "settling" in ledger_text()[len(before):], f"exit {code}, stderr {err[:120]!r}")
        else:
            case("no /proc here, so the commit-running case is skipped", True)
        selftest_git(case, git_run, repo)

    print("GATE SELFTEST PASS" if not failed else f"GATE SELFTEST FAILED: {', '.join(failed)}")
    return 0 if not failed else 1


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    if "--list" in sys.argv:
        print("\n".join(commands()) or "(no checks)")
        return 0
    if "--run" in sys.argv:
        return run_all()
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        event = {}
    event = event if isinstance(event, dict) else {}
    if "--guard" in sys.argv:
        given = event.get("tool_input")             # a bare string (a malformed event) is read as the command: refused, not a crash
        command = given.get("command") if isinstance(given, dict) else given if isinstance(given, str) else ""
        why = refuses(str(command or "")) if event.get("tool_name") in ("Bash", "PowerShell", "Monitor") else ""
        print(f"[check_gate] Refused: {why}; the commit would skip {CHECKS}." * bool(why), file=sys.stderr)
        return 2 if why else 0
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    # Without this a session in a worktree is never checked, and is sent back for what another left in the main one.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in ((note.parent / note.read_text(encoding="utf-8", errors="replace").strip()).resolve().parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at.resolve() or tree in at.resolve().parents), ROOT)
    return stop(event)


if __name__ == "__main__":
    sys.exit(main())
