"""red-lock's engine: a bug's check is seen red, locked, and may not be touched until the fix turns it green.

    case     gate: CASE.json {"command", "files": [the check's own files], "shows": a piece of the symptom, "suite"} fails twice the
             same way, for the bug and not for a typo in the check; then the check's files are frozen
    green    the locked check passes twice, the repo's own suite is no worse, and every hunk of the fix is needed: each is
             taken out alone in a copy, and one whose absence nothing notices is a passenger (WAIVE.json {"file:line": why}).
             The fix is what changed since the check was locked: an earlier edit, a test and the runner's own files are not it.
             The suite's own files changed too: then the suite as it was when the check was locked must be no worse either
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
from pathlib import Path

from workkit import Bench, Job, beside, broken, copy_of, done, known_files, git, main, reason, sh, shape, tail

NOT_THE_BUG = re.compile(r"(SyntaxError|IndentationError|command not found|not recognized as|No such file or directory|"
                         r"can't open file|No module named|unrecognized arguments)")
MOST = 25


def case(job: Job) -> None:
    red = job.load("CASE.json")
    command, shows, files = red.get("command", ""), red.get("shows", ""), red.get("files") or []
    if not command or not shows or not files:
        broken('CASE.json needs "command", "shows" and "files" (the check\'s own files, which are then locked)')
    (first, said, _), (second, again, _) = job.sh(command), job.sh(command)
    if first == 0 or second == 0:
        done("refused", tail(said), f"not red: `{command}` passed {(first == 0) + (second == 0)} of 2 runs, so it does not show the bug")
    if shows not in said:
        done("refused", tail(said), f"red, but the symptom {shows!r} is not in what it printed: it may be failing for another reason")
    slip = NOT_THE_BUG.search(said)
    if slip and slip.group(1) not in shows:
        done("refused", tail(said), f"red because of the check itself ({slip.group(1)}), not the bug")
    if shape(said) != shape(again):
        done("refused", tail(said, 1), tail(again, 1), "two runs failed in two ways: make it steady first")
    with copy_of(job.repo) as top:                 # the files named must BE the check: without them it cannot show the symptom
        for name in files:
            (top / name).unlink(missing_ok=True)
        if shows in sh(command, top)[1]:
            done("refused", f"`{command}` still shows {shows!r} with {', '.join(files)} taken away: name the file the check is in, so that it is the one locked")
    suite = job.var("suite", "") or str(red.get("suite", ""))
    was = job.sh(suite) if suite else (0, "", 0)
    job.freeze(files)
    job.save("LOCKED.json", {**red, "tree": tree_of(job), "suite": suite, "suite_code": was[0], "suite_shape": shape(was[1])})
    done("done", tail(said, 3), f"red twice, the same way; locked: {', '.join(files)}")


def tree_of(job: Job) -> str:
    """The whole work tree as it stands now, as a git tree (its own index, so the owner's stays as it was)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {"GIT_INDEX_FILE": (job.dir / "index").resolve().as_posix()}
    say = lambda *a: subprocess.run(["git", *a], cwd=job.repo, env=env, capture_output=True, text=True)  # noqa: E731
    say("read-tree", "HEAD")
    say("add", "-A")
    tree = say("write-tree").stdout.strip()
    (job.dir / "index").unlink(missing_ok=True)
    return tree or "HEAD"


def aside(name: str, locked: list[str]) -> bool:
    """A file no hunk of which is the fix: the check, words, tests, and what the runner writes."""
    return name in locked or name.endswith((".md", ".rst")) or name.startswith((".claude/flow/", ".flow/")) or test_file(name)


def test_file(name: str) -> bool:
    return bool(re.search(r"(^|/)(tests?|__tests__|spec)/|(^|/)test_|[._]test\.|\.spec\.", name))


def tested(text: str, line: int) -> bool:
    """This line of a Python file is inside a test of its own (`def selftest`, `def test_x`)."""
    try:
        return any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and "test" in n.name and n.lineno <= line <= n.end_lineno for n in ast.walk(ast.parse(text)))
    except SyntaxError:
        return False


