"""guard.shutproof: after guard.compose shut a project, `docker compose up` is refused while a password printed in the file would still be used (shutproof.py).

    python <GithubMaster>/loadout/guards/guard/guard.shutproof/install.py <repo>

PreToolUse. Installs guard.compose first (its reader, and the --shut that writes the files this piece checks), then copies
shutproof.py to .claude/hooks/. Safe to run again.
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    spec = importlib.util.spec_from_file_location("guard_compose_install", HERE.parent / "guard.compose" / "install.py")
    beside = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(beside)
    beside.install(repo)
    settings_merge.kit(HERE, repo, "shutproof.py", {"PreToolUse": "Bash|PowerShell"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.shutproof installed")
