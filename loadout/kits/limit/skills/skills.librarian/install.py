"""skills.librarian: At session start names three skills found by the brain repo's find.py on the repo's purpose line.

Card 080, bred from language assignment 12; nearest neighbour skills.base (a list kept by hand), the delta being found,
not listed. Why: a fixed list goes stale. It runs find.py (BRAIN_REPO, ../brain or ~/brain) on README's first prose
line and tells three names; the same README gives the same names. It says REFUSED, loudly, where the brain repo is not
cloned. Cost every session: three lines at start, one find.py run.
Measured: not measured.

    python -B install.py <repo>          adds; safe to run twice
    python -B install.py --selftest      proves it
"""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "skills_librarian.py", {'SessionStart': 'startup|clear'}, "--hook")


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    bad += ["script not copied"] * (not (repo / ".claude" / "hooks" / "skills_librarian.py").is_file())
    s = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
    bad += ["hook not wired once"] * (s.count("skills_librarian.py") != 1)
    done = subprocess.run([sys.executable, "-B", str(HERE / "skills_librarian.py"), "--selftest"], capture_output=True, text=True)
    bad += ["script selftest failed: " + done.stdout[-200:]] * (done.returncode != 0)
    for item in bad:
        print("  " + item)
    print("skills.librarian FAILED" if bad else "skills.librarian OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("skills.librarian installed")
