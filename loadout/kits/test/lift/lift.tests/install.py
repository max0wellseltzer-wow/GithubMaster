"""lift.tests: at Stop, run the workspace's one test command; a failure sends the session back with the trimmed evidence.

    python -B install.py <repo>          copies lift_tests.py and hookkit.py to .claude/hooks/, wires Stop
    python -B install.py --selftest      the hook's own selftest

Card 061 (test/lift; ticket 18, family 10). Nearest neighbour: gate.base, and its lift.changed, which run a check list or
only the tests a change touches; the delta here: the workspace's ONE test command (GHM_TEST_CMD in the settings env, or
.claude/test-command), the whole of it, with the evidence trimmed to 25 lines / 2,500 characters. Why: a session that says
"done" without the repo's own tests passing is the commonest false "done". With no command set, or nothing changed, it is silent.
Cost every session: 0 at start; at each Stop, the test run (the card's floor: at most one extra turn in the median;
it never blocks twice in a row). Measured: not measured (the headroom tasks do not exist yet).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_tests.py", {"Stop": ""}, "--hook")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_tests.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.tests installed")
