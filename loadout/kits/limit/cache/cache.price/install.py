"""cache.price: Say what breaking the warm cache costs before /compact, /model or a tool-list change.

Card 014: says the dollars to rebuild a cold cache before /compact, /model, /mcp. Cost 0 at start. Measured: not measured. The script's docstring says why and what is not built.
The hook itself is cache_price.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies cache_price.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "cache_price.py", {'UserPromptSubmit': ''}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("cache.price installed")
