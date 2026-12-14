"""claims.trace: From one wrong claim, list every later claim that cites it, with depth.

    python <GithubMaster>/loadout/checks/claims/claims.trace/install.py <repo>
    python install.py --selftest

Copies trace.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/trace.py ID [config/claims.jsonl]   rows {id, claim, cites:[ids]}; breadth first, prints depth, id, claim.
Why: card 111 (bred from `epidemiologist` x `ledger.refs`): when a claim turns out wrong, the claims built on it must be re-checked, and a grep for the id finds only the direct ones. It reads and prints only; the one write is the copy.
Row format is this piece's own (JSON lines, `cites` list): ledger.refs does not exist as a piece yet. Core only.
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

SCRIPT = "trace.py"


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
    print("claims.trace FAILED" if bad else "claims.trace OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.trace installed")
