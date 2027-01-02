"""savepoint.autosave: after each edit on a claude/* branch, commit that one file as a WIP commit and push it to the
session's own branch, so a reclaimed cloud container loses nothing.

    PostToolUse hook (Edit|Write|MultiEdit|NotebookEdit), Stop, SessionStart (startup):
        python -S -B .claude/hooks/savepoint_autosave.py --hook
    python savepoint_autosave.py --selftest

Ported from the brain repo's .claude/hooks/autosave.py (max0wellseltzer-wow/brain#20), not written twice: same rules,
on hookkit, plus the keep list. On each edit it commits the edited path only (never `add -A`) as
"wip(autosave): <path>" with --no-verify (a WIP save, not a finished commit: the gate runs on the session's own
commits), then pushes in the background: 2 s wait so a burst of edits goes up in one push, a save made during a push gets its own,
retries 1/2/4/8 s, `git push -u origin <branch>` to the branch the session is on and nothing else.
It stays silent and saves nothing when: the branch is not claude/* (so never master or main, never a detached HEAD);
the file is outside the checkout, ignored by git, looks like a secret (.env, *.pem, *.key, id_*, credentials*,
*secret*), or is on the keep list (<git dir>/info/keep-uncommitted, written by sweep.hookfiles `keep`); a merge,
rebase, cherry-pick or revert is under way; or GHM_AUTOSAVE=0 (or brain's AUTOSAVE=0). A failure never blocks the edit and never speaks.
Stop: what the session STAGED and never committed is saved the same way, as one "wip(autosave): staged ..." commit
of the index only (card 2026-12-05_TfzWn69i: 22 staged files lost with the container). Not staged is not saved: an
untracked or merely changed file may be scratch, and only the session knows. A staged secret-looking path stops it.
SessionStart (startup): says where autosaved work is, once: the WIP commits on this branch since its last own
commit, and, the important case after a reclaimed container, autosaved commits on origin/<branch> that this checkout
does not have (`git merge --ff-only origin/<branch>` brings them back). Read from the refs the clone already has: no
fetch. Silent when there is nothing to say.
A file changed only by a shell command and never staged is not saved here (savepoint.prompt keeps those locally, at
each prompt). Standard library only.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

SECRET = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx)|id_[a-z0-9]+|credentials.*|.*secret(?!ar[iy]).*)$", re.I)     # not secretary.py
HOLDS = re.compile(rb"(ghp|gho|ghs|ghu)_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|sk-[A-Za-z0-9_-]{32,}"
                   rb"|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{20,}|-----BEGIN [A-Z ]{0,20}PRIVATE KEY-----")   # unsaved_push's
BUSY = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
BURST = 2           # seconds a push waits, so a burst of edits goes up in one (the selftest waits less)
# In Python, not bash: on Windows the name bash finds System32's Linux launcher first, so no save was ever pushed there and
# nothing said so (2026-12-26, the first time this selftest pushed on Windows)
PUSHER = """import os, subprocess, sys, time
lock, branch, burst = sys.argv[1:]
time.sleep(float(burst))
try:
    os.remove(lock)
except OSError:
    pass
for wait in (1, 2, 4, 8):
    if not subprocess.run(["git", "push", "-q", "-u", "origin", f"refs/heads/{branch}:refs/heads/{branch}"]).returncode:
        break
    time.sleep(wait)
"""
TRAILER = "\n\nCo-Authored-By: Claude <noreply@anthropic.com>"


def ok(top, *args: str) -> bool:
    """git in `top` succeeded (GIT_* dropped, as hookkit.git does). While another git holds the index it is asked again,
    for 3 s at most: the Stop hooks run side by side, and a `git status` of one made this one's commit fail unsaid."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    for wait in (0.1, 0.2, 0.4, 0.8, 1.5, None):
        try:
            done = subprocess.run(["git", *args], cwd=str(top), capture_output=True, timeout=60, env=env)
        except (OSError, subprocess.SubprocessError):
            return False
        if not done.returncode or wait is None or b"index.lock" not in done.stderr:
            return done.returncode == 0
        time.sleep(wait)
    return False


def off() -> bool:
    """Switched off: GHM_AUTOSAVE=0, or AUTOSAVE=0 (brain's switch, kept so one setting works in both repos)."""
    return "0" in (os.environ.get("GHM_AUTOSAVE"), os.environ.get("AUTOSAVE"))


