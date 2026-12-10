"""Install junk.sweep (junk_sweep.py): a Grep or Glob into node_modules, .venv, dist, build and the like, and a Read of a minified file or git object, are refused: one sweep pours tens of KB into every later request. Forge's junk piece, ported.

    python -B install.py <repo>

Why: the same words as the docstring of junk_sweep.py; it holds for the session what Forge held as a piece.
Copies junk_sweep.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse on Read, Grep and Glob. Cost every session: nothing read
at start; one hook run per such call; no state. Measured: not measured. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "junk_sweep.py", {'PreToolUse': 'Read|Grep|Glob'}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("junk.sweep installed")
