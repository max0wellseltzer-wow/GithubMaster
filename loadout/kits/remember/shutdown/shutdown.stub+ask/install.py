"""shutdown.stub, plus one question at Stop: name what is open before leaving work uncommitted.

    python "<GithubMaster>/loadout/kits/remember/shutdown/shutdown.stub+ask/install.py" <repo>

Installs shutdown.stub first (the stub written at SessionEnd and PreCompact, shown once at the next fresh
start), then wires the same hook with --ask at Stop. When files are left uncommitted and the reply that ends
the turn has no RESULT / FILES / OPEN / Next line, the session is sent back once to write an OPEN line and a
Next line, or to commit. The stub is built from those lines, so it says what the session meant, not only what
git saw. Once per session, and never on a turn already sent back, so it cannot loop. What it reads and when:
shutdown.stub/shutdown_stub.py's docstring. Stacks on anything. Safe to run again.
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def base():
    spec = importlib.util.spec_from_file_location("shutdown_stub_base", G / "kits/remember/shutdown/shutdown.stub/install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    stub = base()
    stub.install(repo)
    settings_merge.merge(repo, {"Stop": [{"hooks": [{"type": "command", "command": stub.HOOK + " --ask"}]}]})


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit("usage: install.py <repo>")
    install(Path(sys.argv[1]))
    print("shutdown.stub+ask installed")
