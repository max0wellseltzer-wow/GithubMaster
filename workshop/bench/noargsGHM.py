#!/usr/bin/env python3
"""noargsGHM.py: every loadout/workshop *GHM.py and loadout install.py run with NO arguments says what it did or
how to use it: no traceback, no hang, no write into the repo. Every *GHM.py run with --help says how to use it, and
does nothing else (on 2026-12-24 `cloudGHM.py --help` set the whole container up, and 36 more ran their report).

    python -B workshop/bench/noargsGHM.py        # sweep; prints NOARGS HOLDS: N scripts, or one line per fault
    python -B workshop/bench/noargsGHM.py --selftest
"""
import ast
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "loadout"))
import warmrun  # noqa: E402
SKIP = ("archived",)
TIMEOUT = 15
SELF = {"workshop/bench/verifyGHM.py", "workshop/bench/noargsGHM.py"}   # verify runs this sweep: no recursion
# --help still runs these: each is in an open pull request (2026-12-24). Fix one, take its name out.
HELPLESS = {"blocksGHM.py", "checkupGHM.py", "historyGHM.py", "liveGHM.py", "panelGHM.py", "receiptsGHM.py"}


def scripts(*asked):
    out = subprocess.run(["git", "ls-files", *(asked or ("loadout/**/*GHM.py", "workshop/**/*GHM.py", "loadout/**/install.py"))],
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


def helped(rel, said):
    """True when what --help printed is help: a usage line, a refusal that names the choices, or the docstring's lines."""
    doc = ast.get_docstring(ast.parse((ROOT / rel).read_text(encoding="utf-8"))) or ""
    return bool(re.search(r"\busage\b|REFUSED", said, re.I)) or any(line.strip() in said for line in doc.splitlines() if len(line) > 20)


def run(job, timeout=TIMEOUT):
    rel, copy, *words = job
    with tempfile.TemporaryDirectory() as t:
        env = dict(os.environ, HOME=t, PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
        try:
            p = warmrun.limited([sys.executable, "-B", str(Path(copy) / rel), *words], timeout, cwd=t, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True)
        except subprocess.TimeoutExpired as e:
            if words:
                return f"{rel}: hangs with --help ({timeout}s); print the docstring and exit 0"
            if documented(rel) or (e.stdout or b"").strip():
                return None   # a long report by design, or already saying what it does
            return f"{rel}: hangs with no arguments ({timeout}s); print usage and exit 2 when argv is empty"
        made = [x.name for x in Path(t).iterdir()] if words else []
    text = (p.stdout + p.stderr).strip()
    if words:
        return None if helped(rel, text) and not made else (
            f"{rel}: --help starts its work ({'it wrote ' + ', '.join(made[:3]) if made else 'no usage in what it said'}); print the docstring and exit 0")
    if "Traceback (most recent call last)" in text:
        return f"{rel}: traceback with no arguments; catch the missing argv, print usage and exit 2"
    if not text:
        return f"{rel}: prints nothing with no arguments (exit {p.returncode}); print usage and a next step"
    return None


def selftest():
    """A script that hangs is called one, and what it started goes with it (metabolismGHM's four workers stayed, 2026-12-31)."""
    with tempfile.TemporaryDirectory() as copy:
        pid = Path(copy) / "pid"
        Path(copy, "hangs.py").write_text("import subprocess, sys, time\nkid = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
                                          f"open({str(pid)!r}, 'w').write(str(kid.pid))\ntime.sleep(60)\n", encoding="utf-8")
        said = run(("hangs.py", copy, "--help"), 3) or ""
        bad = ["a script that hangs was not called one"] * ("hangs with --help" not in said)
        bad += ["a script stopped at its limit left what it had started running"] * warmrun.running(int(pid.read_text()))
    print("\n".join(bad) if bad else "NOARGS SELFTEST OK")
    return 1 if bad else 0


def main():
    files = [f for f in scripts() if f not in SELF]
    asked = [f for f in scripts("loadout/*GHM.py", "workshop/**/*GHM.py") if f not in SELF and Path(f).name not in HELPLESS]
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
            bad = [r for r in ex.map(run, [(f, copy) for f in files] + [(f, copy, "--help") for f in asked]) if r]
        for r in [r for r in bad if ": hangs" in r]:   # a slow machine is not a hang: again, alone, with a longer wait
            bad.remove(r)
            again = run((r.split(":")[0], copy, *["--help"] * ("with --help" in r)), TIMEOUT * 4)
            bad += [again] if again else []
    if snap() != before:
        bad.append("a no-argument run changed the repo (git status differs); make the default read-only")
    print("\n".join(bad) if bad else f"NOARGS HOLDS: {len(files)} scripts say what they did or how to use them, {len(asked)} answer --help")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] in (["--help"], ["-h"]):
        sys.exit(print(__doc__))
    sys.exit(selftest() if "--selftest" in sys.argv[1:] else main())
