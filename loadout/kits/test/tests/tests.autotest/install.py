"""Run a repo's tests after every .py edit and hand the session the short result, so it needs no turn of its own
to run them.

    python <GithubMaster>/loadout/kits/test/tests/tests.autotest/install.py <repo>
    python install.py --selftest

Copies tests_hook.py to .claude/hooks/ and adds one PostToolUse hook on Edit|Write|MultiEdit (`--edit`; the
hook's docstring says when it runs and what it hands back). Silent for a repo with no tests/ folder or no pytest,
and for edits to files other than .py.
Bench 2026-11-25 (workshop/research/2026-11-25_harness-stacking): lean-long on a 6-step session in one
conversation, every run passed every step's hidden check. sonnet, 6 runs each: 22.5 -> 17 turns, tokens the same
(252k -> 250k: the results it hands back cost what the saved turns did), $ 0.114 -> 0.094 (-17%, inside the
spread). haiku, 3 runs each: tokens +4%. Then applied by presetGHM as part of lean-long, 3 runs each, against
lean-long without it: haiku 311k -> 409k tokens (+31%), sonnet 228k -> 261k (+14%), $ +17%: the first win was
noise. So it is in no preset: stack it by hand where the time a session spends matters less than its turns, and
measure there. Every .py edit waits for the tests (capped, GHM_TESTS_SECONDS, default 60). Stacks on anything; rtk.base leaves `python -m pytest` raw, which this runs. Safe to run again.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

HOOK = 'python -B "$CLAUDE_PROJECT_DIR/.claude/hooks/tests_hook.py" {}'


def copy(repo: Path) -> Path:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"tests: {repo} is not a folder; nothing installed")
    dest = repo / ".claude" / "hooks" / "tests_hook.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "tests_hook.py", dest)
    return repo


def install(repo: Path) -> None:
    repo = copy(repo)
    settings_merge.merge(repo, {"PostToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [
        {"type": "command", "command": HOOK.format("--edit")}]}]})


def sample(passing: bool) -> Path:
    """A repo with a package, one test, and the test failing unless `passing`."""
    repo = Path(tempfile.mkdtemp())
    (repo / "shop").mkdir()
    (repo / "shop" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "shop" / "cart.py").write_text("from .price import unit\n\ndef total(n):\n    return n * unit()\n",
                                           encoding="utf-8")
    (repo / "shop" / "price.py").write_text(f"def unit():\n    return {2 if passing else 3}\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_cart.py").write_text("from shop.cart import total\n\ndef test_total():\n"
                                                 "    assert total(2) == 4\n", encoding="utf-8")
    return repo


def fire(repo: Path, flag: str, event: dict) -> str:
    done = subprocess.run([sys.executable, "-B", str(repo / ".claude/hooks/tests_hook.py"), flag],
                          input=json.dumps(event), capture_output=True, text=True, timeout=120,
                          env={**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(repo)})
    return done.stdout


def selftest() -> int:
    import importlib.util
    bad = []
    repo = sample(passing=False)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
    bad += ["the hook was added twice"] * (json.dumps(hooks).count("tests_hook.py") != 1)
    bad += ["an edit to a non-.py file ran the tests"] * bool(fire(repo, "--edit", {"tool_input": {"file_path": "a.md"}}))
    said = fire(repo, "--edit", {"tool_input": {"file_path": str(repo / "shop/price.py")}})
    if importlib.util.find_spec("pytest") is None:
        bad += ["without pytest the hook spoke"] * bool(said)
        print("  (pytest is not installed here: only the silent paths were tested)")
    else:
        bad += ["a failing test was not handed back after an edit"] * ("1 failed" not in said)
        import os

        def ran(folder: Path, flag: str, event: dict, **env: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, "-B", str(folder / ".claude/hooks/tests_hook.py"), flag], input=json.dumps(event),
                                  capture_output=True, text=True, timeout=120, env={**os.environ, "CLAUDE_PROJECT_DIR": str(folder), **env})
        (repo / "shop" / "extra.py").write_text("VALUE = 1\n", encoding="utf-8")       # reached only as `from shop import extra`
        (repo / "tests" / "test_cart.py").write_text("from shop.cart import total\nfrom shop import extra\n\ndef test_total():\n"
                                                     "    assert total(2) == 4 and extra.VALUE == 1\n", encoding="utf-8")
        start = ran(repo, "--start", {"source": "startup"})
        bad += ["--start exited non-zero"] * (start.returncode != 0)
        bad += ["--start did not hand back the failing tests"] * ("Failing tests at session start" not in start.stdout
                                                                  or "1 failed" not in start.stdout)
        listed = start.stdout.split("(read these first): ")[-1].split('"')[0].split(", ")
        bad += [f"--start did not name exactly the repo files the failing test imports: {listed}"] * (
            set(listed) != {"shop/cart.py", "shop/__init__.py", "shop/extra.py", "shop/price.py"} or len(listed) != 4)
        bad += ["--start spoke on a resume"] * bool(ran(repo, "--start", {"source": "resume"}).stdout)
        bad += ["an unknown flag ran the tests"] * bool(ran(repo, "--bogus", {"source": "startup"}).stdout)
        good = sample(passing=True)
        install(good)
        bad += ["--start spoke although the tests pass"] * bool(ran(good, "--start", {"source": "startup"}).stdout)
        slow = sample(passing=True)
        install(slow)
        (slow / "tests" / "test_cart.py").write_text("import time\n\ndef test_slow():\n    time.sleep(30)\n", encoding="utf-8")
        late = ran(slow, "--edit", {"tool_input": {"file_path": "x.py"}}, GHM_TESTS_SECONDS="1").stdout
        bad += ["a run past GHM_TESTS_SECONDS was not reported"] * ("ran past 1 seconds and were stopped" not in late)
    bare = Path(tempfile.mkdtemp())
    install(bare)
    bad += ["a repo with no tests/ folder got a message"] * bool(fire(bare, "--edit", {"tool_input": {"file_path": "x.py"}}))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("TESTS AUTOTEST FAILED" if bad else "TESTS AUTOTEST OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   |   install.py --selftest")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.autotest installed")
