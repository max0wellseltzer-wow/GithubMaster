"""unsaved.push, plus the send-back: when work is still only on this machine at Stop, the session goes on to save it.

    python "<GithubMaster>/loadout/kits/remember/unsaved/unsaved.push+ask/install.py" <repo>

Installs unsaved.push, then adds a second Stop line, `--ask`, beside its `--stop`. When a backup push was refused or a repo has no
remote, the session is sent back once to commit the work and push it to its own branch, or to say why it stays.
Once per session per set, never on a turn already sent back (stop_hook_active), so it cannot loop. Max asked for
the send-back "as a stackable" (2026-12-03). What it reads: unsaved.push/unsaved_push.py's docstring. Costs what
unsaved.push costs, plus one more turn only when work would be lost. Stacks on anything. Safe to run again.
"""

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")


def base():
    spec = importlib.util.spec_from_file_location("unsaved_push_base", G / "kits/remember/unsaved/unsaved.push/install.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install(repo: Path) -> None:
    base().install(Path(repo).resolve(), ask=True)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit("usage: install.py <repo>")
    install(Path(sys.argv[1]))
    print("unsaved.push+ask installed")