def place(start: str) -> tuple:
    """(top, git dir, shared git dir, branch) in ONE git call, or four "" outside git. The shared dir holds info/
    (the keep list); a linked worktree's own git dir holds MERGE_HEAD and the push lock."""
    out = kit.git(start, "rev-parse", "--show-toplevel", "--absolute-git-dir", "--git-common-dir", "--abbrev-ref",
                  "HEAD").split("\n")
    if len(out) < 4 or not out[0]:
        return "", "", "", ""
    top, gitdir, common, branch = out[:4]
    return top, gitdir, os.path.join(start, common) if not os.path.isabs(common) else common, branch


def ready(top: str) -> tuple:
    """(why not, branch, git dir): why not is "" when an autosave may commit here now."""
    if off():
        return "off", "", ""
    top, gitdir, _, branch = place(top)
    if not branch.startswith("claude/"):
        return "not-claude-branch", branch, ""
    if any(os.path.exists(os.path.join(gitdir, b)) for b in BUSY):
        return "busy", branch, gitdir
    return "", branch, gitdir


def save_staged(top: str, push: bool = True) -> str:
    """At Stop: commit the index as it stands (only what the session staged), unless something staged looks secret."""
    why, branch, gitdir = ready(top)
    if why:
        return why
    staged = [x for x in kit.git(top, "diff", "--cached", "--name-only", "-z").split("\0") if x]
    if not staged:
        return "nothing-staged"
    if any(SECRET.search(x) for x in staged):
        return "refused"
    name = staged[0] if len(staged) == 1 else f"{len(staged)} files ({staged[0]}, ...)"
    if not ok(top, "commit", "-q", "--no-verify", "-m", f"wip(autosave): staged {name}{TRAILER}"):
        return "commit-failed"
    if push:
        background_push(top, branch, gitdir)
    return "saved"


def where(top: str) -> str:
    """At start: the autosaved work this checkout has on top, and what only origin/<branch> has. In words the owner can be
    told as they are: a test session had to translate "WIP commit(s) on top of ... fold them" first (2026-12-24)."""
    branch = kit.git(top, "branch", "--show-current").strip()
    if not branch.startswith("claude/"):
        return ""
    said = []
    mine = 0
    for subject in kit.git(top, "log", "-50", "--format=%s", "HEAD").splitlines():
        if not subject.startswith("wip(autosave): "):
            break
        mine += 1
    if mine:
        said.append(f"The newest work on {branch} was saved automatically, not committed by hand (automatic saves: {mine}). "
                    "Keep those saves as they are, or join them into one commit with a proper message.")
    remote = f"origin/{branch}"
    if kit.git(top, "rev-parse", "-q", "--verify", f"refs/remotes/{remote}").strip():
        ahead = [x for x in kit.git(top, "log", "--format=%s", f"HEAD..{remote}").splitlines()]
        saved = [x for x in ahead if x.startswith("wip(autosave): ")]
        if saved:
            said.append(f"Work from an earlier session is saved online ({remote}) and not in this folder: {len(ahead)} commit(s), "
                        f"automatic saves among them: {len(saved)}. To bring it back: `git merge --ff-only {remote}`")
    return "Autosave: " + " ".join(said) if said else ""


def save(path: str, push: bool = True) -> str:
    """Return what was done, one word: saved, or why it was skipped."""
    if off():
        return "off"
    if not path or not os.path.isfile(path):
        return "no-file"
    top, gitdir, common, branch = place(os.path.dirname(os.path.abspath(path)))      # git call 1 of 4
    if not top:
        return "no-repo"
    rel = os.path.relpath(os.path.realpath(path), os.path.realpath(top)).replace(os.sep, "/")
    if rel.startswith("../") or SECRET.search(rel):
        return "refused"
    if not branch.startswith("claude/"):
        return "not-claude-branch"
    if any(os.path.exists(os.path.join(gitdir, b)) for b in BUSY):
        return "busy"
    if rel in kit.kept(top, os.path.join(common, kit.KEEP_LIST)):              # read from disk: no git call
        return "kept"
    if ok(top, "check-ignore", "-q", "--", rel):                               # 2
        return "ignored"
    try:                                       # the commit runs no hook and is pushed: the text is read here
        with open(path, "rb") as handle:
            if HOLDS.search(handle.read(2_000_000)):
                return "refused"
    except OSError:
        return "no-file"
    if not ok(top, "add", "--", rel):                                          # 3
        return "add-failed"
    if not ok(top, "commit", "-q", "--no-verify", "-m", f"wip(autosave): {rel}{TRAILER}", "--", rel):   # 4
        return "unchanged" if ok(top, "diff", "--cached", "--quiet", "--", rel) else "commit-failed"     # failure only
    if push:
        background_push(top, branch, gitdir)
    return "saved"