def raw_diff(repo: Path, since: str, now: str, name: str) -> str:
    """One file's changes with their line ends as they are: a patch without its \\r does not come out of a Windows file."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-c", "core.quotepath=false", "diff", "--relative", "-U0", since, now, "--", name], cwd=repo, env=env,
                          capture_output=True).stdout.decode("utf-8", "replace")


def hunks(repo: Path, locked: list[str], since: str, now: str) -> list[tuple[str, str]]:
    """(where, a patch holding that one hunk) for every place in code changed since the check was locked."""
    found = []
    for name in git(repo, "diff", "--relative", "--name-only", "--no-renames", "--diff-filter=M", since, now).splitlines():
        if aside(name, locked):
            continue
        text, whole = raw_diff(repo, since, now, name), (repo / name).read_text(encoding="utf-8", errors="replace")
        head, _, body = text.partition("\n@@")
        for piece in ("@@" + body).split("\n@@"):
            piece = piece if piece.startswith("@@") else "@@" + piece
            changed = [x[1:].strip() for x in piece.splitlines()[1:] if x[:1] in "+-"]
            words = "//" if name.endswith((".c", ".h", ".cc", ".cpp", ".hpp")) else ("#", "//")      # `#define` is code
            if any(x and not x.startswith(words) for x in changed):
                line = re.search(r"\+(\d+)", piece)
                at = [int(line.group(1)) + i for i, x in enumerate(y for y in piece.splitlines()[1:] if y[:1] == "+") if x[1:].strip()] if line else []
                if name.endswith(".py") and at and all(tested(whole, n) for n in at):
                    continue
                found.append((f"{name}:{line.group(1) if line else 0}", head + "\n" + piece.rstrip("\n") + "\n"))
    names = lambda kind: git(repo, "diff", "--relative", "--name-only", "--no-renames", f"--diff-filter={kind}", since, now).splitlines()  # noqa: E731
    return found + [(f"{name}:{word}", "") for kind, word in (("A", "new"), ("D", "gone")) for name in names(kind) if not aside(name, locked)]


def old_suite(job: Job, red: dict) -> str:
    """"" when the suite's own files stand as they were at the lock, or the suite as it was then is no worse on the fixed code."""
    now = tree_of(job)
    edited = [n for n in git(job.repo, "diff", "--relative", "--name-only", "--no-renames", "--diff-filter=MD", red["tree"], now).splitlines()
              if n not in red["files"] and (test_file(n) or Path(n).name in red["suite"])]
    if not edited:
        return ""
    with copy_of(job.repo) as top:
        for name in edited:
            (top / name).parent.mkdir(parents=True, exist_ok=True)
            (top / name).write_bytes(subprocess.run(["git", "show", f"{red['tree']}:./{name}"], cwd=job.repo, capture_output=True).stdout)
        code, said, _ = sh(red["suite"], top)
    if code and (red["suite_code"] == 0 or shape(said) != red["suite_shape"]):
        return f"{tail(said, 2)}\nthe suite passes only since {', '.join(edited)} changed: with the tests as they were, the fix breaks `{red['suite']}`"
    return ""


def green(job: Job) -> None:
    red = job.load("LOCKED.json")
    command, suite = red["command"], red["suite"]
    for _ in range(2):
        code, said, _ = job.sh(command)
        if code:
            done("fail", tail(said), "the locked check is still red")
    code, said, _ = job.sh(suite) if suite else (0, "", 0)
    if code and (red["suite_code"] == 0 or shape(said) != red["suite_shape"]):
        done("fail", tail(said), f"the fix broke the suite: `{suite}`")
    broke = old_suite(job, red) if suite else ""
    excuse = (job.load("WAIVE.json") if (job.dir / "WAIVE.json").is_file() else {})
    if broke and not reason(excuse.get("suite")):
        done("fail", broke, "if the tests were wrong, say why in WAIVE.json under \"suite\", in four words or more")
    places = hunks(job.repo, red["files"], red["tree"], tree_of(job))
    if not places:
        done("fail", "green, but nothing outside the check changed since it was locked: a flaky check, or a bug that was not there")
    waived = {where: why for where, why in excuse.items() if reason(why)}
    riders, needed = [], 0
    for where, patch in places[:MOST]:
        with copy_of(job.repo) as top:
            if patch:
                (top.parent / "one.patch").write_text(patch, encoding="utf-8", newline="\n")
                out = sh("git apply -R --unidiff-zero ../one.patch", top)
                if out[0]:
                    needed += 1            # it cannot come out alone, so the rest leans on it
                    continue
            elif where.endswith(":gone"):
                name = where[:-5]
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                (top / name).write_bytes(subprocess.run(["git", "show", f"{red['tree']}:./{name}"], cwd=job.repo, capture_output=True).stdout)
            else:
                (top / where.rsplit(":", 1)[0]).unlink()
            alone = sh(command, top)[0] or (suite and red["suite_code"] == 0 and sh(suite, top)[0])
        needed += bool(alone)
        riders += [where] * (not alone and not waived.get(where))
    left = f"; {len(places) - MOST} hunks past the first {MOST} were not tried" if len(places) > MOST else ""
    if riders:
        done("fail", *riders, f"{len(riders)} of {len(places)} hunks change nothing any check sees: take them out, or say why in WAIVE.json (four words or more){left}")
    others = beside(job.repo)
    if others:
        job.hand("fix-ferry", f"the mistake behind this fix is in no repo beside this one: {job.goal}", f"{len(others)} other clones sit beside this one", others="beside", n=1)
    done("pass", f"green twice, {'suite no worse' if suite else 'NO SUITE was given (--set suite=), so nothing says the rest still works'}, {needed} of {min(len(places), MOST)} hunks each needed{left}")


