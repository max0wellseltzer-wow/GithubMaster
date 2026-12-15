"""proof.regulator: List required parts missing from a packet folder.

    python <GithubMaster>/loadout/kits/test/proof/proof.regulator/install.py <repo>
    python install.py --selftest

Copies regulator.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/regulator.py PACKET_DIR REQUIRED   REQUIRED is one name or glob a line; prints MISSING lines, exit 1 if any.
Why: card 119 (bred from `regulatory-affairs-scientist` x `packet.receipts`): a packet missing a required part is found when someone reads it; a list of required names or patterns finds it at once. It reads and prints only; the one write is the copy.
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

SCRIPT = "regulator.py"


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
    print("proof.regulator FAILED" if bad else "proof.regulator OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("proof.regulator installed")
