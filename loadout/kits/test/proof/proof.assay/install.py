"""proof.assay: Re-checks three random cited path:line marks of an answer and prints how many quoted texts are really there.

    python -B install.py <repo>          copies assay.py to <repo>/.claude/hooks/; writes nothing else
    python -B install.py --selftest      proves the copy on a temp folder; exit 0 means it works

Why: card 106 (bred from `assayer` x `ledger.grades`). Run `python -S -B .claude/hooks/assay.py ANSWER` from the repo.
Cost every session: 0 at start; three file reads a run. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "assay.py"


def install(repo: Path) -> None:
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder")
    settings_merge.place(HERE, repo, SCRIPT)


def selftest() -> int:
    ran = subprocess.run([sys.executable, "-S", "-B", str(HERE / SCRIPT), "--selftest"], capture_output=True, text=True)
    bad = [f"the tool's own selftest failed: {ran.stdout[-200:]}"] * (ran.returncode != 0)
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        install(repo)
        install(repo)
        bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / SCRIPT).is_file())
    for item in bad:
        print("  " + item)
    print("proof.assay FAILED" if bad else "proof.assay OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("proof.assay installed")
