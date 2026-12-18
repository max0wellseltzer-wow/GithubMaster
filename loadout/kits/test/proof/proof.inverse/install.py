"""proof.inverse: Flip one == per run in a temp copy of a test and count asserts that change the result.

    python <GithubMaster>/loadout/kits/test/proof/proof.inverse/install.py <repo>
    python install.py --selftest

Copies inverse.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/inverse.py TESTFILE   up to 5 flips in a temp copy, 5 test runs; the real file is never written.
Why: card 120 (bred from `adversary-eye` x `claims.tests`): a test that still passes when its claim is false proves nothing; flipping an assert in a copy shows which ones are weak. It reads and prints only; the one write is the copy.
Builds the core only: scripts and plain-assert tests, not pytest fixtures.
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

SCRIPT = "inverse.py"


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
    print("proof.inverse FAILED" if bad else "proof.inverse OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("proof.inverse installed")
