"""savepoint.autosave: after each edit on a claude/* branch, commit that one file as a WIP commit and push it to the
session's own branch, so a reclaimed cloud container loses nothing.

    PostToolUse hook (Edit|Write|MultiEdit|NotebookEdit):  python -S -B .claude/hooks/savepoint_autosave.py --hook
    python savepoint_autosave.py --selftest

Ported from the brain repo's .claude/hooks/autosave.py (max0wellseltzer-wow/brain#20), not written twice: same rules,
on hookkit, plus the keep list. On each edit it commits the edited path only (never `add -A`) as
"wip(autosave): <path>" with --no-verify (a WIP save, not a finished commit: the gate runs on the session's own
commits), then pushes in the background: one pusher at a time, 2 s wait so a burst of edits goes up in one push,
retries 1/2/4/8 s, `git push -u origin <branch>` to the branch the session is on and nothing else.
It stays silent and saves nothing when: the branch is not claude/* (so never master or main, never a detached HEAD);
the file is outside the checkout, ignored by git, looks like a secret (.env, *.pem, *.key, id_*, credentials*,
*secret*), or is on the keep list (<git dir>/info/keep-uncommitted, written by sweep.hookfiles `keep`); a merge,
rebase, cherry-pick or revert is under way; or GHM_AUTOSAVE=0. A failure never blocks the edit and never speaks.
A file changed only by a shell command is not saved here (savepoint.prompt keeps those locally, at each prompt).
Standard library only.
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

SECRET = re.compile(r"(^|/)(\.env(\..*)?|.*\.(pem|key|p12|pfx)|id_[a-z0-9]+|credentials.*|.*secret.*)$", re.I)
BUSY = ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
TRAILER = "\n\nCo-Authored-By: Claude <noreply@anthropic.com>"


def ok(top, *args: str) -> bool:
    """git in `top` succeeded (GIT_* dropped, as hookkit.git does)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        return subprocess.run(["git", *args], cwd=str(top), capture_output=True, timeout=60, env=env).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def save(path: str, push: bool = True) -> str:
    """Return what was done, one word: saved, or why it was skipped."""
    if os.environ.get("GHM_AUTOSAVE") == "0":
        return "off"
    if not path or not os.path.isfile(path):
        return "no-file"
    top = kit.git(os.path.dirname(os.path.abspath(path)), "rev-parse", "--show-toplevel").strip()
    if not top:
        return "no-repo"
    rel = os.path.relpath(os.path.realpath(path), os.path.realpath(top)).replace(os.sep, "/")
    if rel.startswith("../") or SECRET.search(rel):
        return "refused"
    branch = kit.git(top, "branch", "--show-current").strip()
    if not branch.startswith("claude/"):
        return "not-claude-branch"
    gitdir = kit.git(top, "rev-parse", "--absolute-git-dir").strip()
    if any(os.path.exists(os.path.join(gitdir, b)) for b in BUSY):
        return "busy"
    if rel in kit.kept(top):
        return "kept"
    if ok(top, "check-ignore", "-q", "--", rel):
        return "ignored"
    if not ok(top, "add", "--", rel):
        return "add-failed"
    if ok(top, "diff", "--cached", "--quiet", "--", rel):
        return "unchanged"
    if not ok(top, "commit", "-q", "--no-verify", "-m", f"wip(autosave): {rel}{TRAILER}", "--", rel):
        return "commit-failed"
    if push:
        background_push(top, branch, gitdir)
    return "saved"


def background_push(top: str, branch: str, gitdir: str) -> None:
    lock = os.path.join(gitdir, "autosave-push.lock")
    try:
        if time.time() - os.path.getmtime(lock) < 120:
            return                                  # a pusher is already waiting; it pushes this commit too
    except OSError:
        pass
    open(lock, "w").close()
    script = (f"sleep 2; for i in 1 2 4 8; do git push -q -u origin 'refs/heads/{branch}:refs/heads/{branch}' "
              f"&& break; sleep $i; done; rm -f '{lock}'")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    subprocess.Popen(["bash", "-c", script], cwd=top, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, env=env)


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "PostToolUse" and ev.get("tool_name") in TOOLS:
        ti = ev.get("tool_input") or {}
        path = ti.get("file_path") or ti.get("notebook_path") or ""
        if path and not os.path.isabs(path):
            path = str(kit.root(ev) / path)
        save(path)
    return None                                     # never speaks, never blocks


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    f = top / "a.txt"
    f.write_text("1", encoding="utf-8")
    kit.git(top, "checkout", "-q", "-B", "master")
    bad += ["saved on master"] * (save(str(f), push=False) != "not-claude-branch")
    kit.git(top, "checkout", "-q", "-b", "claude/x")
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
    os.environ["GHM_AUTOSAVE"] = "0"
    f.write_text("2", encoding="utf-8")
    bad += ["GHM_AUTOSAVE=0 did not switch it off"] * (save(str(f), push=False) != "off")
    os.environ.pop("GHM_AUTOSAVE")
    head = kit.git(top, "rev-parse", "HEAD")
    bad += ["it spoke"] * (reply({"hook_event_name": "PostToolUse", "tool_name": "Read", "cwd": str(top),
                                  "tool_input": {"file_path": str(f)}}) is not None)
    bad += ["a Read made a commit"] * (kit.git(top, "rev-parse", "HEAD") != head)
    (top / ".git" / "MERGE_HEAD").write_text("x", encoding="utf-8")
    bad += ["saved during a merge"] * (save(str(f), push=False) != "busy")
    return kit.report("savepoint.autosave", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
