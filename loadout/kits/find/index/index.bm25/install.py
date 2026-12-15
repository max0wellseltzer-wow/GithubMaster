"""index.bm25: ranks the sections of the markdown notes by BM25 for a query, where index.words lists them unranked.

Card 183, bred from index.words x information-retrieval-scientist (heterosis): ranked hits where words gives a list.

    python -B install.py <repo>          copies bm25.py to .claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

No hook: nothing runs until someone asks. Cost every session: 0 at start; one run per query. Measured: not measured.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "bm25.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    copy = repo / ".claude" / "hooks" / "bm25.py"
    bad += ["bm25.py was not copied"] * (not copy.is_file())
    ran = subprocess.run([sys.executable, "-S", "-B", str(copy), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy failed: {ran.stdout.strip()[-120:]}"] * (ran.returncode != 0)
    print("\n".join("  " + item for item in bad))
    print("INDEX BM25 INSTALL FAILED" if bad else "INDEX BM25 INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.bm25 installed")
