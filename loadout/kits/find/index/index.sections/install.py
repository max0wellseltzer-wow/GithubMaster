"""index.sections: Pages the best-matching section of memory into a prompt, from an index of headings built by code.

Card 025 (child indram). The hook is index_sections.py beside this file, built on loadout/kits/hookkit.py; its
selftest is the proof. Cost every session: one hook run a prompt, at most 1,500 tokens added. Measured: not measured.

    python -B install.py <repo>          copies index_sections.py, hookkit.py and recall.pack's pack.py to .claude/hooks/, wires UserPromptSubmit
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "index_sections.py", {'UserPromptSubmit': ''}, "--hook")
    settings_merge.place(settings_merge.find_piece("recall.pack"), repo, "pack.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("index.sections installed")
