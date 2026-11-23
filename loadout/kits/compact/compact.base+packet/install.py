"""compact.base, plus a state packet written by code at every Stop and shown at the next session's start.

    python <GithubMaster>/loadout/kits/compact/compact.base+packet/install.py <repo>

After /clear a session knows nothing; a handoff written by a model costs tokens to write and to read, and a
model can leave out the one thing that mattered. packet.py writes the state from the repo itself instead, into
the git folder (never committed), within about 600 tokens, and prints it when the next session starts. What
it holds: packet.py's docstring. Installs compact.base first, whose facts it reuses. Stacks on anything.
Safe to run again.
"""

import importlib.util
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

RUN = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/packet.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    spec = importlib.util.spec_from_file_location("compact_base", HERE.parent / "compact.base" / "install.py")
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    base.install(repo)
    shutil.copyfile(HERE / "packet.py", repo / ".claude" / "hooks" / "packet.py")
    settings_merge.merge(repo, {
        "Stop": [{"hooks": [{"type": "command", "command": RUN + " --write"}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": RUN}]}],
    })


if __name__ == "__main__":
    install(Path(sys.argv[1]))
    print("compact.base+packet installed")
