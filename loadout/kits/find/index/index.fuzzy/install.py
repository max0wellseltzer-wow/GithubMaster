"""index.fuzzy: the 3 known names nearest a misspelt word, by edit distance of 2 or less.

Card 186, bred from index.sugram x information-retrieval-scientist (crossover): edit-distance matches catch the typos
that exact grams miss.

    python -B install.py <repo>          copies fuzzy.py and hookkit.py to .claude/hooks/; safe to run twice
    python -B install.py --selftest      proves it on a temp folder; exit 0 means it works

No hook: it runs when asked. Cost every session: 0 at start; one run per call. Measured: not measured.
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
    settings_merge.place(HERE, Path(repo), "fuzzy.py")
    settings_merge.place(G / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += ["fuzzy.py was not copied"] * (not (hooks / "fuzzy.py").is_file())
    bad += ["hookkit.py was not copied"] * (not (hooks / "hookkit.py").is_file())
    ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "fuzzy.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy failed: {ran.stdout.strip()[-120:]}"] * (ran.returncode != 0)
    print("\n".join("  " + item for item in bad))
    print("INDEX FUZZY INSTALL FAILED" if bad else "INDEX FUZZY INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.fuzzy installed")
