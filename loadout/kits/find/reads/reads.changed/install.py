"""reads.changed: At each new message, name the files this session has seen that someone else changed on disk since its last turn.

Why: Claude Code 2.1.358 tells a session about such a change when it saw the file through `cat` or changed it with Edit, but
not when it saw it through Read, and never after --resume. Asked for a value from the file, Haiku, Sonnet and Opus then
use the old one, without a word (workshop/research/2026-12-24_where-claude-breaks/README.md, 2026-12-25).
Cost every session: nothing at start; one hook run per message, about 50 words of context only when a file changed.
Measured: old value used in 30 of 30 runs without the hook, 0 of 45 with it, all before 2026-12-26, when it stopped naming
files that were only talked about or listed (not run again since; rows `hook:reads.changed` in the runs.jsonl there).
The hook itself is reads_changed.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies reads_changed.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "reads_changed.py", {"UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("reads.changed installed")
