"""A file an edit left unparsable (Python, JSON, TOML, JavaScript, shell) or holding a conflict marker is said in the edit's own turn.

    python <GithubMaster>/loadout/kits/test/tests/tests.syntax/install.py <repo>

Copies syntax_check.py to .claude/hooks/ and adds one PostToolUse hook on Edit, Write and MultiEdit. Silent when the
file parses: no tokens. Stacks on tests.autotest (its tests run after a .py edit; this says first whether the file
parses at all). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/syntax_check.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "syntax_check.py")
    settings_merge.merge(Path(repo).resolve(), {
        "PostToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("tests.syntax installed")
