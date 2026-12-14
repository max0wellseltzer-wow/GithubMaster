"""receipts.pair: Checks that every receipt in a packet has a second artifact behind it, and names the lone stems.

    python -B install.py <repo>          copies receipts_pair.py to <repo>/.claude/hooks/; writes nothing else
    python -B install.py --selftest      proves the copy on a temp folder; exit 0 means it works

Why: card 103 (bred from `receipts-need-a-ledger` x `packet.receipts`). Run it on a packet folder:
`python -S -B .claude/hooks/receipts_pair.py PACKET_DIR`. Cost every session: 0 at start. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

SCRIPT = "receipts_pair.py"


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
    print("receipts.pair FAILED" if bad else "receipts.pair OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("receipts.pair installed")
