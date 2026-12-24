"""state.py: one line of this checkout's git state, for a session that waits on a background gate. Installed by install.py
as .claude/skills/worktree-state/state.py; standard library only.

    python -I -B .claude/skills/worktree-state/state.py                  the line, exit 0; NOT A GIT REPO, exit 2
    python -I -B .claude/skills/worktree-state/state.py --out FILE       the line, then the last 160 bytes of FILE
    python -I -B .claude/skills/worktree-state/state.py --proc PATTERN   the line, then proc: alive (N), proc: gone,
                                                                         or proc: not checked where there is no /proc
    python -I -B state.py --selftest

The line is `branch | HEAD short-hash subject | changed N untracked N | ahead N behind N | stash N | op ...`, at most 200
characters, and no path is printed. Its git questions are all started before any is read (doctorGHM.git's batch), and
the status is counted as wip_cap.py reads it (porcelain, -uall). Every GIT_* variable is dropped, as hookkit.git does.
--proc counts a process whose command line holds PATTERN, and never this script or its parent shell, so a pattern in
the shell's own command line does not read as alive. The script reports; what a gate's result means is the model's.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

LINE_MAX, SUBJECT_MAX, TAIL_BYTES = 200, 60, 160
PROC = Path("/proc")
HERE = Path(__file__).resolve()


def clean_env() -> dict:
    """The environment git runs in: GIT_* dropped, so a sandbox or a hook never reaches the real repo."""
    return {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}


def git(*asks: tuple) -> list:
    """git's answers, asked at once: every command starts before any is read (doctorGHM.git). Text is kept as git wrote it."""
    runs = [subprocess.Popen(["git", *args], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                             encoding="utf-8", errors="replace", env=clean_env()) for args in asks]
    return [run.communicate()[0] for run in runs]


def facts() -> str | None:
    """The line for the checkout this runs in, or None where it is not a git work tree (or git does not run)."""
    try:
        (inside, branch, short, subject, status, counts, stash, merge, rebase, rebase_apply, pick) = git(
            ("rev-parse", "--is-inside-work-tree"),
            ("rev-parse", "--abbrev-ref", "HEAD"),
            ("rev-parse", "--short", "HEAD"),
            ("log", "-1", "--format=%s"),
            ("status", "--porcelain", "-uall"),
            ("rev-list", "--left-right", "--count", "HEAD...@{u}"),
            ("stash", "list"),
            ("rev-parse", "--git-path", "MERGE_HEAD"),
            ("rev-parse", "--git-path", "rebase-merge"),
            ("rev-parse", "--git-path", "rebase-apply"),
            ("rev-parse", "--git-path", "CHERRY_PICK_HEAD"),
        )
    except OSError:                                   # no git program on this PC
        return None
    if inside.strip() != "true":
        return None
    lines = status.splitlines()
    untracked = sum(line.startswith("?? ") for line in lines)
    pair = counts.split()                             # HEAD...@{u}: left is ahead, right is behind
    sync = f"ahead {pair[0]} behind {pair[1]}" if len(pair) == 2 else "no upstream"
    marks = (("merge", merge), ("rebase", rebase), ("rebase", rebase_apply), ("cherry-pick", pick))
    ops = list(dict.fromkeys(label for label, path in marks if os.path.exists(path.strip())))
    subject = subject.strip()
    if len(subject) > SUBJECT_MAX:
        subject = subject[:SUBJECT_MAX - 3] + "..."
    name = branch.strip()
    head = f"{short.strip()} {subject}" if short.strip() else "no commits yet"
    fields = [("detached" if name == "HEAD" else name) or "no branch", head,
              f"changed {len(lines) - untracked} untracked {untracked}", sync,
              f"stash {sum(1 for line in stash.splitlines() if line.strip())}", "op " + ("+".join(ops) or "none")]
    line = " | ".join(fields)
    return line if len(line) <= LINE_MAX else line[:LINE_MAX - 3] + "..."


def tail(path: Path) -> str:
    """The last TAIL_BYTES bytes of a file (the bundle's cut of tasks/*.output), read from its end: never the whole file."""
    try:
        with path.open("rb") as handle:
            size = handle.seek(0, os.SEEK_END)
            handle.seek(max(0, size - TAIL_BYTES))
            return handle.read(TAIL_BYTES).decode("utf-8", errors="replace")
    except OSError as stop:
        return f"out: cannot read the file ({stop.strerror or type(stop).__name__})"


def proc_state(pattern: str, root: Path = PROC) -> str:
    """alive (N) or gone for processes whose command line holds pattern. Where there is no /proc (Windows, macOS) it
    says so and does not guess. This process and its parent are skipped."""
    if not root.joinpath("self").exists():
        return "proc: not checked (no /proc on this system)"
    skip, found = {str(os.getpid()), str(os.getppid())}, 0
    for name in os.listdir(root):
        if not name.isdigit() or name in skip:
            continue
        try:
            raw = (root / name / "cmdline").read_bytes()
        except OSError:                               # a process that ended, or one this user may not read
            continue
        if pattern in raw.replace(b"\0", b" ").decode("utf-8", errors="replace"):
            found += 1
    return f"proc: alive ({found})" if found else "proc: gone"


def run_cli(cwd: Path, *args: str) -> tuple:
    done = subprocess.run([sys.executable, "-I", "-B", str(HERE), *args], cwd=cwd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=clean_env())
    return done.returncode, done.stdout


