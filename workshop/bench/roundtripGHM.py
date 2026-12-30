"""roundtripGHM - does every stack go on, live, and come off again? No tokens, about 40 seconds.

    python -B workshop/bench/roundtripGHM.py [<stack>...] [--jobs 4]     exit 1 when one does not
    python -B workshop/bench/roundtripGHM.py --selftest

Each stack is applied to a new git repo of its own (one Python file and a README; its own HOME and GHM_DATA), the doctor
looks at it, and `ghm uninstall --yes` takes it out. Told: a stack that stops, a fault the doctor names in a workspace
that is a minute old, and what uninstall leaves behind (`git status --ignored`, and git's own hooks). A program that is
not on this PC (rtk, graphify) is no fault of a stack: what waits for one is not told.

Why: STACKS.md proves that the pieces of a stack hold together, and nothing asked what a person sees first. On
2026-12-26 the doctor called 13 of the 55 stacks not alive right after they were applied (it looked for files their
installers never copy there), and 10 left settings or git hooks after uninstall: with `safe`, a guard that still
refused every push to main.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STACKS = ROOT / "loadout" / "stacks"
WAIT = 300           # seconds one ghm command may take
MINE = {"lab": "a glossary of the owner's own (| term | meaning |), which a new repo has not got"}      # stops by design, told once


def ghm(box: Path, *words: str) -> subprocess.CompletedProcess:
    env = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "CLAUDE"))}
    env |= {"GHM_HOME": str(ROOT), "GHM_DATA": str(box / "data"), "HOME": str(box / "home"), "USERPROFILE": str(box / "home")}
    return subprocess.run([sys.executable, "-B", str(ROOT / "loadout" / "ghmGHM.py"), *words], cwd=box / "repo", env=env, text=True,
                          capture_output=True, encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=WAIT)


def git(repo: Path, *words: str) -> str:
    """git for the throwaway repo, leaning on nothing of this machine's: under the bench's hostile machine (signed commits
    with the signer gone, its own failing hooks, a template that plants one) the first commit failed, so a.py and README.md
    read as left behind by uninstall, and the doctor judged the machine's hooks folder, not the repo's (2026-12-30)."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *words], cwd=repo, capture_output=True, text=True,
                          env=env, stdin=subprocess.DEVNULL, timeout=WAIT).stdout


def own_hooks(repo: Path) -> set:
    return {path.name for path in (repo / ".git" / "hooks").glob("*") if path.suffix != ".sample"}


def judge(applied: tuple, doctor: str, left: list) -> list:
    """What is wrong with one stack, a line each. `applied` is the exit code and the last thing apply said."""
    code, said = applied
    if code:
        return [f"stops: {said}"]
    waits = "for a program" in said
    out = [f"the doctor: {line.strip()}" for line in doctor.splitlines() if line.startswith("    ")
           and not re.match(r"\s+(resting|kept|set|tool)\s", line) and not (waits and re.match(r"\s+missing\s", line))]
    return out + [f"uninstall leaves {name}" for name in left]


def tried(stack: str) -> list:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        box = Path(tmp)
        repo = box / "repo"
        repo.mkdir(), (box / "home").mkdir()
        git(repo, "init", "-q")
        (repo / "a.py").write_text("x = 1\n", encoding="utf-8")
        (repo / "README.md").write_text("# A new repo\n", encoding="utf-8")
        git(repo, "add", "-A"), git(repo, "commit", "-qm", "x")
        before = own_hooks(repo)
        done = ghm(box, "apply", ".", stack)
        said = [line for line in (done.stdout + done.stderr).splitlines() if line.startswith(("REFUSED", "STOPPED", "STACK OK", "MISSING"))]
        doctor = ghm(box, "doctor").stdout
        ghm(box, "uninstall", ".", "--yes")
        left = [line[3:] for line in git(repo, "status", "--porcelain", "--ignored").splitlines()]
        left += sorted(f".git/hooks/{name}" for name in own_hooks(repo) - before)
        return judge((done.returncode, next((line for line in said if done.returncode or line.startswith("STACK OK")), "nothing")), doctor, left)


def selftest() -> int:
    bad = []
    bad += ["a stack that stopped passed"] * (judge((1, "REFUSED: x"), "", []) != ["stops: REFUSED: x"])
    sick = "ws: 2 faults\n    missing     a.py (kits/a)\n    tool        graphify is not installed\n    resting     3 hooks\n    set         in the settings\n"
    bad += ["a missing file was passed, or a missing program was told"] * (judge((0, "STACK OK a"), sick, []) != ["the doctor: missing     a.py (kits/a)"])
    bad += ["a piece that waits for its program was called missing"] * bool(judge((0, "STACK OK a, less 1 piece that waits for a program"), sick, []))
    bad += ["what uninstall left was not told"] * (judge((0, "STACK OK a"), "", [".claude/"]) != ["uninstall leaves .claude/"])
    bad += [f"one real stack: {line}" for line in tried("safe")]
    print("\n".join(bad) or "roundtripGHM selftest OK")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stacks", nargs="*")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    every = sorted(path.stem for path in STACKS.glob("*.txt"))
    unknown = [name for name in a.stacks if name not in every]
    if unknown:
        print(f"REFUSED: no stack {', '.join(unknown)}. The stacks: {', '.join(every)}")
        return 2
    names, bad, waiting = a.stacks or every, 0, 0
    with ThreadPoolExecutor(max(1, a.jobs)) as pool:
        for name, told in zip(names, pool.map(tried, names)):
            if told and name in MINE and told[0].startswith("stops:"):
                print(f"{name}: waits for {MINE[name]}", flush=True)
                waiting += 1
                continue
            bad += bool(told)
            print("".join(f"{name}: {line}\n" for line in told), end="", flush=True)
    print(f"ROUNDTRIP {'FAILED' if bad else 'OK'}: {len(names) - bad - waiting} of {len(names)} stacks go on, live and come off"
          + (f"; {waiting} waits for something of yours" if waiting else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.exit(main())
