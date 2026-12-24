"""factory.land: The factory's delivery: a proved branch becomes a PR, red checks send the job back, a green low-risk PR merges, and a merge that turns main red is reverted by a PR.

    python -B install.py <repo>          copies factory_land.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: the factory Max asked to outdo (2026-12-23) loops a job until CI is green, merges when it is confident, and rolls
main back when a merge breaks it. GithubMaster already had the moves: ship.py (breath.ship) pushes, opens the PR, looks
at its checks once and re-runs a flake once. This piece only decides, and its rule for "confident" is not the
worker's opinion: the factory merges when the recipe allows it, the change was graded low risk by code, the PR body's
proof is for the PR's head commit, and the checks are green. Anything else is told to the owner once. A red main is
reverted through a PR (the layout guard refuses any other way to move main), and the job goes back to a run with
main's failure as its brief. The selftest runs the whole loop against a real bare repo and a stand-in GitHub.
What it adds: .claude/hooks/factory_land.py and .claude/hooks/hookkit.py. No hook, no setting, no rule.
Needs: breath.ship (.claude/bin/ship.py), factory.line, factory.recipe; said when one is missing.
Cost every session: 0 at start, 0 hook runs; a look at a red check is one small-model call (ship's flake judge).
Measured: not measured (no real PR has gone through it yet).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> list:
    settings_merge.place(G / "kits", repo, "hookkit.py")
    said = [f"command    {settings_merge.place(HERE, repo, 'factory_land.py')}"]
    if not (Path(repo) / ".claude" / "bin" / "ship.py").is_file():
        said.append("missing    .claude/bin/ship.py: install kits/limit/breath/breath.ship (the `factory` stack has it)")
    return said


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    said = install(repo)                                      # twice: the same files, nothing else
    copied = repo / ".claude" / "hooks" / "factory_land.py"
    bad += ["factory_land.py is not the piece's"] * (copied.read_bytes() != (HERE / "factory_land.py").read_bytes())
    bad += ["a repo without ship.py was not told"] * (not any(line.startswith("missing") for line in said))
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    ran = subprocess.run([sys.executable, "-B", str(HERE / "factory_land.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"factory_land.py selftest: {(ran.stdout + ran.stderr).strip()[-400:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.land FAILED" if bad else "factory.land OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