CHECK = "import app\nassert app.half(7) == 3.5, f'half(7) is {app.half(7)}'\nprint('ok')\n"


def selftest() -> int:
    b = Bench("red_lock", {"app.py": "def half(x):\n    return x // 2\n\n\ndef twice(x):\n    return x * 2\n", "test_all.py": "import app\nassert app.twice(2) == 4\n"},
              {"suite": "python test_all.py"})
    b.write({"check.py": "import app\nassert app.half(8) == 4\n"})
    red = {"command": "python check.py", "files": ["check.py"], "shows": "half(7) is 3"}
    b.job.save("CASE.json", red)
    b.expect("a check that passes on the broken code", case, "refused", "not red")
    b.write({"check.py": "import appp\n"})
    b.expect("a check that fails for its own typo", case, "refused", "symptom")
    b.job.save("CASE.json", {**red, "shows": "Error"})
    b.expect("a typo whose symptom was written loosely", case, "refused", "the check itself")
    b.write({"check.py": "import time, app\nassert 0, 'half(7) is 3 ' + 'ab'[time.time_ns() // 1000 % 2] * 9 + str(time.time_ns() // 1000)[-3:].translate({48+i: 97+i for i in range(10)})\n"})
    b.job.save("CASE.json", red)
    b.expect("a check that fails two ways", case, "refused", "two ways")
    b.write({"check.py": CHECK})
    b.expect("the real symptom, twice", case, "done", "locked")
    b.expect("no fix yet", green, "fail", "still red")
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x * 3\n"})
    b.expect("a fix that breaks the suite", green, "fail", "broke the suite")
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x + x\n"})
    b.expect("a passenger hunk", green, "fail", "app.py:6")
    b.job.save("WAIVE.json", {"app.py:6": "."})
    b.expect("a passenger waived with a full stop", green, "fail", "app.py:6")
    b.job.save("WAIVE.json", {"app.py:6": "the owner asked for it"})
    b.expect("a passenger with a reason", green, "pass")
    (b.job.dir / "WAIVE.json").unlink()
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x * 2\n"})
    b.expect("the one needed line", green, "pass", "1 of 1")
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x * 3\n", "test_all.py": "print(1)\n"})
    b.expect("a fix that breaks the suite and guts it", green, "fail", "with the tests as they were")
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x * 2\n", "test_all.py": "import app\nassert app.twice(2) == 4\n"})
    b.write({"other.py": "def far(x):\n    return x + 1\n", "test_new.py": "x = 1\n", ".claude/flow/lessons.jsonl": "{}\n", "app.py": "def half(x):\n    return x // 2\n\n\ndef twice(x):\n    return x + x\n"})
    b.job.save("frozen.json", {})
    b.expect("a second bug, with an earlier fix not committed yet", case, "done", "locked")
    b.write({"app.py": "def half(x):\n    return x / 2\n\n\ndef twice(x):\n    return x + x\n\n\ndef selftest():\n    assert half(3) == 1.5\n", "test_new.py": "x = 2\n", ".claude/flow/lessons.jsonl": "{}\n{}\n"})
    b.expect("the earlier edit, a test and the runner's own file are called passengers", green, "pass", "1 of 1")
    b.job.vars["suite"] = ""
    b.job.save("LOCKED.json", {**b.job.load("LOCKED.json"), "suite": ""})
    b.expect("a suite nobody gave is called no worse", green, "pass", "NO SUITE")
    b.job.vars["suite"] = "python test_all.py"
    b.check("the locked check cannot be put back", (b.job.dir / "frozen" / "check.py").is_file())
    b.check("the check was not frozen", "check.py" in b.job.load("frozen.json"))
    b.check("known_files misses the new check", "check.py" in known_files(b.repo))
    return b.end()


if __name__ == "__main__":
    main({"case": case, "green": green}, selftest)
