"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when there is work to check (uncommitted changes, or commits not yet
                  pushed). A failure sends the session back with the last lines of the check's output
                  (exit 2), up to LIMIT times in one turn. If a check still fails after that, the
                  response is shut down there and Max is shown why (`continue: false`). Every message
                  says how many times the session has been sent back and what happens at the limit.
    --run         runs the whole list now, whatever the state, and reports each line. Exit 1 on a
                  failure. This is what a git pre-commit hook calls, so a commit made by any route
                  meets the same list.
    --list        prints the commands.

A guard refuses an action; a check gives a verdict. Each check is one command that exits 0 or does not.
The list is one command per line, run from the repo root, `#` for comments. Only an installer adds a
line (settings_merge.check); the file is in config/do-not-edit.txt and denied to the editing tools,
because a session that can delete a failing check will.
"""

from __future__ import annotations

import hashlib
import json
import os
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
LIMIT = 8        # Max, 2026-11-16: keep 8. It is also Claude Code's own cap on a Stop hook sending a session back.


def commands() -> list[str]:
    path = ROOT / CHECKS
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.is_file() else []
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return done.stdout.strip() if done.returncode == 0 else ""


def run(command: str) -> tuple[bool, str]:
    """Run one check without the variables git lends a commit's hook. With them, a check that runs git in
    another folder (a selftest's throwaway repo) writes into this commit's index and the commit fails."""
    env = {name: value for name, value in os.environ.items() if name not in GIT_LENDS}
    done = subprocess.run(command, cwd=ROOT, shell=True, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", env=env)
    lines = (done.stdout + done.stderr).strip().splitlines()
    hidden = [line for line in lines[:-TAIL] if "FAILED" in line]       # a failure above the tail is still named
    return done.returncode == 0, "\n".join(hidden + lines[-TAIL:])


def fingerprint() -> str:
    """What the checks judged: HEAD, the changes on top of it, untracked files' bytes, and the list itself.
    The same fingerprint as the last full pass means nothing they read has changed, so the gate skips the run.
    Added 2026-11-27: without it every stop on a dirty tree reran the whole list (about 40 s), turn after turn."""
    h = hashlib.sha256()
    for part in (git("rev-parse", "HEAD"), git("status", "--porcelain"), git("diff", "HEAD", "--binary"),
                 "\n".join(commands())):
        h.update(part.encode("utf-8", "replace") + b"\0")
    for name in sorted(git("ls-files", "-o", "--exclude-standard").splitlines()):
        try:
            h.update(name.encode() + b"\0" + (ROOT / name).read_bytes() + b"\0")
        except OSError:
            h.update(name.encode() + b"\0?\0")
    return h.hexdigest()


def passed(mark: str | None = None) -> bool:
    """Read (no mark) or write the fingerprint of the last full pass, kept in the git folder."""
    folder = git_folder()
    if not folder:
        return False
    file = folder / "gate-passed.txt"
    try:
        if mark is not None:
            file.write_text(mark, encoding="utf-8")
            return True
        return file.read_text(encoding="utf-8").strip() == fingerprint()
    except OSError:
        return False


def run_all() -> int:
    failed = 0
    for command in commands():
        ok, tail = run(command)
        print(("ok      " if ok else "FAILED  ") + command)
        if not ok:
            failed += 1
            print("\n".join("    " + line for line in tail.splitlines()))
    print(f"GATE {'FAILED' if failed else 'OK'} ({len(commands())} checks)")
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


def stop(event: dict) -> int:
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    if passed():
        return 0
    mark = fingerprint()
    for command in commands():
        ok, tail = run(command)
        if ok:
            continue
        count = sent_back(event)
        try:            # the session is told below; Max is not, so rebuild.notice shows him this line before his next message
            with open((git_folder() or Path(os.devnull)) / "notice-ledger.jsonl", "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "gate.base", "what":
                                         f"a check failed: `{command}`: " + (tail.splitlines() or [""])[-1][:200]}) + "\n")
        except OSError:
            pass
        if count > LIMIT:
            print(json.dumps({"continue": False, "stopReason":
                  f"GATE FAILED: `{command}` still fails after the session was sent back {LIMIT} times. "
                  f"This work is not finished.\n{tail}"}))
            return 0
        print(f"CHECK FAILED: `{command}` (sent back {count} of {LIMIT}). Fix what it names before finishing. "
              f"After {LIMIT} the response is shut down and {OWNER} is shown the failure. If it needs a decision "
              f"that is {OWNER}'s, ask them and say so in your final message; do not work around it.\n{tail}",
              file=sys.stderr)
        return 2
    passed(mark)
    return 0


def main() -> int:
    global ROOT
    sys.stdout.reconfigure(encoding="utf-8")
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
    # In a git worktree Claude Code runs the main checkout's hooks and names the worktree only in the event,
    # so the checkout judged is the one that holds the file, or the session's folder: never this file's own.
    # Without this a session in a worktree is never checked, and is sent back for what another left in the main one.
    asked = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    at = Path(os.path.abspath(str(asked.get("file_path") or event.get("cwd") or ROOT)))
    ROOT = next((tree for tree in (Path(os.path.abspath(note.parent / note.read_text(encoding="utf-8", errors="replace").strip())).parent
                                   for note in (ROOT / ".git" / "worktrees").glob("*/gitdir")) if tree == at or tree in at.parents), ROOT)
    return stop(event)


if __name__ == "__main__":
    sys.exit(main())
