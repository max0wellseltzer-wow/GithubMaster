"""When a session reads a Python file, tell it once which tests cover that file (quality 40, Q19).

    python <GithubMaster>/loadout/kits/test/tests/tests.near/install.py <repo>
    python install.py --selftest

Copies tests_near.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Read. A test is a
tracked test_*.py or *_test.py that imports the read file's module, or is named after it. One line, once per file
per session, and only when a test is found. Stacks on anything. Safe to run again.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "tests_near.py", {"PostToolUse": "Read"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.run([sys.executable, "-S", "-B", str(HERE / "tests_near.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.near installed")
