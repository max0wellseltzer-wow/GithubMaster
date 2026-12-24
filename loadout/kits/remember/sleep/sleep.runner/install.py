"""sleep.runner: a SessionEnd hook runs the jobs listed in config/night.txt, each under a time limit; one log line a job.

    python <GithubMaster>/loadout/kits/remember/sleep/sleep.runner/install.py <repo>
    python sleep_runner.py --selftest

Card 081, bred from the night layer (system 8) and S12 (work done while nobody waits is cheap). Copies sleep_runner.py
and hookkit.py to .claude/hooks/, wires SessionEnd, names config/night.txt as a file the repo may hold. The other
sleep.* pieces that run at night (index, fold, rent, preanswer) each add their own line there.
Why: the work that makes the next session start warm must run when nobody waits, and a failing job must never hold a
session's end: they run in a process of their own, each with its time limit, a failure is logged, the hook never answers.
Cost every session: no bytes at start; one short SessionEnd run that starts them, no tokens unless a job calls
a model. Measured: not measured. Dies if the jobs do not finish inside the limit on a real repo. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "sleep_runner.py", {"SessionEnd": ""}, "--hook")
    settings_merge.allow_new(repo, ["config/night.txt"], "sleep.runner")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("sleep.runner installed")
