"""A shell command run while a program it calls fails: sees what `run` sees, and whether the failure was reached.

    failing: git:fetch ; python .claude/bin/ship.py sync
    failing: git:fetch gh ; python .claude/bin/preflight.py "some task"     more than one: each named call fails
    failing: uv:update-shell uv=0 ghm=0 ; sh install/install.sh             =0: answered with success, never run

Before the first `;` come the planted calls, each NAME or NAME:WORD, with =CODE when the exit is not to be 128. A
stand-in for NAME is put first on PATH for the command. A call of NAME with WORD among its arguments (any call of
NAME when no WORD is given) never reaches the real program: it prints one `fatal:` line on stderr and exits 128, or
exits CODE. `=0` answers success and prints nothing, for a call that must not really happen in the copy (an install,
a push). The first planted call that matches wins. Every other call goes to the real program.
After the `;` comes the command, run by the `run` probe as it is ({ghm}, LAB_TIMEOUT), with HOME and USERPROFILE set
to an empty throwaway folder and git's author set to `lab`: a command that installs or signs in touches nothing of
the machine's own.

Sees what `run` sees, and:
    reached   how many calls met a planted failure
    said      `reached` when every planted failure was met at least once, else `not reached`   (want: is reached)
    out       ends with one line for each planted call: `stand-in git:fetch: reached (1 call)`, or `never called`
A line that is not reached proves nothing, since the command never made that call: want `is reached` on every line.

Why (2026-12-26): a planted failed fetch showed ship.py sync saying "up to date", preflight saying NEW and already.py
saying CLEAR, each with exit 0. A tool's own selftest pins its repair; this asks the same of any command, in any copy.
The stand-in is Forge's (forge/liar.py: SHIM, write_shims, parse_fault as planted_fault, FATAL), copied here so that a trial line
runs in a fresh clone with no Forge beside it. Changed from Forge's: every planted call fails (Forge fails one at a
time against a baseline run), the plan is a file beside the stand-in, and =CODE.
What it cannot see: a failure the command tells only to a file or a log, a call made by a program that resets PATH,
and a call made through a library (an HTTP request from Python is not a `curl`).
Not on Windows: a program started without a shell is looked up there as NAME.exe, so a stand-in script is not found
and the real program runs (CI, PR 193; the note in loadout/weeklyGHM.py's selftest). The probe then says it did not
run, as an error on the line, and never starts the command: with the real git under it, a command that pushes would.
"""
from __future__ import annotations

import importlib.util
import json
import os
import shlex
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
FATAL = "fatal: unable to access remote: the requested URL returned error: 403 (lab failing: planted failure)"

# The stand-in. It is one file run by this Python; its plan is plan.json in its own folder.
SHIM = r'''
import json, os, subprocess, sys
name, args = sys.argv[1], sys.argv[2:]
here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "plan.json"), encoding="utf-8") as f:
    plan = json.load(f)
def hits(spec):
    n, _, w = spec.partition(":")
    return n == name and (not w or w in args)
for spec, code in plan["faults"]:
    if hits(spec):
        with open(os.path.join(here, "calls.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"spec": spec, "argv": [name] + args, "exit": code}) + "\n")
        if code:
            sys.stderr.write(plan["fatal"] + "\n")
        sys.exit(code)
real = plan["real"].get(name)
if not real:
    sys.stderr.write(name + ": not found (lab failing stand-in)\n")
    sys.exit(127)
sys.exit(subprocess.run([real] + args).returncode)
'''


class NotRun(RuntimeError):
    """The probe cannot run here. The lab shows it as the line's error, and the lines after it still run."""


def planted_fault(spec: str) -> tuple[str, int]:
    """(`NAME` or `NAME:WORD`, the exit code it answers with) from NAME[:WORD][=CODE]."""
    call, mark, code = spec.rpartition("=")
    if not (mark and code.isdigit()):
        call, code = spec, "128"
    name = call.partition(":")[0]
    if not name or any(c in name for c in "/\\ "):
        raise ValueError(f"failing: {spec!r}: give NAME or NAME:WORD, with =CODE if not 128 (git:push, uv:install=0)")
    return call, int(code)


def write_shims(shim_dir: Path, names: list[str]) -> None:
    shim_dir.mkdir(parents=True, exist_ok=True)
    script = shim_dir / "_failing_shim.py"
    script.write_text(SHIM, encoding="utf-8")
    for name in names:
        p = shim_dir / name
        p.write_text(f'#!/bin/sh\nexec "{sys.executable}" -S "{script}" {name} "$@"\n', encoding="utf-8")
        p.chmod(0o755)


def run(subject: Path, text: str) -> dict:
    planted, mark, command = text.partition(";")
    faults = [planted_fault(spec) for spec in planted.split()]
    if not mark or not command.strip() or not any(code for _, code in faults):
        raise ValueError("failing: needs `NAME[:WORD] ... ; command` with a call planted to fail, "
                         "for example `failing: git:fetch ; python tool.py`")
    if WINDOWS:
        raise NotRun("failing: not run on Windows: a stand-in on PATH is not found there by a program started "
                     "without a shell, so the real one would run. Run this line on Linux or macOS")
    loaded = importlib.util.spec_from_file_location("lab_run_for_failing", HERE / "run.py")
    runner = importlib.util.module_from_spec(loaded)
    loaded.loader.exec_module(runner)
    base = Path(tempfile.mkdtemp(prefix="lab-failing-"))
    try:
        shims, home = base / "bin", base / "home"
        home.mkdir()
        names = sorted({call.partition(":")[0] for call, _ in faults})
        write_shims(shims, names)
        dead = [name for name in names if shutil.which(name, path=str(shims)) is None]
        if dead:        # a temp folder mounted noexec: the shell would pass the stand-in by and run the real program
            raise NotRun(f"failing: not run: the stand-in for {', '.join(dead)} cannot be run from {shims.parent.parent} "
                         "(a temp folder that runs no programs?). Set TMPDIR to a folder that does")
        (shims / "plan.json").write_text(json.dumps(
            {"faults": faults, "real": {name: shutil.which(name) for name in names}, "fatal": FATAL}), encoding="utf-8")
        env = {"PATH": f'{shlex.quote(str(shims))}:"$PATH"', "HOME": shlex.quote(str(home)),
               "USERPROFILE": shlex.quote(str(home)), "GIT_AUTHOR_NAME": "lab", "GIT_AUTHOR_EMAIL": "lab@localhost",
               "GIT_COMMITTER_NAME": "lab", "GIT_COMMITTER_EMAIL": "lab@localhost"}
        # exported in the command's own shell, not in the lab's: run()'s look at the files before and after uses git
        # too, and must not count as a call of the command
        seen = runner.run(subject, "export " + " ".join(f"{key}={value}" for key, value in env.items()) + "\n" + command.strip())
        log = shims / "calls.jsonl"
        calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    finally:
        shutil.rmtree(base, ignore_errors=True)
    lines, met = [], []
    for call, code in faults:
        count = sum(1 for c in calls if c["spec"] == call)
        plural = "call" if count == 1 else "calls"
        if code:
            met.append(count)
            lines.append(f"stand-in {call}: reached ({count} {plural})" if count else f"stand-in {call}: never called")
        else:
            lines.append(f"stand-in {call}: answered {count} {plural} with exit 0")
    seen["reached"] = sum(met)
    seen["said"] = "reached" if all(met) else "not reached"
    seen["out"] = seen["out"] + "\n" * (not seen["out"].endswith("\n") and bool(seen["out"])) + "\n".join(lines) + "\n"
    return seen
