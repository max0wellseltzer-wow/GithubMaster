"""The deep check: at a stop, the tests of the changed Python files are run twice (twice.diff) and against flipped
operators (mutate.flip); what they miss sends the session back once. Quality 40, Q4 and Q9.

    python <GithubMaster>/loadout/kits/test/deep/deep.check/install.py <repo>
    python install.py --selftest

Copies deep_check.py, the three tools it runs (tests.near's tests_near.py, twice.diff's twice_diff.py, mutate.flip's
mutate_flip.py) and kits/hookkit.py to .claude/hooks/, and adds deep_check.py as a Stop hook. No tokens unless it
finds something; time: two test runs and up to 20 flipped runs per changed file (at most 3 files, 420 s in all),
once per set of changes. Silent without pytest. Stacks on anything. Safe to run again.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

TOOLS = {"tests.near": "tests_near.py", "twice.diff": "twice_diff.py", "mutate.flip": "mutate_flip.py"}


def install(repo: Path) -> None:
    for piece, script in TOOLS.items():
        settings_merge.place(settings_merge.find_piece(piece), repo, script)
    settings_merge.kit(HERE, repo, "deep_check.py", {"Stop": ""})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.run([sys.executable, "-B", str(HERE / "deep_check.py"), "--selftest"]).returncode)
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("deep.check installed")
