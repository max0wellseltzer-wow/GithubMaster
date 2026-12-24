"""route.reflex: answer an exact read-only phrase ("status", "staged", "unpushed", "today", ...; "shortcuts" lists them all) with
a command's output, no model request; and warn once before a prompt that would rewrite an expired 150k+ cache.

    python <GithubMaster>/loadout/kits/reflex/route/route.reflex/install.py <repo>

Copies reflex.py and kits/hookkit.py to .claude/hooks/ and wires one UserPromptSubmit hook. Writes the default
table .claude/reflexes.json only when it is missing (tracked, the owner edits it; an existing one is never touched).
Cost every session: 0 bytes at start; one small hook process per prompt (49.8 ms median, 40 runs). Measured: not on
the bench; one live `claude -p` check, 2026-12-04: three phrases answered with 0 turns and 0 tokens, against 53,872
tokens for "status" without the hook (reflex.py's docstring has the run). Stacks on anything. Safe to run again.
What it does and refuses: see reflex.py.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.ready(Path(repo).resolve(), ".claude/hooks/reflex.py", ".claude/hooks/hookkit.py",
                         ".claude/reflexes.json")            # all, before the first write
    settings_merge.kit(HERE, repo, "reflex.py", {"UserPromptSubmit": ""}, "--hook")
    table = Path(repo) / ".claude" / "reflexes.json"
    if not (table.exists() or table.is_symlink()):          # a link that points nowhere is not "missing"
        sys.path.insert(0, str(HERE))
        import reflex                                  # the shipped default table lives beside the hook
        table.write_text(json.dumps(reflex.DEFAULT, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.reflex installed")
