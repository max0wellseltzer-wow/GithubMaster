"""index.prefix: lists up to 8 known names that start with the letters typed, by binary search over a sorted names file.

Card 185, bred from index.sugram x skills-index (graft): a sorted prefix table gives name completion in one lookup.

    python -B install.py <repo>          copies prefix.py and hookkit.py to .claude/hooks/; safe to run twice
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
    settings_merge.place(HERE, Path(repo), "prefix.py")
    settings_merge.place(G / "kits", Path(repo), "hookkit.py")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    bad += ["prefix.py was not copied"] * (not (hooks / "prefix.py").is_file())
    bad += ["hookkit.py was not copied"] * (not (hooks / "hookkit.py").is_file())
    ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "prefix.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"installed copy failed: {ran.stdout.strip()[-120:]}"] * (ran.returncode != 0)
    print("\n".join("  " + item for item in bad))
    print("INDEX PREFIX INSTALL FAILED" if bad else "INDEX PREFIX INSTALL OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.prefix installed")
