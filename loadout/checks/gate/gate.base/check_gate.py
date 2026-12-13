"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when there is work to check (uncommitted changes, or commits not yet
                  pushed) and the tree is not the one the list last passed on, byte for byte (a stop after
                  only answering a question cost a ~94 s list again: sure-quality 4x slower, 2026-12-12). A failure sends the session back with the last lines of the check's output
                  (exit 2), up to LIMIT times in one turn. If a check still fails after that, the
                  response is shut down there and Max is shown why (`continue: false`). Every message
                  says how many times the session has been sent back and what happens at the limit.
    --run         runs the whole list now, whatever the state, and reports each line. Exit 1 on a
                  failure. This is what a git pre-commit hook calls, so a commit made by any route
                  meets the same list.
    --list        prints the commands.
    --guard       PreToolUse hook (Bash, installed with --commits): exit 2 for a command that lets a commit skip the git
                  hook: commit/merge --no-verify (or a prefix), commit -n (also -anm), core.hooksPath set by -c,
                  GIT_CONFIG_* or `git config`, commit-tree / update-ref HEAD, or a write to .githooks/.

A guard refuses an action; a check gives a verdict. Each check is one command that exits 0 or does not.
The list is one command per line, run from the repo root, `#` for comments. Only an installer adds a
line (settings_merge.check); the file is in config/do-not-edit.txt and denied to the editing tools,
because a session that can delete a failing check will.
"""

from __future__ import annotations

import hashlib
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
    try:                # no stdin and a limit: a check that waits on a question, or never ends, fails instead of every commit hanging
        done = subprocess.run(command, cwd=ROOT, shell=True, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", env=env, stdin=subprocess.DEVNULL, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f"still running after {CHECK_TIMEOUT} seconds: stopped"
    lines = (done.stdout + done.stderr).strip().splitlines()
    hidden = [line for line in lines[:-TAIL] if "FAILED" in line]       # a failure above the tail is still named
    return done.returncode == 0, "\n".join(hidden + lines[-TAIL:])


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


def tree() -> str:
    """The work as it stands: HEAD, the diff from it, every untracked file's bytes, and the list itself."""
    digest = hashlib.sha256("\0".join([git("rev-parse", "HEAD"), git("diff", "HEAD", "--binary"), *commands()]).encode())
    for name in sorted(git("ls-files", "--others", "--exclude-standard", "-z").split("\0")):
        try:
            digest.update(name.encode() + b"\0" + (ROOT / name).read_bytes() if name else b"")
        except OSError:
            digest.update(name.encode())
    return digest.hexdigest()


def stop(event: dict) -> int:
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    passed, now = (git_folder() or Path(os.devnull)) / "gate-passed.txt", tree()
    try:
        if passed.read_text(encoding="utf-8") == now:
            return 0
    except OSError:
        pass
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
    try:
        passed.write_text(now, encoding="utf-8")
    except OSError:
        pass
    return 0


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
    if "--guard" in sys.argv:
        why = refuses(str((event.get("tool_input") or {}).get("command") or "")) if event.get("tool_name") == "Bash" else ""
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
