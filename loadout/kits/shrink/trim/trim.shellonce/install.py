"""trim.shellonce: Replaces a file read again through the shell, unchanged, with one line.

Card 031 (F1, F2; hashes by card 023). The hook is trim_shellonce.py beside this file, built on
loadout/kits/hookkit.py; its selftest is the proof. Cost every session: one hook run a shell call. Measured: not measured.

    python -B install.py <repo>          copies trim_shellonce.py, hookkit.py, index.chunks' chunks.py and chunk_store.py to .claude/hooks/,
                                         wires PostToolUse (Bash|PowerShell) and SessionStart (compact|clear)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "trim_shellonce.py", {'PostToolUse': 'Bash|PowerShell', 'SessionStart': 'compact|clear'}, "--hook")
    settings_merge.place(settings_merge.find_piece("index.chunks"), repo, "chunks.py")
    settings_merge.place(settings_merge.find_piece("index.chunk"), repo, "chunk_store.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("trim.shellonce installed")
