"""recall.edges: Orders a packed bundle with the best passages first and last, the single best at both ends.

Card 028 (S6; child edgecus). Copies edges.py and recall.pack's pack.py to .claude/hooks/ (no hook, no setting).
Cost every session: 0 at start; one passage repeated when used. Measured: not measured.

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
    settings_merge.place(HERE, repo, "edges.py")
    settings_merge.place(settings_merge.find_piece("recall.pack"), repo, "pack.py")


def selftest() -> int:
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    tool = repo / ".claude" / "hooks" / "edges.py"
    bad = [f"{n} not copied" for n in ("edges.py", "pack.py") if not (tool.parent / n).is_file()]
    if not bad:
        got = subprocess.run([sys.executable, "-S", "-B", str(tool), "cache reads", "--ranked"], capture_output=True, text=True,
                             input="Cache reads alpha.\n\nCache reads bravo extra.\n\nCache reads charlie more words.").stdout
        bad += ["installed copy does not put the best at both ends"] * (got.count("Cache reads alpha.") != 2)
    for item in bad:
        print("  " + item)
    print("recall.edges FAILED" if bad else "recall.edges OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.edges installed")
