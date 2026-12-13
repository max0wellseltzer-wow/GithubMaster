"""Install the flaky-test check (tests_flaky.py): a failed test run is run once more; passing then, it is called flaky.

    python <GithubMaster>/loadout/kits/test/tests/tests.flaky/install.py <repo>

Copies tests_flaky.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUseFailure hook on Bash.
Re-runs only commands that look like a test run and change nothing (no `>`, `rm `, git push or commit), at most
once per command per 10 minutes, its output discarded. One line of context when the re-run passes; else silent.
GHM_FLAKY_SECONDS lowers the 120-second limit. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tests_flaky.py", {"PostToolUseFailure": "Bash"})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.flaky installed")
