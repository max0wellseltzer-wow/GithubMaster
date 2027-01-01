"""factory.wonder: The factory's curiosity: reads what the repo admits in writing nobody knows yet and files the best one as an experiment.

    python -B install.py <repo>          copies factory_wonder.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: factory.mirror learns from what went wrong, and nothing was curious (2026-12-31): the pieces admit in their own
files what nobody has proved or measured, and no one ever read those sentences again. This one reads them, ranks them by
reach, age and how cheap an experiment is, and turns the first into a ticket: guess, try to prove the guess wrong, and
write the result where the admission stood.
What it adds: .claude/hooks/factory_wonder.py and .claude/hooks/hookkit.py. No hook, no setting, no rule.
Needs: factory.line and factory.mirror (.claude/hooks/factory.py, factory_mirror.py); said when one is missing.
Cost every session: 0 at start, 0 hook runs, 0 model calls; a filing is 1 GitHub call per 100 tickets and 1.
Measured: 2026-12-31, `factory_wonder.py --top 6` on GithubMaster (12,900 tracked files), three runs: 224 admissions in 5.7 to
6.9 s. Its ticket was filed in a folder of tickets; on GitHub it goes through the same call as `factory.py add`.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

NEEDS = {"factory.py": "factory.line", "factory_mirror.py": "factory.mirror"}


def install(repo: Path) -> list:
    settings_merge.place(G / "kits", repo, "hookkit.py")
    said = [f"command    {settings_merge.place(HERE, repo, 'factory_wonder.py')}"]
    for name, piece in NEEDS.items():
        if not (Path(repo) / ".claude" / "hooks" / name).is_file():
            said.append(f"missing    .claude/hooks/{name}: install kits/loom/factory/{piece} (the `factory` stack has it)")
    return said


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    said = install(repo)                                      # twice: the same files, nothing else
    copied = repo / ".claude" / "hooks" / "factory_wonder.py"
    bad += ["factory_wonder.py is not the piece's"] * (copied.read_bytes() != (HERE / "factory_wonder.py").read_bytes())
    bad += ["a repo without factory.line and factory.mirror was not told"] * (sum(line.startswith("missing") for line in said) != 2)
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    for name, piece in NEEDS.items():
        settings_merge.place(HERE.parent / piece, repo, name)
    bad += ["a repo with both was told one is missing"] * any(line.startswith("missing") for line in install(repo))
    for where, tool in (("the piece's", HERE / "factory_wonder.py"), ("the installed", copied)):      # the copy works on its own
        ran = subprocess.run([sys.executable, "-B", str(tool), "--selftest"], capture_output=True, text=True)
        bad += [f"{where} factory_wonder.py selftest: {(ran.stdout + ran.stderr).strip()[-400:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.wonder FAILED" if bad else "factory.wonder OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
