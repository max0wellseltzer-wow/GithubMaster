"""Stop hook: the deep check. When a session ends a turn with changed Python files that have tests, it runs the
two test tools on them: twice.diff (are the tests steady?) and mutate.flip (do the tests notice a flipped operator?).

    Stop hook:  python -S -B .claude/hooks/deep_check.py
    python deep_check.py --selftest

Max, 2026-11-30, on the two tools no hook ran: "build something that run those tools". Quality 40, Q4 and Q9
(workshop/bench/speed-waves.md): usage spent on purpose to buy quality.

What it does, at a stop:
1. Changed files: uncommitted (git diff HEAD), new and untracked, and committed but not pushed (@{u}..HEAD).
   Only .py files that are not tests themselves and not in the workspace's .claude/ folder.
2. Their tests: tests_near.tests_of (a tracked test file that imports the module or is named after it). A file with
   no test is skipped: there is nothing to check yet. MAX_FILES of them are checked at a stop; the rest are named and
   checked at later stops.
3. twice.diff: the tests run twice; differing exit codes or lines mean the tests are not steady.
4. mutate.flip: up to mutate_flip.LIMIT operators flipped one at a time, the tests run each time; a flip the tests
   still pass is a survivor, logic no test checks. The file is always put back (mutate_flip.flip's try/finally).
5. Anything found: the stop is blocked once with the findings, so the session adds the missing tests or says why
   none are needed. Nothing found: silent.
Each test run has a cap, so that a file's runs fit in what is left of the budget; a run past its cap is stopped
with its whole process group. Before the flips, a copy of the file goes to the git folder (ghm-deep-check-backup/);
if the check is killed mid-way, the next stop puts the file back from it and says so. A file changed since then is
kept as it is, and named only when a flipped line is still in it.
A file is not checked twice while it and its tests stay as they were (state: ghm-deep-check.json in the git folder).
The check stops starting new work after BUDGET seconds, well inside the Stop hook's limit (1800 s, settings_merge.LIMIT). Silent when the event says
stop_hook_active, or when pytest is not installed.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folders, after the standard library
    LOADOUT = [p for p in HERE.parents if p.name == "loadout"][:1]
    sys.path += [str(p / "kits") for p in LOADOUT] + [
        str(p / "kits/test" / sub) for p in LOADOUT for sub in ("tests/tests.near", "twice/twice.diff", "mutate/mutate.flip")]
import hookkit as kit  # noqa: E402
AS_HOOK = __name__ == "__main__" and sys.argv[1:2] != ["--selftest"]      # a part gone or damaged, as a hook: silence and a logged line
mutate_flip = kit.part("mutate_flip", AS_HOOK)
tests_near = kit.part("tests_near", AS_HOOK)
twice_diff = kit.part("twice_diff", AS_HOOK)

MAX_FILES = 3
MAX_SEEN = 50       # changed files looked at for tests; the workspace's own .claude/ never counts
BUDGET = 420          # seconds; settings_merge gives a Stop hook 1800
STATE = "ghm-deep-check.json"


def changed(top: Path) -> dict:
    """{changed file: its tests}, for every changed file that has tests. -z: paths with spaces."""
    names = set(kit.git(top, "diff", "-z", "--name-only", "HEAD").split("\0"))
    names |= set(kit.git(top, "ls-files", "-z", "--others", "--exclude-standard").split("\0"))
    if kit.git(top, "rev-parse", "--abbrev-ref", "@{u}").strip():
        names |= set(kit.git(top, "diff", "-z", "--name-only", "@{u}..HEAD").split("\0"))
    code = sorted(n for n in names if n.endswith(".py") and not tests_near.is_test(Path(n).name)
                  and not n.startswith(".claude/") and (top / n).is_file())[:MAX_SEEN]
    texts = tests_near.test_texts(top) if code else []
    return {n: tests for n in code if (tests := tests_near.tests_of(top, top / n, texts))}


BACKUP = "ghm-deep-check-backup"


def left_flipped(was: bytes, now: bytes) -> str | None:
    """'' when `now` is `was` with one operator flipped, or cut empty in the middle of a write: nobody's work is in it.
    None when it is something else, so it was changed since; or the flipped line that is still in it."""
    if not now:
        return ""
    still, rows = None, now.splitlines()
    try:
        found = mutate_flip.sites(was)
    except (SyntaxError, ValueError):
        found = []
    for at, op, _ in found:
        flipped = was[:at] + mutate_flip.SWAP[op].encode() + was[at + len(op):]
        if now == flipped:
            return ""
        row = was[:at].count(b"\n")
        old, new = was.split(b"\n")[row].rstrip(b"\r"), flipped.split(b"\n")[row].rstrip(b"\r")
        if new in rows and old not in rows:
            still = f"`{new.decode('utf-8', 'replace').strip()}` was `{old.decode('utf-8', 'replace').strip()}`"
    return still


def restore(top: Path) -> list:
    """Put back any file a killed check left flipped: its copy, taken before the flips, is in the git folder. A file
    that someone changed since is never overwritten; a flipped line still in it is named. One line each."""
    folder, said = kit.home(top) / BACKUP, []
    for copy in sorted(folder.rglob("*")) if folder.is_dir() else []:
        if copy.is_file():
            rel = copy.relative_to(folder)
            target, was = top / rel, copy.read_bytes()
            now = target.read_bytes() if target.is_file() else was
            flipped = left_flipped(was, now) if now != was else None
            if flipped == "":
                target.write_bytes(was)
                said.append(f"put back from its copy: {rel}")
            elif flipped:
                said.append(f"{rel} was changed since, so it is kept; undo the flip still in it: {flipped}")
            copy.unlink()
    return said


def stamp(top: Path, files: list) -> str:
    text = b"\0".join((top / f).read_bytes() for f in files if (top / f).is_file())
    return hashlib.sha256(text).hexdigest()[:16]


PYTEST: dict = {}      # {folder: has pytest}: asked once per process (the selftest asked 4 times, 2026-12-13)


def has_pytest(top: Path) -> bool:
    if top not in PYTEST:
        try:
            PYTEST[top] = subprocess.run([sys.executable, "-m", "pytest", "--version"], cwd=str(top),
                                         capture_output=True, timeout=60).returncode == 0
        except (OSError, subprocess.SubprocessError):
            PYTEST[top] = False
    return PYTEST[top]


def first_run(command: str, limit: float) -> tuple | None:
    """Run 1 of twice.diff, capped like every run here (its whole process group stopped past `limit`): (exit code,
    masked lines), or None past the cap. It was a separate run before the two compared ones (2026-12-13: one less)."""
    import tempfile
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:     # files, not pipes: none can fill
        code = mutate_flip.run_capped(command, limit, outs=(out, err))
        if code is None:
            return None
        text = ""
        for f in (out, err):
            f.seek(0)
            text += f.read().decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n")
    return code, twice_diff.mask(text)


def check(top: Path, files: dict, deadline: float) -> list:
    """The findings, one line each. Each test run is capped so that a file's 2 + LIMIT + 1 runs fit in what is left
    of the budget; a run past its cap counts as a failure (mutate_flip.run_capped kills its whole process group).
    Runs per file: two compared (the first capped), then one per flip; no separate baseline (2026-12-13)."""
    found = []
    for rel, tests in files.items():
        left = deadline - time.time()
        cap = left / (mutate_flip.LIMIT + 3)
        if cap < 1:
            found.append(f"(time budget spent: {rel} and later files not checked)")
            for later in list(files)[list(files).index(rel):]:
                del files[later]          # not checked, so not marked as checked
            break
        command = f'"{sys.executable}" -m pytest -q -p no:cacheprovider ' + " ".join(f'"{t}"' for t in tests)
        here = Path.cwd()
        try:
            import os
            os.chdir(top)
            run1 = first_run(command, max(cap, min(left / 3, 120)))
            if run1 is None:
                found.append(f"{rel}: its tests ran past {int(max(cap, min(left / 3, 120)))} s; not checked further")
                continue
            codes, diff = twice_diff.compare(command, 2, timeout=max(cap, min(left / 3, 120)), first=run1)
            if len(set(codes)) > 1 or diff:
                found.append(f"{rel}: its tests are not steady over two runs (exit codes {codes}); first difference: "
                             + (diff[0] if diff else "exit code only"))
                continue
            if codes[0] != 0:
                found.append(f"{rel}: its tests fail ({', '.join(tests)}); fix them first")
                continue
            copy = kit.own_home(top) / BACKUP / rel       # never through a `.claude` that is a link (no git): OSError
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes((top / rel).read_bytes())
            # passed: both compared runs just passed on this very file, so flip skips its own baseline run
            alive, tried, problem = mutate_flip.flip(top / rel, command, timeout=max(1.0, cap), passed=True)
            if not problem:
                copy.unlink()
        finally:
            os.chdir(here)
        if problem:
            found.append(f"{rel}: {problem}")
        for line, a, b in alive:
            found.append(f"{rel}:{line}: `{a}` flipped to `{b}` and the tests still pass (untested logic)")
    return found


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    top = kit.root(ev)
    back = restore(top)
    if back:
        return kit.block(f"[deep.check] An earlier check was stopped mid-way; {'; '.join(back)}. "
                         "Check those files are as you left them.")
    every = changed(top)
    if not every:
        return None
    done = kit.load(top, STATE).get("done")
    done = done if isinstance(done, dict) else {}
    marks = {f: stamp(top, [f, *tests]) for f, tests in every.items()}       # a file and its tests: checked once
    due = [f for f in every if done.get(f) != marks[f]]
    files, waiting = {f: every[f] for f in due[:MAX_FILES]}, due[MAX_FILES:]
    if not files:
        return None
    if not has_pytest(top):                # before the stamp: files skipped now are checked once pytest is installed
        return None
    found = check(top, files, time.time() + BUDGET)
    done = {f: m for f, m in done.items() if f in every} | {f: marks[f] for f in files}
    kit.save(top, STATE, {"done": done})              # after the check: saved before, one that was stopped part way was never made again
    if not found:
        return None
    if waiting:
        found = found[:11] + [f"(not checked yet: {', '.join(waiting[:5])}: at a later stop)"]
    return kit.block("[deep.check] Ran twice.diff and mutate.flip on the tests of your changed files:\n"
                     + "\n".join("  " + f for f in found[:12])
                     + "\nAdd tests that catch these, or say in your reply why a finding needs none. Asked once.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    if not has_pytest(top):
        print("  pytest is not installed: the deep check is silent without it (nothing else to test)")
        return kit.report("DEEP.CHECK", bad)
    (top / "calc.py").write_text("def big(x):\n    return x > 10\n\ndef same(a, b):\n    return a == b\n", encoding="utf-8")
    (top / "test_calc.py").write_text("from calc import big, same\n\ndef test_big():\n    assert big(11) in (True, False)\n\n"
                                     "def test_same():\n    assert same(1, 1) and not same(1, 2)\n", encoding="utf-8")
    kit.git(top, "add", "calc.py", "test_calc.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "calc")
    ev = {"cwd": str(top)}
    for n in range(5):    # untracked files with no tests must not crowd calc.py out of the cap
        (top / f"aaa{n}.py").write_text("X = 1\n", encoding="utf-8")
    (top / ".claude").mkdir()
    (top / ".claude" / "hook.py").write_text("X = 1\n", encoding="utf-8")
    bad += ["spoke with nothing changed"] * (reply(ev) is not None)
    original = (top / "calc.py").read_bytes()
    (top / "my dir").mkdir()
    (top / "my dir" / "spaced.py").write_text("def neg(x):\n    return x < 0\n", encoding="utf-8")
    (top / "my dir" / "test_spaced.py").write_text("import sys, pathlib\nsys.path.insert(0, str(pathlib.Path(__file__).parent))\n"
                                                    "from spaced import neg\n\ndef test_neg():\n    neg(1)\n", encoding="utf-8")
    kit.git(top, "add", "my dir/test_spaced.py")
    # bytes, not text: on Windows `original` already holds "\r\n", and write_text would make it "\r\r\n"
    (top / "calc.py").write_bytes(original + "\ndef small(x):\n    return x < 3\n".encode())
    changed_bytes = (top / "calc.py").read_bytes()
    global check
    whole = check

    def stopped(*_) -> list:
        raise KeyboardInterrupt
    check = stopped
    try:
        reply(ev)
        bad += ["the planted stop did not happen"]
    except KeyboardInterrupt:
        pass
    check = whole
    got = reply(ev)                                       # a check stopped part way is made again at the next stop
    text = str((got or {}).get("reason") or "")
    bad += ["the untested `>` survivor was not named"] * ("calc.py:2" not in text)
    bad += ["the untested new `<` was not named"] * ("calc.py:8" not in text)
    bad += ["a tested `==` was named"] * ("calc.py:5" in text)
    bad += [f"a path with a space was skipped: {text[:300]}"] * ("my dir/spaced.py:2" not in text)
    bad += ["calc.py was not put back"] * ((top / "calc.py").read_bytes() != changed_bytes)
    bad += ["checked the same changes twice"] * (reply(ev) is not None)
    bad += ["blocked twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
    bad += ["a backup copy was left behind"] * any((kit.home(top) / BACKUP).rglob("*.py"))
    (kit.home(top) / BACKUP).mkdir(exist_ok=True)       # a check killed mid-flip: copy kept, file left flipped
    (kit.home(top) / BACKUP / "calc.py").write_bytes(changed_bytes)
    (top / "calc.py").write_bytes(changed_bytes.replace(b"x > 10", b"x <= 10"))
    back = str((reply(ev) or {}).get("reason") or "")
    bad += ["a flipped file left by a killed check was not put back"] * (
        "put back" not in back or (top / "calc.py").read_bytes() != changed_bytes)
    for left, named in ((changed_bytes, False), (changed_bytes.replace(b"x > 10", b"x <= 10"), True)):
        (kit.home(top) / BACKUP / "calc.py").write_bytes(changed_bytes)      # and one that was worked on since
        (top / "calc.py").write_bytes(left + b"\nMY_NEW_WORK = 2\n")
        told = " ".join(restore(top))
        bad += ["work done since a killed check was overwritten"] * (b"MY_NEW_WORK" not in (top / "calc.py").read_bytes())
        bad += [f"the flip still in a changed file: {told!r}"] * (("`return x <= 10` was `return x > 10`" in told) != named)
    (top / "calc.py").write_bytes(changed_bytes)
    kit.git(top, "add", "my dir/spaced.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "spaced")
    (top / "test_calc.py").write_text((top / "test_calc.py").read_text() + "\ndef test_edges():\n    from calc import small\n"
                                      "    assert not big(10) and not big(9) and big(12)\n"
                                      "    assert small(2) and not small(3) and not small(4)\n", encoding="utf-8")
    last = reply(ev)
    bad += [f"spoke when every flip is caught: {last}"] * (last is not None)
    (top / "dice.py").write_text("import random\n\ndef roll():\n    return random.random()\n", encoding="utf-8")
    (top / "test_dice.py").write_text("from pathlib import Path\nfrom dice import roll\n\n"
                                     "def test_roll():  # leftover state: passes, then fails, then passes ...\n"
                                     "    mark = Path(__file__).with_name('ran.mark')\n"
                                     "    if mark.exists():\n        mark.unlink()\n        assert False\n"
                                     "    mark.write_text('x')\n    assert roll() < 2\n", encoding="utf-8")
    kit.git(top, "add", "test_dice.py")
    flaky = str((reply(ev) or {}).get("reason") or "")
    bad += [f"unsteady tests not named: {flaky[:200]}"] * ("dice.py: its tests are not steady" not in flaky)
    top2 = kit.sandbox()
    for n in "abcd":
        (top2 / f"{n}.py").write_text("def f(x):\n    return x > 1\n", encoding="utf-8")
        (top2 / f"test_{n}.py").write_text(f"from {n} import f\n\ndef test_f():\n    f(1)\n", encoding="utf-8")
    first = str((reply({"cwd": str(top2)}) or {}).get("reason") or "")
    bad += [f"the file past the cap was not named: {first}"] * ("not checked yet: d.py" not in first)
    then = str((reply({"cwd": str(top2)}) or {}).get("reason") or "")
    bad += [f"the file past the cap was not checked at the next stop: {then}"] * ("d.py:2" not in then or "a.py" in then)
    bad += ["checked again with nothing new"] * (reply({"cwd": str(top2)}) is not None)
    return kit.report("DEEP.CHECK", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
