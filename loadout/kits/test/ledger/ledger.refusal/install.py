"""ledger.refusal: Name the rows dropped or changed between two ledger copies.

    python <GithubMaster>/loadout/kits/test/ledger/ledger.refusal/install.py <repo>
    python install.py --selftest

Copies refusal.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/refusal.py OLD NEW   prints DROPPED id and CHANGED id field; exit 1 if any.
Why: card 118 (bred from `refusal-rows-survival` x `ledger.books`): a ledger copy that silently lost a row hides a refusal; diff cannot tell a moved row from a lost one. It reads and prints only; the one write is the copy.
Cost every session: 0 at start; no hook is wired; one run a question. Stacks on anything. Safe to run again.
Measured: not measured (it changes no session).
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "refusal.py"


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
    print("ledger.refusal FAILED" if bad else "ledger.refusal OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("ledger.refusal installed")
