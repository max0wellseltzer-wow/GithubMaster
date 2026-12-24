#!/usr/bin/env python3
"""noargsGHM.py: every loadout/workshop *GHM.py and loadout install.py run with NO arguments says what it did or
how to use it: no traceback, no hang, no write into the repo.

    python -B workshop/bench/noargsGHM.py        # sweep; prints NOARGS HOLDS: N scripts, or one line per fault
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKIP = ("archived",)
TIMEOUT = 15
SELF = {"workshop/bench/verifyGHM.py", "workshop/bench/noargsGHM.py"}   # verify runs this sweep: no recursion


def scripts():
    out = subprocess.run(["git", "ls-files", "loadout/**/*GHM.py", "workshop/**/*GHM.py", "loadout/**/install.py"],
                         cwd=ROOT, capture_output=True, text=True).stdout.split()
    return sorted(p for p in out if not any(s in p.split("/") for s in SKIP) and (ROOT / p).is_file())


def snap():
    r = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True).stdout
    return r


def documented(rel):
    """True when the docstring lists the bare command (a long report by design, not a hang)."""
    name = re.escape(Path(rel).name)
    return bool(re.search(rf"^\s*python\S*(?: -\w)* \S*{name}(?:\s+\[[^\]]*\])*\s*(#|\s{{2,}}\S|$)",
                          (ROOT / rel).read_text(errors="replace"), re.M))


def run(job, timeout=TIMEOUT):
    rel, copy = job
    with tempfile.TemporaryDirectory() as t:
        env = dict(os.environ, HOME=t, PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
        try:
            p = subprocess.run([sys.executable, "-B", str(Path(copy) / rel)], cwd=t, env=env, stdin=subprocess.DEVNULL,
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired as e:
            if documented(rel) or (e.stdout or b"").strip():
                return None   # a long report by design, or already saying what it does
            return f"{rel}: hangs with no arguments ({timeout}s); print usage and exit 2 when argv is empty"
    text = (p.stdout + p.stderr).strip()
    if "Traceback (most recent call last)" in text:
        return f"{rel}: traceback with no arguments; catch the missing argv, print usage and exit 2"
    if not text:
        return f"{rel}: prints nothing with no arguments (exit {p.returncode}); print usage and a next step"
    return None


def main():
    files = [f for f in scripts() if f not in SELF]
    before = snap()
    with tempfile.TemporaryDirectory() as copy:   # scripts find the repo from __file__: give them a throwaway one
        subprocess.run(["git", "clone", "-q", "--local", "--no-hardlinks", str(ROOT), copy], check=True, capture_output=True)
        ls = lambda *a: subprocess.run(["git", "ls-files", "-z", *a], cwd=ROOT, capture_output=True, text=True).stdout.split("\0")  # noqa: E731
        dirty = ls("-m", "-o", "--exclude-standard") + ls("-o", "-i", "--exclude-standard", "--", "workshop/maps")  # + generated maps
        for f in filter(None, dirty):   # this working tree, not just its last commit
            if (ROOT / f).is_file():
                (Path(copy) / f).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / f, Path(copy) / f)
        with ThreadPoolExecutor(16) as ex:
            bad = [r for r in ex.map(run, [(f, copy) for f in files]) if r]
        for r in [r for r in bad if ": hangs" in r]:   # a slow machine is not a hang: again, alone, with a longer wait
            bad.remove(r)
            again = run((r.split(":")[0], copy), TIMEOUT * 4)
            bad += [again] if again else []
    if snap() != before:
        bad.append("a no-argument run changed the repo (git status differs); make the default read-only")
    print("\n".join(bad) if bad else f"NOARGS HOLDS: {len(files)} scripts say what they did or how to use them")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
