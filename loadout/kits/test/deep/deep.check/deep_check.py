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
   no test is skipped: there is nothing to check yet. The first MAX_FILES files that have tests are checked.
3. twice.diff: the tests run twice; differing exit codes or lines mean the tests are not steady.
4. mutate.flip: up to mutate_flip.LIMIT operators flipped one at a time, the tests run each time; a flip the tests
   still pass is a survivor, logic no test checks. The file is always put back (mutate_flip.flip's try/finally).
5. Anything found: the stop is blocked once with the findings, so the session adds the missing tests or says why
   none are needed. Nothing found: silent.
The same changes are never checked twice (state: ghm-deep-check.json in the git folder, keyed by a hash of the
diff), and it stops starting new work after BUDGET seconds, well inside the Stop hook's limit (1800 s, settings_merge.LIMIT). Silent when the event says
stop_hook_active, or when pytest is not installed.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = [p for p in HERE.parents if p.name == "loadout"][:1]
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in LOADOUT] + [
    str(p / "kits/test" / sub) for p in LOADOUT for sub in ("tests/tests.near", "twice/twice.diff", "mutate/mutate.flip")]
import hookkit as kit  # noqa: E402
import mutate_flip  # noqa: E402
import tests_near  # noqa: E402
import twice_diff  # noqa: E402

MAX_FILES = 3
MAX_SEEN = 50       # changed files looked at for tests; the workspace's own .claude/ never counts
BUDGET = 420          # seconds; settings_merge gives a Stop hook 1800
STATE = "ghm-deep-check.json"


def changed(top: Path) -> list:
    names = set(kit.git(top, "diff", "--name-only", "HEAD").split())
    names |= set(kit.git(top, "ls-files", "--others", "--exclude-standard").split())
    if kit.git(top, "rev-parse", "--abbrev-ref", "@{u}").strip():
        names |= set(kit.git(top, "diff", "--name-only", "@{u}..HEAD").split())
    code = sorted(n for n in names if n.endswith(".py") and not tests_near.is_test(Path(n).name)
                  and not n.startswith(".claude/") and (top / n).is_file())[:MAX_SEEN]
    return [n for n in code if tests_near.tests_of(top, top / n)][:MAX_FILES]


def stamp(top: Path, files: list) -> str:
    text = kit.git(top, "diff", "HEAD") + "".join((top / f).read_text(encoding="utf-8", errors="replace")
                                                   for f in files)
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()[:16]


def has_pytest(top: Path) -> bool:
    try:
        return subprocess.run([sys.executable, "-m", "pytest", "--version"], cwd=str(top), capture_output=True,
                              timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def check(top: Path, files: list, deadline: float) -> list:
    """The findings, one line each."""
    found = []
    for rel in files:
        if time.time() > deadline:
            found.append(f"(time budget spent: {rel} and later files not checked)")
            break
        tests = tests_near.tests_of(top, top / rel)
        if not tests:
            continue
        command = f'"{sys.executable}" -m pytest -q -p no:cacheprovider ' + " ".join(f'"{t}"' for t in tests)
        here = Path.cwd()
        try:
            import os
            os.chdir(top)
            codes, diff = twice_diff.compare(command, 2)
            if len(set(codes)) > 1 or diff:
                found.append(f"{rel}: its tests are not steady over two runs (exit codes {codes}); first difference: "
                             + (diff[0] if diff else "exit code only"))
                continue
            if codes[0] != 0:
                found.append(f"{rel}: its tests fail ({', '.join(tests)}); fix them first")
                continue
            alive, tried, problem = mutate_flip.flip(top / rel, command, timeout=max(30, int(deadline - time.time())))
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
    files = changed(top)
    if not files:
        return None
    mark = stamp(top, files)
    if kit.load(top, STATE).get("checked") == mark:
        return None
    kit.save(top, STATE, {"checked": mark})
    if not has_pytest(top):
        return None
    found = check(top, files, time.time() + BUDGET)
    if not found:
        return None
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
    (top / "calc.py").write_text(original.decode() + "\ndef small(x):\n    return x < 3\n", encoding="utf-8")
    changed_bytes = (top / "calc.py").read_bytes()
    got = reply(ev)
    text = str((got or {}).get("reason") or "")
    bad += ["the untested `>` survivor was not named"] * ("calc.py:2" not in text)
    bad += ["the untested new `<` was not named"] * ("calc.py:8" not in text)
    bad += ["a tested `==` was named"] * ("calc.py:5" in text)
    bad += ["calc.py was not put back"] * ((top / "calc.py").read_bytes() != changed_bytes)
    bad += ["checked the same changes twice"] * (reply(ev) is not None)
    bad += ["blocked twice in a row"] * (reply({**ev, "stop_hook_active": True}) is not None)
    (top / "test_calc.py").write_text((top / "test_calc.py").read_text() + "\ndef test_edges():\n    from calc import small\n"
                                      "    assert not big(10) and not big(9) and big(12)\n"
                                      "    assert small(2) and not small(3) and not small(4)\n", encoding="utf-8")
    last = reply(ev)
    bad += [f"spoke when every flip is caught: {last}"] * (last is not None)
    (top / "dice.py").write_text("import random\n\ndef roll():\n    return random.random()\n", encoding="utf-8")
    (top / "test_dice.py").write_text("from pathlib import Path\nfrom dice import roll\n\n"
                                     "def test_roll():  # leftover state: passes once, then fails\n"
                                     "    mark = Path(__file__).with_name('ran.mark')\n"
                                     "    assert not mark.exists() and roll() < 2\n    mark.write_text('x')\n", encoding="utf-8")
    kit.git(top, "add", "test_dice.py")
    flaky = str((reply(ev) or {}).get("reason") or "")
    bad += [f"unsteady tests not named: {flaky[:200]}"] * ("dice.py: its tests are not steady" not in flaky)
    return kit.report("DEEP.CHECK", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
