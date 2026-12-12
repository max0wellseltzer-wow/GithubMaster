"""When a session starts with failing tests, hand it the failing lines and the repo files those tests import, so
it reads those first instead of exploring.

    python <GithubMaster>/loadout/kits/test/tests/tests.prefetch/install.py <repo>
    python install.py --selftest

Copies tests_hook.py (it lives in tests.autotest) to .claude/hooks/ and adds one SessionStart hook (`--start`).
Silent when every test passes, on resume, after a compaction, and in a repo with no tests/ folder or no pytest;
the tests run once per session start (capped, GHM_TESTS_SECONDS, default 60).
Bench 2026-11-25 (workshop/research/2026-11-25_harness-stacking): one-shot "fix the failing tests" sessions,
haiku/sonnet/opus, all passed: about -40% tokens on top of GithubMaster's other cuts (3 turns instead of 6-12).
A 6-step session gained about 0: there only the first step starts with tests failing. Not in lean-long for that
reason; stack it where sessions start from a failing test (bug-fix work). Stacks on anything. Safe to run again.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

AUTOTEST = settings_merge.piece(HERE.parent / "tests.autotest" / "install.py")


def install(repo: Path) -> None:
    repo = AUTOTEST.copy(repo)
    settings_merge.merge(repo, {"SessionStart": [{"hooks": [
        {"type": "command", "command": AUTOTEST.HOOK.format("--start")}]}]})


def selftest() -> int:
    import importlib.util
    bad = []
    repo = AUTOTEST.sample(passing=False)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    bad += ["the hook was added twice"] * (json.dumps(hooks).count("tests_hook.py") != 1)
    bad += ["it spoke on resume"] * bool(AUTOTEST.fire(repo, "--start", {"source": "resume"}))
    said = AUTOTEST.fire(repo, "--start", {"source": "startup"})
    if importlib.util.find_spec("pytest") is None:
        bad += ["without pytest the hook spoke"] * bool(said)
        print("  (pytest is not installed here: only the silent paths were tested)")
    else:
        bad += ["the failing test was not handed over"] * ("1 failed" not in said)
        bad += ["the code the test imports was not named"] * (not all(f in said for f in ("shop/cart.py", "shop/price.py")))
        good = AUTOTEST.sample(passing=True)
        install(good)
        bad += ["it spoke while every test passed"] * bool(AUTOTEST.fire(good, "--start", {"source": "startup"}))
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("TESTS PREFETCH FAILED" if bad else "TESTS PREFETCH OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) > 2:
        sys.exit("usage: install.py <repo>   |   install.py --selftest")
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.prefetch installed")
