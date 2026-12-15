"""recall.pack: Packs the best 1,500 tokens for a question from ranked passages: drops repeats, fills the budget, prints the bundle.

Card 027 (rests on F12 and system 6). Copies pack.py to .claude/hooks/ (no hook, no setting). Cost every session:
0 at start; at most 1,500 tokens when used. Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "pack.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    tool = repo / ".claude" / "hooks" / "pack.py"
    bad = ["pack.py not copied"] * (not tool.is_file())
    if not bad:
        got = subprocess.run([sys.executable, "-S", "-B", str(tool), "cache reads", "--ranked"], input="Cache reads are cheap.\n\nLunch is at noon.",
                             capture_output=True, text=True).stdout
        bad += ["installed copy does not pack"] * (got.strip() != "[1] Cache reads are cheap." and "[1] Cache reads are cheap." not in got)
    for item in bad:
        print("  " + item)
    print("recall.pack FAILED" if bad else "recall.pack OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.pack installed")
