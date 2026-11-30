"""The gate: every command in config/checks.txt must pass. Installed by gate.base as
.claude/hooks/check_gate.py. Standard library only.

    Stop hook     runs the list when there is work to check (uncommitted changes, or commits not yet
                  pushed). A failure sends the session back (exit 2), up to LIMIT times in one turn. If
                  a check still fails after that, the response is shut down there and Max is shown why
                  (`continue: false`). Every message says how many times the session has been sent back
                  and what happens at the limit.
                  What a failure sends: the check's whole output goes to <git folder>/gate-failed.txt,
                  and the session gets the lines that say FAILED (all of it when it is SHOWN lines or
                  less, the last SHOWN when no line says so) and that path. The same lines again in
                  the same turn are one line: every later turn re-reads what a hook sent.
                  What is not run again: a python check, when nothing it reads has changed since the
                  whole list last passed (state(): the commands, HEAD, git status, the diff, and the
                  size and time of each changed or new file). Any other command (git config, a shell
                  line) reads things no hash here covers, and runs at every stop.
    --run         runs the whole list now, whatever the state, and reports each line. Exit 1 on a
                  failure. Nothing is skipped here. This is what a git pre-commit hook calls, so a
                  commit made by any route meets the same list.
    --list        prints the commands.
    --selftest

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
import subprocess
import sys
import time
from pathlib import Path

GIT_LENDS = ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE", "GIT_PREFIX")
HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".git").exists() or (p / ".claude").is_dir()), HERE.parent)
OWNER = os.environ.get("GHM_OWNER") or "the owner"      # what this PC's owner is called: an installer writes it into the settings
CHECKS = "config/checks.txt"
TAIL = 30        # lines of a failing check that --run prints, and that Max is shown at the limit
SHOWN = 12       # lines of a failing check a session is sent; the rest waits in WHOLE
MARKED = re.compile(r"FAIL|REFUSED|ISLAND|Traceback|Error\b")
WHOLE = "gate-failed.txt"      # these three are in the checkout's git folder (git_folder)
PASSED = "gate-passed.txt"     # state() when the whole list last passed
COUNT = "gate-sent-back.json"
WATCHED = ("graphify-out/graph.json",)      # read by a check, ignored by git: its size and time are part of the state
FIRST = re.compile(r'^\s*(?:"([^"]+)"|(\S+))')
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
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def run_all() -> int:
    failed = 0
    for command in commands():
        ok, said = run(command)
        print(("ok      " if ok else "FAILED  ") + command)
        if not ok:
            failed += 1
            lines = said.splitlines()
            hidden = [line for line in lines[:-TAIL] if "FAILED" in line]       # a failure above the tail is still named
            print("\n".join("    " + line for line in hidden + lines[-TAIL:]))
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


def pure(command: str) -> bool:
    """A check whose verdict depends only on what state() hashes: python run on a file, and nothing else on
    the line. `git config --get ...`, a pipe, two commands joined: those read what no hash here covers."""
    first = FIRST.match(command)
    name = Path((first.group(1) or first.group(2)).replace("\\", "/")).stem.lower() if first else ""
    return (name.startswith("python") or name == "py") and not re.search(r"[;&|<>`$]", command)


def state() -> str:
    """One hash of everything a python check can read in this checkout: the list itself, the python that
    runs it, HEAD, what git status says, the diff against HEAD, and the size and time of every file status
    names (a new file is in no diff) and of WATCHED."""
    listed = git("status", "--porcelain", "--untracked-files=all")
    parts = [sys.version, "\n".join(commands()), git("rev-parse", "HEAD"), listed, git("diff", "HEAD")]
    for rel in [line[3:].strip().strip('"').split(" -> ")[-1] for line in listed.splitlines()] + list(WATCHED):
        try:
            seen = (ROOT / rel).stat()
            parts.append(f"{rel} {seen.st_size} {seen.st_mtime_ns}")
        except OSError:
            parts.append(rel + " gone")
    return hashlib.sha256("\n\0".join(parts).encode("utf-8", "replace")).hexdigest()


def shown(said: str) -> str:
    """The lines of a failing check's output a session is sent: all of a short one; of a long one the lines
    that say what failed, or its end when no line says so."""
    lines = said.splitlines()
    if len(lines) <= SHOWN:
        return said
    marked = [line[:300] for line in lines if MARKED.search(line)]
    return "\n".join(marked[:SHOWN] + [f"(and {len(marked) - SHOWN} more such lines)"] * (len(marked) > SHOWN)
                     or lines[-SHOWN:])


def sent_back(event: dict, mark: str = "") -> tuple[int, bool]:
    """(how many times in a row this turn has been sent back, counting this one; whether the time before
    sent the same lines: `mark`). Kept per session in the checkout's git folder; a stop that is not a
    continuation starts the count again."""
    folder = git_folder()
    session = str(event.get("session_id") or "?")
    try:
        kept = json.loads((folder / COUNT).read_text(encoding="utf-8")) if folder and event.get("stop_hook_active") else {}
        before, again = int(kept.get(session, 0)), bool(mark) and kept.get("mark") == mark and session in kept
    except (OSError, ValueError, TypeError, AttributeError):
        before, again = 0, False
    try:
        if folder:
            (folder / COUNT).write_text(json.dumps({session: before + 1, "mark": mark}), encoding="utf-8")
    except OSError:
        pass
    return before + 1, again


def stop(event: dict) -> int:
    if not (git("status", "--porcelain") or git("rev-list", "@{u}..HEAD")):
        return 0
    folder, now = git_folder(), state()
    try:
        same = bool(folder) and (folder / PASSED).read_text(encoding="utf-8").strip() == now
    except OSError:
        same = False
    for command in commands():
        if same and pure(command):
            continue
        ok, said = run(command)
        if ok:
            continue
        lines = shown(said)
        count, again = sent_back(event, hashlib.sha256((command + "\n" + lines).encode("utf-8", "replace")).hexdigest())
        where = ""
        try:            # the session is told below; Max is not, so rebuild.notice shows him this line before his next message
            with open((folder or Path(os.devnull)) / "notice-ledger.jsonl", "a", encoding="utf-8") as handle:
                handle.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"), "by": "gate.base", "what":
                                         f"a check failed: `{command}`: " + (said.splitlines() or [""])[-1][:200]}) + "\n")
            if folder and lines != said:
                (folder / WHOLE).write_text(f"{command}\n{time.strftime('%Y-%m-%d %H:%M:%S')}\n\n{said}\n", encoding="utf-8")
                where = f"\nThese are {len(lines.splitlines())} of {len(said.splitlines())} lines. All of them: {(folder / WHOLE).as_posix()}"
        except OSError:
            pass
        if not where:
            lines = "\n".join(said.splitlines()[-TAIL:])      # nowhere to keep the rest: the end of it, as before
        if count > LIMIT:
            print(json.dumps({"continue": False, "stopReason":
                  f"GATE FAILED: `{command}` still fails after the session was sent back {LIMIT} times. "
                  f"This work is not finished.\n{lines}{where}"}))
            return 0
        if again:
            print(f"CHECK FAILED AGAIN: `{command}` says the same lines as the last time (sent back {count} of {LIMIT}; "
                  f"after {LIMIT} the response is shut down and {OWNER} is shown the failure)."
                  + where.replace("\n", " ").replace("These are", "They were"), file=sys.stderr)
            return 2
        print(f"CHECK FAILED: `{command}` (sent back {count} of {LIMIT}). Fix what it names before finishing. "
              f"After {LIMIT} the response is shut down and {OWNER} is shown the failure. If it needs a decision "
              f"that is {OWNER}'s, ask them and say so in your final message; do not work around it.\n{lines}{where}",
              file=sys.stderr)
        return 2
    try:
        if folder and not same:
            (folder / PASSED).write_text(now, encoding="utf-8")
    except OSError:
        pass
    return 0


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    global ROOT
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        ROOT = Path(tmp).resolve() / "repo"
        ran, also = (ROOT.parent / "python-ran.txt").as_posix(), (ROOT.parent / "other-ran.txt").as_posix()
        (ROOT / "config").mkdir(parents=True)
        # a check that counts its runs outside the repo, and fails with 200 lines while bad.txt is there
        (ROOT / "count.py").write_text(
            "import sys, pathlib\nopen(sys.argv[1], 'a').write('x')\nif pathlib.Path('bad.txt').exists():\n"
            "    print('\\n'.join(('FAILED  piece %d' if i % 90 == 5 else 'ok      piece %d') % i for i in range(200)))\n"
            "    sys.exit(1)\n", encoding="utf-8")
        (ROOT / CHECKS).write_text(f'"{sys.executable}" -S -B count.py "{ran}"\necho x>>"{also}"\n', encoding="utf-8")
        (ROOT / "a.txt").write_text("a", encoding="utf-8")
        for args in (["init", "-q"], ["add", "."], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]):
            subprocess.run(["git", *args], cwd=ROOT, capture_output=True)

        def runs(path: str) -> int:
            return Path(path).read_text(encoding="utf-8").count("x") if Path(path).is_file() else 0

        def end(again: bool = False) -> tuple[int, str, str]:
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                code = stop({"session_id": "s", "stop_hook_active": again})
            return code, err.getvalue(), out.getvalue()

        cases = [("a clean tree runs nothing", (end()[0], runs(ran)), (0, 0))]
        (ROOT / "a.txt").write_text("b", encoding="utf-8")
        cases += [("a changed tree runs the list", (end()[0], runs(ran), runs(also)), (0, 1, 1)),
                  ("a second stop with no change runs the python check no second time, the other command again",
                   (end()[0], runs(ran), runs(also)), (0, 1, 2))]
        (ROOT / "a.txt").write_text("cc", encoding="utf-8")
        cases.append(("a change runs it again", (end()[0], runs(ran)), (0, 2)))
        (ROOT / "bad.txt").write_text("x", encoding="utf-8")
        code, first, _ = end()
        whole = git_folder() / WHOLE
        cases += [("a failure sends the session back", code, 2),
                  ("with the lines that say FAILED, the count and the path, not the 200 lines",
                   ("FAILED  piece 5" in first, "FAILED  piece 185" in first, "sent back 1 of 8" in first,
                    whole.as_posix() in first, "ok      piece" in first, len(first) < 900), (True, True, True, True, False, True)),
                  ("and the whole output is in the git folder", whole.read_text(encoding="utf-8").count("piece"), 200)]
        code, second, _ = end(True)
        cases += [("the same failure again is one line", (code, second.count("\n"), "sent back 2 of 8" in second,
                                                          whole.as_posix() in second, "piece" in second), (2, 1, True, True, False)),
                  ("a failing check is never skipped", runs(ran), 4)]
        (ROOT / "bad.txt").unlink()
        cases.append(("back in a state that passed: not run again", (end()[0], runs(ran)), (0, 4)))
        (ROOT / "bad.txt").write_text("x", encoding="utf-8")
        for _ in range(LIMIT):
            end(True)
        shut = end(True)
        cases += [("after the limit the response is shut down", (shut[0], '"continue": false' in shut[2]), (0, True)),
                  ("a new turn is told the lines again", "FAILED  piece 5" in end()[1], True)]
        (ROOT / "bad.txt").unlink()
        before = runs(ran)
        with contextlib.redirect_stdout(io.StringIO()):
            cases.append(("--run skips nothing", (run_all(), runs(ran) - before), (0, 1)))
        cases += [(f"pure: {command}", pure(command), want) for command, want in (
            ("python -S -B loadout/checks/x.py --all", True), ('"C:\\Program Files\\Python312\\python.exe" -B x.py', True),
            ("git config --get core.hooksPath", False), ("python -B x.py && git status", False), ("pytest -q", False))]
        cases.append(("a short failure is sent whole", shown("a\nb"), "a\nb"))
        problems = [f"{label}: wanted {want!r}, got {got!r}" for label, got, want in cases if got != want]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("GATE " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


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
    # As a hook, the project Claude Code names is the one judged: for an installed copy that is the folder the file
    # is in anyway; for this file run from GithubMaster (bench --hostile), it is not GithubMaster's own minutes-long gate.
    # --run (git's pre-commit) above keeps this file's own repo: a session elsewhere may have the variable set.
    named = os.environ.get("CLAUDE_PROJECT_DIR", "")
    if named and os.path.isdir(named):
        ROOT = Path(os.path.abspath(named))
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
