"""factory.mirror: The factory's mirror: reads the ledgers of every past job and files its most expensive repeated fault as its next ticket.

    python -B install.py <repo>          copies factory_mirror.py to <repo>/.claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

Why: the factory forgot every job it finished (2026-12-26): the board lists open tickets only, and nothing read the
ledgers of past jobs, so a check that failed on every other ticket was paid for each time and never mended. The ledgers
already hold what is needed; this piece folds them, names the faults and files one ticket, with its evidence, when asked.
What it adds: .claude/hooks/factory_mirror.py and .claude/hooks/hookkit.py. No hook, no setting, no rule.
Needs: factory.line (.claude/hooks/factory.py); said when it is missing.
Cost every session: 0 at start, 0 hook runs, 0 model calls; a look is 1 GitHub call per 100 tickets and 1 per ticket.
Measured: not measured (its selftest runs on tickets in a folder; no ledger on GitHub has been read with it yet).
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> list:
    settings_merge.place(G / "kits", repo, "hookkit.py")
    said = [f"command    {settings_merge.place(HERE, repo, 'factory_mirror.py')}"]
    if not (Path(repo) / ".claude" / "hooks" / "factory.py").is_file():
        said.append("missing    .claude/hooks/factory.py: install kits/loom/factory/factory.line (the `factory` stack has it)")
    return said


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    said = install(repo)                                      # twice: the same files, nothing else
    copied = repo / ".claude" / "hooks" / "factory_mirror.py"
    bad += ["factory_mirror.py is not the piece's"] * (copied.read_bytes() != (HERE / "factory_mirror.py").read_bytes())
    bad += ["a repo without factory.line was not told"] * (not any(line.startswith("missing") for line in said))
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    settings_merge.place(HERE.parent / "factory.line", repo, "factory.py")
    bad += ["a repo with factory.line was told it is missing"] * any(line.startswith("missing") for line in install(repo))
    for where, tool in (("the piece's", HERE / "factory_mirror.py"), ("the installed", copied)):      # the copy works on its own
        ran = subprocess.run([sys.executable, "-B", str(tool), "--selftest"], capture_output=True, text=True)
        bad += [f"{where} factory_mirror.py selftest: {(ran.stdout + ran.stderr).strip()[-400:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("factory.mirror FAILED" if bad else "factory.mirror OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    for line in install(settings_merge.repo_arg(sys.argv[1:], __doc__)):
        print(line)
