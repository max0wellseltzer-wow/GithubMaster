"""claims.carry: Quote a claim together with its limit, or NO LIMIT.

    python <GithubMaster>/loadout/checks/claims/claims.carry/install.py <repo>
    python install.py --selftest

Copies carry.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/carry.py quote ID [config/claims.jsonl]   prints the claim and its limit field, or NO LIMIT.
Why: card 117 (bred from `yes-but-limit-carry` x `ledger.record`): a claim quoted without the limit it was proved under gets over-claimed. It reads and prints only; the one write is the copy.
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

SCRIPT = "carry.py"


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
    print("claims.carry FAILED" if bad else "claims.carry OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.carry installed")