def checks(top: Path) -> list:
    """Every selftest case, against a sandbox: a repo with an upstream, one commit behind it and one ahead, one changed
    file and one untracked file. Returns what failed."""
    bad, work, other, bare = [], top / "work", top / "other", top / "origin.git"

    def g(*args: str, cwd: Path = work) -> str:
        return subprocess.run(["git", "-c", "user.name=selftest", "-c", "user.email=selftest@example.invalid",
                               "-c", "commit.gpgsign=false", *args], cwd=cwd, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", env=clean_env(), check=True).stdout

    work.mkdir()
    g("init", "-q", "-b", "main")
    (work / "f.txt").write_text("one\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-q", "-m", "first")
    g("init", "-q", "--bare", "-b", "main", str(bare), cwd=top)
    g("remote", "add", "origin", str(bare))
    g("push", "-q", "-u", "origin", "main")
    g("clone", "-q", str(bare), str(other), cwd=top)
    (other / "g.txt").write_text("elsewhere\n", encoding="utf-8")
    g("add", ".", cwd=other)
    g("commit", "-q", "-m", "from elsewhere", cwd=other)
    g("push", "-q", "origin", "main", cwd=other)
    g("fetch", "-q", "origin")                                   # work is now one commit behind its upstream
    (work / "local.txt").write_text("x\n", encoding="utf-8")
    g("add", ".")
    g("commit", "-q", "-m", "local work")                        # and one commit ahead
    (work / "f.txt").write_text("two\n", encoding="utf-8")       # one changed file
    (work / "new.txt").write_text("new\n", encoding="utf-8")     # one untracked file

    code, out = run_cli(work)
    line = out.splitlines()[0] if out.strip() else ""
    bad += ["the run did not exit 0"] * (code != 0)
    bad += ["the output is not one line"] * (out.count("\n") != 1)
    bad += ["the line does not name branch main"] * ("main" not in line)
    bad += ["the counts are not changed 1 untracked 1"] * ("changed 1 untracked 1" not in line)
    bad += ["ahead and behind are not 1 and 1"] * ("ahead 1 behind 1" not in line)
    bad += ["the line is over 200 characters"] * (len(line) > LINE_MAX)

    g("commit", "--amend", "-q", "-m", "long subject " * 20)       # the subject is cut, the line still fits
    code, out = run_cli(work)
    bad += ["a long subject was not cut"] * ("..." not in out)
    bad += ["the line with a long subject is over 200 characters"] * (len(out.splitlines()[0]) > LINE_MAX)

    g("stash", "push", "-q", "-m", "selftest")                    # takes f.txt, leaves the untracked file
    _, out = run_cli(work)
    bad += ["a stash entry is not counted"] * ("stash 1" not in out)

    marker = work / g("rev-parse", "--git-path", "MERGE_HEAD").strip()
    marker.write_text("0" * 40 + "\n", encoding="utf-8")          # a merge in progress, as git leaves it
    try:
        _, out = run_cli(work)
    finally:
        marker.unlink(missing_ok=True)
    bad += ["a merge in progress is not named"] * ("op merge" not in out)

    (work / "out.txt").write_text("x" * 300 + "END", encoding="utf-8")
    _, out = run_cli(work, "--out", "out.txt")
    bad += ["--out did not print the last 160 bytes"] * (not out.rstrip("\n").endswith(("x" * 300 + "END")[-TAIL_BYTES:]))

    fake = top / "proc"                                          # the /proc reader, on a folder it can be given
    (fake / "self").mkdir(parents=True)
    (fake / "101").mkdir()
    (fake / "101" / "cmdline").write_bytes(b"python\0x.py\0NEEDLE\0")
    (fake / str(os.getpid())).mkdir()
    (fake / str(os.getpid()) / "cmdline").write_bytes(b"python\0NEEDLE\0")
    bad += ["the /proc reader did not count one process and skip its own"] * (proc_state("NEEDLE", fake) != "proc: alive (1)")
    bad += ["with no /proc the answer was guessed"] * (proc_state("NEEDLE", top / "no-proc")
                                                       != "proc: not checked (no /proc on this system)")
    if PROC.joinpath("self").exists():                           # a real process, started and stopped here
        needle = "wtstate-" + uuid.uuid4().hex
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)", needle])
        try:
            _, out = run_cli(work, "--proc", needle)
            bad += ["a live process was not seen"] * ("proc: alive" not in out)
        finally:
            child.kill()
            child.wait()
        _, out = run_cli(work, "--proc", needle)
        bad += ["a process that ended is still seen"] * ("proc: gone" not in out)

    plain = top / "plain"
    plain.mkdir()
    code, out = run_cli(plain)
    bad += ["a folder that is no repo did not exit 2"] * (code != 2)
    bad += ["a folder that is no repo did not give one NOT A GIT REPO line"] * (out != "NOT A GIT REPO\n")
    return bad


def selftest() -> int:
    top = Path(tempfile.mkdtemp(prefix="wtstate-"))
    try:
        bad = checks(top)
    except (subprocess.CalledProcessError, OSError) as stop:
        bad = [f"the sandbox could not be built: {stop}"]
    finally:
        shutil.rmtree(top, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("WORKTREE.STATE FAILED" if bad else "WORKTREE.STATE OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    parser = argparse.ArgumentParser(description="One line of this checkout's git state.")
    parser.add_argument("--out", metavar="FILE", help="also print the last 160 bytes of FILE")
    parser.add_argument("--proc", metavar="PATTERN", help="also say whether a process with PATTERN in its command line runs")
    parser.add_argument("--selftest", action="store_true", help="prove this script on a sandbox repo")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    line = facts()
    if line is None:
        print("NOT A GIT REPO")
        return 2
    print(line)
    if args.out:
        print(tail(Path(args.out)).rstrip("\n"))
    if args.proc:
        print(proc_state(args.proc))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
