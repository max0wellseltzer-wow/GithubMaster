"""factory.work: The factory's worker: one ticket becomes one capped, isolated headless run (ghm away) that may not push, asks instead of guessing, and is proved by the recipe's checks.

    python -B install.py <repo>          copies factory_work.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: the factory Max asked to outdo (2026-12-23) rents a cloud sandbox per job so that a job is isolated, cannot reach
GitHub, and is never lost. GithubMaster already had that worker: `ghm away` (loadout/awayGHM.py) clones the repo,
removes the clone's remote, denies push, merge and gh, and holds any cap the recipe names. This
piece wires it to a ticket instead of building a second runner: a brief that starts with a goal line and carries the
owner's answers, the last failure, the repo's memory and a start map; one small-model triage before any run, so a
ticket that would need a guess costs about 2,000 tokens and a question, not a run; and the recipe's checks run on the
commit the run left. awayGHM.run gained `branch` and `base` for it, so a job's later run goes on from its own branch.
What it adds: .claude/hooks/factory_work.py and .claude/hooks/hookkit.py. No hook, no setting, no rule.
Needs on the machine that runs a job: GithubMaster ($GHM_HOME or a clone) for awayGHM, and `claude` signed in.
Cost every session: 0 at start, 0 hook runs. A run costs what it needs, for 45 minutes at most by default; dollars are capped only when the recipe's `worker` says so.
Measured: not measured (no real ticket has run through it yet; the selftest drives awayGHM with a stand-in claude).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    settings_merge.place(G / "kits", repo, "hookkit.py")
    return settings_merge.place(HERE, repo, "factory_work.py")


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    copied = install(repo)                                    # twice: the same files, nothing else
    bad += ["factory_work.py is not the piece's"] * (copied.read_bytes() != (HERE / "factory_work.py").read_bytes())
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    ran = subprocess.run([sys.executable, "-B", str(HERE / "factory_work.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"factory_work.py selftest: {(ran.stdout + ran.stderr).strip()[-400:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.work FAILED" if bad else "factory.work OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print(f"factory.work installed: {install(settings_merge.repo_arg(sys.argv[1:], __doc__))}")
