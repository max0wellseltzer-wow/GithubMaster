"""dupes.hooks: nothing to install into a repo's settings; run the check. `python install.py <repo>` runs it with --fix.

    python install.py <repo>
    python install.py --selftest
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"), "--selftest"]))
    sys.exit(subprocess.call([sys.executable, str(HERE / "dupes_hooks.py"), sys.argv[1], "--fix"]))
