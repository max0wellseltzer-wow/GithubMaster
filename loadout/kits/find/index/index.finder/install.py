"""index.finder: One finder over tools, skills, pieces and memory sections, one ranking, with one line at start.

Card 030 (S9; system 9). The hook and finder is index_finder.py beside this file, built on loadout/kits/hookkit.py;
its selftest is the proof. Cost every session: one line at start; one process a lookup. Measured: not measured.

    python -B install.py <repo>          copies index_finder.py, hookkit.py, index.sections' index_sections.py and recall.pack's pack.py
                                         to .claude/hooks/, wires SessionStart (startup, clear)
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "index_finder.py", {'SessionStart': 'startup|clear'}, "--hook")
    settings_merge.place(settings_merge.find_piece("index.sections"), repo, "index_sections.py")
    settings_merge.place(settings_merge.find_piece("recall.pack"), repo, "pack.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.finder installed")
