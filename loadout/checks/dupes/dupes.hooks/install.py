"""dupes.hooks: nothing to add to a repo's settings; run the check. `python install.py <repo>` leaves the script in the
repo's .claude/hooks/ and runs it with --fix.

    python install.py <repo>
    python install.py --selftest
The usage lines stay indented under this line: Python 3.13 strips an indent every line after the first shares.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> int:
    # the script stays in the repo: until now nothing was copied, so no session had it to run when a hook ran twice
    settings_merge.place(HERE, repo, "dupes_hooks.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")
    return subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"), str(repo), "--fix"])


def selftest() -> int:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        if install(Path(tmp)) or not (Path(tmp) / ".claude" / "hooks" / "dupes_hooks.py").is_file():
            print("DUPES.HOOKS INSTALL FAILED: the script is not in the repo")
            return 1
    return subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"), "--selftest"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
