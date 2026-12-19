"""bisectGHM - the commit that brought a workspace fault in, found by itself: `ghm bisect <ws>`.

    ghm bisect <ws>                       the doctor's first fault today: the commit of <ws> that brought it in
    ghm bisect <ws> --fault "<words>"     the fault whose doctor line holds these words
    ghm bisect <ws> --check "<command>"   any command, run at the workspace's root: the first commit it fails at
    ghm bisect --selftest

A workspace "worked last week": nobody knows which commit of its own stopped that. The doctor knows what is wrong
today, git knows every past state, and the bisect.gallop kit (first_bad.py) finds the first commit where a command
fails in a throwaway worktree, about 2 log2(n) runs and nothing in the folder touched. This joins the three: the
command is "the doctor, run on that commit, does not print this fault line". Then compareGHM is asked what changed
for a session between the last good commit and the first bad one, so the answer is the commit and what it changed
in hooks, permissions, settings, skills and start text, not only its file list.

The doctor run is today's GithubMaster judging an older workspace: a fault that is "your copy is older than mine"
is true of every old commit, and the answer for it is FAILS IN EVERY COMMIT. Read-only: the worktree is temporary.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "kits" / "test" / "bisect" / "bisect.gallop"), str(HERE)]
import first_bad  # noqa: E402
import compareGHM  # noqa: E402

DOCTOR = HERE / "doctorGHM.py"
FAULT = re.compile(r"^\s{2,}(\S+)\s+(.+)$")
FILEISH = re.compile(r"[\w.\-]+\.(?:py|json|md|txt|sh|ps1|js|toml|yaml|yml)\b")


def faults(folder: Path) -> list[str]:
    """The doctor's fault lines for <folder>, as it prints them."""
    done = subprocess.run([sys.executable, "-B", str(DOCTOR), str(folder)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=600)
    return [line.strip() for line in done.stdout.splitlines() if FAULT.match(line) and not line.strip().startswith(("ALIVE", "NOT ALIVE"))]


def fault_words(fault: str) -> list[str]:
    """What names a fault in any commit: its kind and the first file it names (a path differs per worktree)."""
    kind = fault[:12].strip() or fault.split()[0]        # the doctor pads its kind ("no limit") to 12
    named = FILEISH.findall(fault)
    return [kind] + named[:1]


def checker(words: list[str], folder: Path) -> str:
    """A shell command that passes when the doctor prints no line holding every one of <words>."""
    script = folder / "no_such_fault.py"
    script.write_text(
        "import subprocess, sys\n"
        f"out = subprocess.run([sys.executable, '-B', {str(DOCTOR)!r}, '.'], capture_output=True, text=True,"
        " encoding='utf-8', errors='replace').stdout\n"
        f"words = {words!r}\n"
        "hit = [l for l in out.splitlines() if all(w in l for w in words)]\n"
        "print('\\n'.join(hit) or 'fault absent')\n"
        "sys.exit(1 if hit else 0)\n", encoding="utf-8")
    return f'"{sys.executable}" -B "{script}"'


def explain(repo: Path, lines: list[str]) -> list[str]:
    """After FIRST BAD: what changed for a session between the last good and the first bad commit."""
    bad = lines[0].split()[2] if lines[0].startswith("FIRST BAD") else ""
    good = lines[1].split()[2] if len(lines) > 1 and lines[1].startswith("last good") else ""
    if not (bad and good):
        return []
    with tempfile.TemporaryDirectory(prefix="ghm-bisect-") as tmp:
        a, b = (compareGHM.at_rev(repo, rev, Path(tmp, rev)) for rev in (good, bad))
        rows = compareGHM.diff(compareGHM.read(a), compareGHM.read(b))
    if not rows:
        return ["what it changed for a session: nothing a session is handed (the break is in code a hook runs)"]
    return ["what it changed for a session:"] + [line for line in
                                                compareGHM.render(f"{repo.name}@{good}", f"{repo.name}@{bad}", rows, False).splitlines()[2:]]


def bisect(repo: Path, fault: str = "", check: str = "", timeout: int = 600) -> tuple[int, list[str]]:
    with tempfile.TemporaryDirectory(prefix="ghm-bisect-") as tmp:
        if not check:
            found = faults(repo)
            if not found:
                return 0, ["ALIVE: the doctor finds no fault here, so there is nothing to bisect (--check runs any command)"]
            pick = [f for f in found if fault.lower() in f.lower()] if fault else found
            if not pick:
                return 2, [f"REFUSED: no doctor fault holds {fault!r}; today's faults:"] + ["  " + f for f in found[:10]]
            words = fault_words(pick[0])
            head = [f"fault: {pick[0][:160]}", f"looking for the first commit whose doctor line holds: {' + '.join(words)}"]
            check = checker(words, Path(tmp))
        else:
            head = [f"command: {check}"]
        lines = first_bad.find(repo, check, timeout)
        tail = explain(repo, lines)
    return (0 if lines[0].startswith("FIRST BAD") else 1), head + lines + tail


def selftest() -> int:
    bad = []
    assert fault_words("differs     trim_pointer.py is not the copy (kits/x/trim_pointer.py)") == ["differs", "trim_pointer.py"]
    assert fault_words("no limit    3 hooks have no time limit") == ["no limit"]
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp, "ws")
        repo.mkdir()
        for args in (["init", "-q", "--template="], ["config", "user.email", "t@t"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"], ["config", "core.hooksPath", "/dev/null"]):
            compareGHM.git(repo, *args)
        for turn in range(1, 7):
            (repo / "CLAUDE.md").write_text(f"turn {turn}\n")
            if turn == 4:
                (repo / ".claude").mkdir()
                (repo / ".claude" / "settings.json").write_text('{"model": "haiku"}')
            compareGHM.git(repo, "add", ".")
            compareGHM.git(repo, "commit", "-qm", f"change {turn}")
        check = f'"{sys.executable}" -c "import pathlib, sys; sys.exit(pathlib.Path(\'.claude/settings.json\').exists())"'
        code, lines = bisect(repo, check=check)
        text = "\n".join(lines)
        bad += [f"the breaking commit was not found: {text[:300]}"] * (code != 0 or "change 4" not in lines[1])
        bad += [f"what the commit changed for a session was not said: {text[-300:]}"] * ('model="haiku"' not in text)
    for item in bad:
        print("  " + item)
    print("bisectGHM selftest FAILED" if bad else "bisectGHM selftest OK")
    return 1 if bad else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ghm bisect", description="the commit of a workspace that brought a fault in")
    ap.add_argument("ws", nargs="?", default=".")
    ap.add_argument("--fault", default="", help="words of the doctor fault line to trace (default: the first fault)")
    ap.add_argument("--check", default="", help="any command instead of the doctor: the first commit it fails at")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--selftest", action="store_true")
    o = ap.parse_args(argv)
    if o.selftest:
        return selftest()
    repo = Path(o.ws).resolve()
    if not repo.is_dir():
        print(f"REFUSED: {repo.as_posix()} is not a folder")
        return 2
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    code, lines = bisect(repo, o.fault, o.check, o.timeout)
    print("\n".join(lines))
    return code


if __name__ == "__main__":
    sys.exit(main())