def background_push(top: str, branch: str, gitdir: str) -> None:
    lock = os.path.join(gitdir, "autosave-push.lock")
    try:
        if time.time() - os.path.getmtime(lock) < 20:
            return                                  # a pusher is waiting to begin: it pushes this commit too
    except OSError:
        pass
    open(lock, "w").close()
    # the lock goes before the push begins: a save made while one is under way needs a pusher of its own. Held to the end,
    # it kept that commit here until the next edit, and a session's last edit has none (2026-12-24)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.Popen([sys.executable, "-S", "-B", "-c", PUSHER, lock, branch, str(BURST)], cwd=top, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    if name == "Stop":
        save_staged(str(kit.root(ev)))
        return None
    if name == "SessionStart":
        text = where(str(kit.root(ev)))
        return kit.context("SessionStart", text) if text else None
    if name == "PostToolUse" and ev.get("tool_name") in TOOLS:
        ti = ev.get("tool_input") or {}
        path = ti.get("file_path") or ti.get("notebook_path") or ""
        if path and not os.path.isabs(path):                   # Claude Code sends absolute paths: no git call here
            path = str(kit.root(ev) / path)
        save(path)
    return None                                     # an edit or a Stop: never speaks, never blocks


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    f = top / "a.txt"
    f.write_text("1", encoding="utf-8")
    kit.git(top, "checkout", "-q", "-B", "master")
    bad += ["saved on master"] * (save(str(f), push=False) != "not-claude-branch")
    kit.git(top, "checkout", "-q", "-b", "claude/x")
    keyed = top / "config.py"
    keyed.write_text('T = "' + "gh" + "p_" + "a" * 36 + '"\n', encoding="utf-8")
    bad += ["a file holding a token was committed"] * (save(str(keyed), push=False) != "refused")
    keyed.unlink()
    plain = top / "secretary.py"
    plain.write_text("x = 1\n", encoding="utf-8")
    bad += ["secretary.py was refused as a secret"] * (save(str(plain), push=False) != "saved")
    (top / "other.txt").write_text("not mine", encoding="utf-8")
    bad += ["an edit on a claude/* branch was not saved"] * (save(str(f), push=False) != "saved")
    bad += ["more than the edited path was committed"] * ("other.txt" not in kit.git(top, "status", "--porcelain"))
    bad += ["the commit is not marked WIP"] * ("wip(autosave): a.txt" not in kit.git(top, "log", "-1", "--format=%B"))
    bad += ["an unchanged file made a commit"] * (save(str(f), push=False) != "unchanged")
    e = top / ".env"
    e.write_text("K=1", encoding="utf-8")
    bad += ["a secret-looking file was committed"] * (save(str(e), push=False) != "refused")
    (top / ".gitignore").write_text("tmp.log\n", encoding="utf-8")
    (top / "tmp.log").write_text("x", encoding="utf-8")
    bad += ["an ignored file was committed"] * (save(str(top / "tmp.log"), push=False) != "ignored")
    keep = Path(kit.git(top, "rev-parse", "--absolute-git-dir").strip()) / "info" / "keep-uncommitted"
    keep.parent.mkdir(parents=True, exist_ok=True)
    keep.write_text("# left on purpose\nother.txt\n", encoding="utf-8")
    bad += ["a file on the keep list was committed"] * (save(str(top / "other.txt"), push=False) != "kept")
    f.write_text("2", encoding="utf-8")
    for switch in ("GHM_AUTOSAVE", "AUTOSAVE"):
        os.environ[switch] = "0"
        bad += [f"{switch}=0 did not switch it off"] * (save(str(f), push=False) != "off")
        os.environ.pop(switch)
    head = kit.git(top, "rev-parse", "HEAD")
    bad += ["it spoke"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "cwd": str(top),
                                  "tool_input": {"file_path": str(f)}}) is not None)
    bad += ["a Read made a commit"] * (kit.git(top, "rev-parse", "HEAD") != head)
    bad += stop_and_start_selftest() + held_and_pushing_selftest()
    wt = top.parent / (top.name + "-wt")                       # a linked worktree, where GithubMaster's sessions work
    kit.git(top, "worktree", "add", "-q", str(wt), "-b", "claude/wt")
    (wt / "w.txt").write_text("w", encoding="utf-8")
    bad += ["an edit in a linked worktree was not saved"] * (save(str(wt / "w.txt"), push=False) != "saved")
    (wt / "other.txt").write_text("kept in the shared .git/info", encoding="utf-8")
    bad += ["a worktree did not read the shared keep list"] * (save(str(wt / "other.txt"), push=False) != "kept")
    (top / ".git" / "MERGE_HEAD").write_text("x", encoding="utf-8")
    bad += ["saved during a merge"] * (save(str(f), push=False) != "busy")
    bad += ["staged work saved during a merge"] * (save_staged(str(top), push=False) != "busy")
    return kit.report("savepoint.autosave", bad)


