"""compact.base, plus a state packet written by code at every Stop and shown at the next session's start.

    python <GithubMaster>/loadout/kits/compact/compact.base+packet/install.py <repo>

After /clear a session knows nothing; a handoff written by a model costs tokens to write and to read, and a
model can leave out the one thing that mattered. packet.py writes the state from the repo itself instead, into
the git folder (never committed), within about 600 tokens, and prints it when the next session starts. What
it holds: packet.py's docstring. Installs compact.base first, whose facts it reuses. Safe to run again.

An alternative to packet.state, not a layer on it: packet.state reads the transcript (the task as Max typed it,
the files edited, the last test run); this one reads only the repo, and adds what packet.state does not carry:
the newest handoff's OPEN lines and the working memory notes. Its file is ghm-compact-packet.md, so the two never
overwrite each other; a preset names one of them, since both together print two packets at every start.
Retired at the 2026-11-23 merge, brought back the next day on Max's word: "yes more stackables".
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
