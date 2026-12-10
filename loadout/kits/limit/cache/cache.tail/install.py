"""cache.tail: One UserPromptSubmit place where other pieces drop changing text, best item last, capped at 1500 tokens.

Card 015: one place for changing text, shown with the prompt, capped at 1,500 tokens. Cost 0 at start. Measured: not measured. The script's docstring says why and what is not built.
The hook itself is cache_tail.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies cache_tail.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_tail.py", {'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.tail installed")