def stop_and_start_selftest() -> list:
    top = kit.sandbox()
    t = str(top)
    kit.git(top, "checkout", "-q", "-B", "master")
    (top / "s1.txt").write_text("1", encoding="utf-8")
    kit.git(top, "add", "s1.txt")
    bad = ["staged work saved on master"] * (save_staged(t, push=False) != "not-claude-branch")
    kit.git(top, "checkout", "-q", "-b", "claude/y")
    bad += ["a start with nothing autosaved spoke"] * (where(t) != "")
    (top / "s2.txt").write_text("2", encoding="utf-8")
    kit.git(top, "add", "s2.txt")
    (top / "loose.txt").write_text("scratch", encoding="utf-8")        # never staged: not saved
    reply({"hook_event_name": "Stop", "cwd": t})
    log = kit.git(top, "log", "-1", "--format=%s")
    bad += ["staged files were not saved at Stop"] * ("wip(autosave): staged 2 files" not in log)
    bad += ["an unstaged file was saved at Stop"] * ("loose.txt" not in kit.git(top, "status", "--porcelain"))
    bad += ["Stop with nothing staged did something"] * (save_staged(t, push=False) != "nothing-staged")
    (top / "id_rsa").write_text("k", encoding="utf-8")
    kit.git(top, "add", "id_rsa")
    bad += ["a staged secret was committed"] * (save_staged(t, push=False) != "refused")
    kit.git(top, "reset", "-q", "id_rsa")
    said = str(reply({"hook_event_name": "SessionStart", "cwd": t}))
    bad += [f"start did not count this branch's autosaves: {said}"] * ("saved automatically" not in said or "automatic saves: 1)" not in said)
    # a reclaimed container: the remote branch holds autosaves this fresh checkout lacks
    tip = kit.git(top, "rev-parse", "HEAD").strip()
    kit.git(top, "update-ref", "refs/remotes/origin/claude/y", tip)
    kit.git(top, "reset", "-q", "--hard", "HEAD~1")
    said = where(t)
    bad += [f"start did not point at the remote's autosaved work: {said}"] * (
        "(origin/claude/y) and not in this folder: 1 commit(s), automatic saves among them: 1." not in said
        or "`git merge --ff-only origin/claude/y`" not in said)
    return bad


def held_and_pushing_selftest() -> list:
    """The index held by another git for a moment, and an edit saved while an earlier save is still being pushed."""
    import threading
    global BURST
    BURST = 0.1
    top = kit.sandbox()
    t, bad = str(top), []
    kit.git(top, "checkout", "-q", "-B", "claude/z")
    f = top / "z.txt"
    f.write_text("1", encoding="utf-8")
    held = Path(place(t)[1]) / "index.lock"
    held.write_text("", encoding="utf-8")
    freed = threading.Timer(0.25, held.unlink)
    freed.start()
    bad += ["an edit made while another git held the index was not saved"] * (save(str(f), push=False) != "saved")
    freed.join()
    kit.git(top, "remote", "remove", "origin")
    far = top.parent / (top.name + "-far.git")
    kit.git(top, "init", "-q", "--bare", str(far))
    kit.git(top, "remote", "add", "origin", far.as_posix())
    begun, go_on = far / "begun", far / "go-on"
    hook = far / "hooks" / "pre-receive"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\n: > '{begun.as_posix()}'\nfor i in $(seq 500); do [ -e '{go_on.as_posix()}' ] && exit 0; sleep 0.02; done\n",
                    encoding="utf-8", newline="\n")
    hook.chmod(0o755)

    def until(what, seconds: float) -> bool:
        end = time.time() + seconds
        while not what() and time.time() < end:
            time.sleep(0.02)
        return bool(what())
    kit.git(top, "-C", str(far), "config", "core.hooksPath", (far / "hooks").as_posix())
    f.write_text("2", encoding="utf-8")
    save(str(f))
    if not until(begun.exists, 30):
        return bad + ["the push never began"]
    f.write_text("3", encoding="utf-8")                  # the last edit of a session, made while the first is on its way
    save(str(f))
    go_on.write_text("", encoding="utf-8")
    tip = kit.git(top, "rev-parse", "HEAD").strip()
    there = lambda: kit.git(top, "ls-remote", "origin", "refs/heads/claude/z").startswith(tip)
    return bad + ["an edit saved during a push was never pushed"] * (not until(there, 30))


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
