"""dupes.hooks: nothing to install into a repo's settings; run the check. `python install.py <repo>` runs it with --fix.

    python install.py <repo>
    python install.py --selftest
The usage lines stay indented under this line: Python 3.13 strips an indent every line after the first shares.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"), "--selftest"]))
    sys.exit(subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"),
                          str(settings_merge.repo_arg(sys.argv[1:], __doc__)), "--fix"]))
