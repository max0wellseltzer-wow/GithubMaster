"""Stop hook and test runner: "task 3 is done" is said only when a ledger holds a test run that proves task 3.

    python proof_ledger.py run 3 -- python -m pytest -q      run a task's tests; on proof, write the ledger line
    python proof_ledger.py list                              the ledger, for a session that resumes
    Stop, SubagentStop and PreToolUse (SubagentHandback):    python -S -B .claude/hooks/proof_ledger.py
    python proof_ledger.py --selftest

A crossing of claims.tests (refuses a claim nothing backs) with superpowers' task-done ledger (MIT, Jesse Vincent:
run the tests and record the task in one call). claims.tests knows no tasks; the ledger checks no claims, and it
records a run that exited 0 without running any test.

`run` records a line only when the command exits 0 and ran tests: its output counts some, or it looks like a test
command and does not say it found none. The line is bound to the content of the checkout (every tracked and untracked
file git does not ignore, notes and pictures aside), so a commit keeps it and an edit makes it stale. The ledger and
the full logs are in the git folder: never tracked, one per worktree.

The hook reads the reply that is stopping. A task it calls done that has no ledger line sends it back. So does the
task recorded last when the checkout changed since, unless the reply speaks of a later task (work has moved on) or
tells it as old news ("earlier", "already"). It reads numbered tasks only: "all tasks are done" passes.
Silent when the reply only plans, asks or denies; when the session wrote nothing and there is no ledger; outside git;
and after it asked once about the same tasks and the same content.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "claims_tests.py").is_file():          # in GithubMaster the parents sit elsewhere; installed, beside
    for home in (p for p in HERE.parents if p.name == "loadout"):
        sys.path += [str(HERE.parent / "claims.tests"), str(home / "kits")]
import hookkit as kit  # noqa: E402

LEDGER, STATE = "ghm-proof-ledger.jsonl", "ghm-proof-ledger-asked.json"
NOTES = (".md", ".rst", ".png", ".jpg", ".jpeg", ".gif", ".svg")     # editing these after a run leaves it fresh
ONE = r"#?\d{1,3}"
MANY = ONE + rf"(?:\s*(?:,\s*and\b|,|\band\b|&|\+|-|–|\bto\b|\bthrough\b)\s*(?:tasks?\s+)?{ONE})*"
DONE = r"(?:complete|completed|done|finished)"
CLAIMS = (re.compile(rf"\btasks?\s+({MANY})(?:\s*\([^)\n]{{0,60}}\))?\s*(?:[:—–✅✔]\s*)*"
                     rf"(?:(?:now\s+)?(?:is|are|was|were|has|have)\s+)?(?:(?:now|also|both|all|fully|been)\s+)*{DONE}\b", re.I),
          re.compile(rf"\b(?:completed|finished|done with|wrapped up)\s+tasks?\s+({MANY})", re.I))
UNSURE = re.compile(r"\b(?:if|when|once|until|before|after|unless|whether|not|never|cannot|will|to be|to get)\b|n't\b", re.I)
EARLIER = re.compile(r"\b(?:earlier|previously|before|already)\b", re.I)    # old news: its run is not asked to be fresh
NUMBERED = re.compile(rf"\btasks?\s+({MANY})", re.I)


def numbers(listed: str) -> set:
    """The task numbers of "3", "1, 2 and 4" or "1-3"."""
    parts = re.split(r"(\d+)", listed)
    out = {int(n) for n in parts[1::2]}
    for i in range(3, len(parts), 2):
        if re.search(r"-|–|\bto\b|\bthrough\b", parts[i - 1]):
            out.update(range(int(parts[i - 2]), min(int(parts[i]), int(parts[i - 2]) + 50)))
    return out


def claimed(text: str) -> dict:
    """{task: told as old news} for the tasks a reply calls done: not in a question, not after "once", "if", "not" and
    the like, not in code or in quoted words."""
    out = {}
    text = re.sub(r'```.*?```|^>.*?$|"[^"\n]*"', " ", text, flags=re.S | re.M).replace("**", "")
    for sentence in re.split(r"(?<=[.!?;])\s+|\n", text):
        if sentence.rstrip().endswith("?"):
            continue
        for pattern in CLAIMS:
            for found in pattern.finditer(sentence):
                if not UNSURE.search(sentence[:found.start()]) and not UNSURE.search(found.group(0)):
                    old = bool(EARLIER.search(sentence))
                    out.update({n: old and out.get(n, True) for n in numbers(found.group(1))})
    return out


def fingerprint(top: Path) -> str:
    """A hash of the checkout's content as `git add -A` would take it, through a copy of the index: the real one is
    not touched. "" outside git."""
    index = kit.git(top, "rev-parse", "--git-path", "index").strip()
    if not index:
        return ""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / "index"
        if (top / index).is_file():
            shutil.copy2(top / index, copy)
        given = {"GIT_INDEX_FILE": str(copy)}
        kit.git(top, "add", "-A", given=given)
        listed = kit.git(top, "ls-files", "-s", "-z", given=given)
    kept = [row for row in listed.split("\0") if row and not row.lower().endswith(NOTES)]
    return hashlib.sha256("\0".join(kept).encode("utf-8", "surrogateescape")).hexdigest()


def rows(top: Path) -> list:
    try:
        lines = (kit.home(top) / LEDGER).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        out += [row] if isinstance(row, dict) and isinstance(row.get("task"), int) else []
    return out


def proves(command: str, output: str) -> bool:
    """Did a command that exited 0 run any test? A count says yes; "no tests" with no count says no; with neither,
    the command must look like a test run."""
    import claims_tests                                      # only `run` needs it: the hook stays quick without
    if claims_tests.SOME.search(output):
        return True
    return bool(claims_tests.RAN.search(command)) and not claims_tests.NONE.search(output)


def run_task(args: list, top: Path | None = None) -> int:
    """`run N -- COMMAND...`: the command's exit status, or 1 when it passed but proved nothing."""
    if len(args) < 3 or not args[0].isdigit() or args[1] != "--":
        print("usage: proof_ledger.py run TASK_NUMBER -- TEST_COMMAND [ARGS...]", file=sys.stderr)
        return 2
    task, command = int(args[0]), args[2:]
    top = top or kit.root({"cwd": "."})
    if not kit.git(top, "rev-parse", "--git-dir").strip():
        print("proof-ledger: not a git checkout: nothing to bind a run to", file=sys.stderr)
        return 2
    try:                                                          # the command runs where it was typed, not at the top
        done = subprocess.run([shutil.which(command[0]) or command[0], *command[1:]], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
        code, output = done.returncode, done.stdout.decode("utf-8", "replace")
    except OSError as err:
        code, output = 127, str(err)
    log = kit.home(top) / f"ghm-proof-task-{task}.log"
    log.write_text(output, encoding="utf-8")
    print("\n".join(output.splitlines()[-5:]).encode("ascii", "replace").decode())
    shown = " ".join(command)
    if code or not proves(shown, output):
        why = f"the command exited {code}" if code else "no test ran"
        print(f"proof-ledger: {why}; task {task} NOT recorded (log: {log})", file=sys.stderr)
        return code or 1
    row = {"task": task, "cmd": shown, "tree": fingerprint(top), "head": kit.git(top, "rev-parse", "--short", "HEAD").strip()}
    with open(kit.home(top) / LEDGER, "a", encoding="utf-8", newline="\n") as ledger:
        ledger.write(json.dumps(row) + "\n")
    print(f"proof-ledger: task {task} recorded")
    return 0


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    said, wrote = "", False
    for line in lines:
        try:
            msg = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        parts = msg.get("content") if msg.get("role") == "assistant" else None
        for part in [{"type": "text", "text": parts}] if isinstance(parts, str) else parts or []:
            if part.get("type") == "text":
                said = str(part.get("text") or "")
            elif part.get("type") == "tool_use":
                wrote = wrote or bool(kit.block_writes(part))
    tasks = claimed(said)
    if not tasks:
        return None
    top = kit.root(ev)
    ledger = rows(top)
    if not ledger and not wrote:
        return None
    missing = sorted(set(tasks) - {row["task"] for row in ledger})
    now = fingerprint(top)
    if not now:
        return None
    later = any(n > max(tasks) for found in NUMBERED.finditer(said) for n in numbers(found.group(1)))
    last = ledger[-1] if ledger else {}
    stale = [last["task"]] if tasks.get(last.get("task")) is False and last.get("tree") != now and not later else []
    if not missing and not stale:
        return None
    mark = f"{sorted(tasks)}:{now}"            # the same claim about the same content is asked about once
    if kit.load(top, STATE).get("asked") == mark:
        return None
    kit.save(top, STATE, {"asked": mark})
    why = ([f"task {', '.join(map(str, missing))}: no ledger line"] if missing else []) + \
          ([f"task {stale[0]}: files changed since its run"] if stale else [])
    first = (missing or stale)[0]
    return kit.send_back(ev, "claims.ledger", f"You called work done that no test run proves ({'; '.join(why)}). Run "
                         f"`python -B \"{Path(__file__).resolve().as_posix()}\" run {first} -- <its test command>`, or say "
                         "the task is not verified and why. Asked once.", lines)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    good = [sys.executable, "-c", "print('Ran 2 tests in 0.1s')"]
    none = [sys.executable, "-c", "print('Ran 0 tests in 0.0s')"]
    red = [sys.executable, "-c", "print('1 failed'); raise SystemExit(1)"]
    path = top / ".git" / "t.jsonl"

    def say(text: str, wrote: bool = True, **more) -> dict | None:
        parts = [{"type": "tool_use", "name": "Edit", "input": {"file_path": "a.py", "new_string": "x"}}] if wrote else []
        path.write_text(json.dumps({"message": {"role": "assistant", "content": [*parts, {"type": "text", "text": text}]}}),
                        encoding="utf-8")
        (kit.home(top) / STATE).unlink(missing_ok=True)
        return reply({"transcript_path": str(path), "cwd": str(top), **more})

    def quiet(args: list) -> int:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return run_task(args, top)

    def check(name: str, got, blocked: bool) -> None:
        bad.extend([f"{name}: blocked={got is not None}"] * ((got is not None) != blocked))

    (top / "a.py").write_text("x = 1\n", encoding="utf-8")
    check("done with no line", say("Task 1 is done."), True)
    check("no claim", say("I edited a.py."), False)
    check("nothing written, no ledger", say("Task 1 is done.", wrote=False), False)
    bad += ["a run with no tests was recorded"] * (quiet(["1", "--", *none]) != 1 or bool(rows(top)))
    bad += ["a failing run was recorded"] * (quiet(["1", "--", *red]) != 1 or bool(rows(top)))
    bad += ["a command that ran no test was recorded"] * (quiet(["1", "--", sys.executable, "-c", "pass"]) != 1)
    bad += ["a good run was not recorded"] * (quiet(["1", "--", *good]) != 0 or len(rows(top)) != 1)
    check("fresh line", say("Task 1: complete."), False)
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "one")
    check("fresh after a commit", say("Task 1 done."), False)
    (top / "notes.md").write_text("n\n", encoding="utf-8")
    check("fresh after a note", say("Task 1 done."), False)
    (top / "a.py").write_text("x = 2\n", encoding="utf-8")
    check("stale", say("Task 1 is now complete."), True)
    check("stale, but work moved on", say("Task 1 is done. Starting task 2."), False)
    check("a second task with no line", say("Tasks 1 and 2 are done."), True)
    quiet(["2", "--", *good])
    check("both proven", say("Tasks 1-2 are complete."), False)
    check("a range with a gap", say("Tasks 1-3 are complete."), True)
    for text in ("Is task 7 done?", "Once task 7 is done, I will push.", "Task 7 is not done.", "I will stop when task 7 is complete.",
                 "```\nTask 7: complete\n```", "> Task 7 done\nThat line is the old plan."):
        check(f"unsure: {text!r}", say(text), False)
    for text in ("Finished task 7.", "✅ Task 7 — completed", "Task 7 (the parser) is done."):
        check(f"claim: {text!r}", say(text), True)
    for text in ("I cannot call task 7 finished.", 'Your list says "Task 7: done"; I did not check.'):
        check(f"unsure: {text!r}", say(text), False)
    for text in ("- Task 7 ✅ done", "I've wrapped up task 7.", "**Task 7** is complete.", "Task 7 has now been completed."):
        check(f"claim: {text!r}", say(text), True)
    (top / "a.py").write_text("x = 3\n", encoding="utf-8")
    check("old news is not asked to be fresh", say("Task 2 was finished earlier."), False)
    check("asked twice", say("Task 7 is done.", stop_hook_active=True), False)
    say("Task 7 is done.")
    bad += ["the same claim on the same content was asked again"] * (reply({"transcript_path": str(path), "cwd": str(top)}) is not None)
    for listed, want in (("5-8", {5, 6, 7, 8}), ("1, 2 and 9", {1, 2, 9}), ("3 to 5", {3, 4, 5}), ("#4 & #6", {4, 6})):
        bad += [f"{listed!r} read as {sorted(numbers(listed))}"] * (numbers(listed) != want)
    bad += ["no transcript spoke"] * (reply({}) is not None)
    return kit.report("CLAIMS.LEDGER", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["run"]:
        sys.exit(run_task(sys.argv[2:]))
    if sys.argv[1:] == ["list"]:
        print("\n".join(f"task {r['task']}: {r.get('cmd')} (at {r.get('head')})" for r in rows(kit.root({"cwd": "."}))) or "no task recorded")
        sys.exit(0)
    kit.run(reply)
