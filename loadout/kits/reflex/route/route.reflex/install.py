"""route.reflex: answer an exact read-only phrase ("status", "staged", "unpushed", "today", ...; "shortcuts" lists them all) with
a command's output, no model request; and warn once before a prompt that would rewrite an expired 150k+ cache.

    python <GithubMaster>/loadout/kits/reflex/route/route.reflex/install.py <repo>

Copies reflex.py and kits/hookkit.py to .claude/hooks/ and wires one UserPromptSubmit hook. Writes the default
table .claude/reflexes.json only when it is missing (tracked, the owner edits it; an existing one is never touched).
Cost every session: 0 bytes at start; one small hook process per prompt (49.8 ms median, 40 runs). Measured: not on
the bench; one live `claude -p` check, 2026-12-04: three phrases answered with 0 turns and 0 tokens, against 53,872
tokens for "status" without the hook (reflex.py's docstring has the run). Stacks on anything. Safe to run again.
Refuses where route.nerve is wired (that piece runs this same hook; nerve.py's selftest has the case).
What it does and refuses: see reflex.py.
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


# route.nerve's hook: its program or its Python file, named whole (a person's lace-nerve-guard.sh is not it).
NERVE_HOOK = re.compile(r"(?<![\w.-])(?:lace-nerve|nerve\.py)(?![\w.-])")


def install(repo: Path) -> None:
    if not Path(repo).is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    wired = settings_merge.ready(Path(repo).resolve(), ".claude/hooks/reflex.py", ".claude/hooks/hookkit.py",
                                 ".claude/reflexes.json").get("hooks", {}).get("UserPromptSubmit", [])   # all, before the first write
    if any(NERVE_HOOK.search(hook.get("command", "")) for group in wired for hook in group.get("hooks", [])):
        raise SystemExit("REFUSED: route.nerve is wired in this workspace, and it runs this same hook behind its native first "
                         "layer: with both, a phrase is answered twice. Keep route.nerve alone, or take it out first. "
                         "Nothing was written.")
    settings_merge.kit(HERE, repo, "reflex.py", {"UserPromptSubmit": ""}, "--hook")
    table = Path(repo) / ".claude" / "reflexes.json"
    if not (table.exists() or table.is_symlink()):          # a link that points nowhere is not "missing"
        sys.path.insert(0, str(HERE))
        import reflex                                  # the shipped default table lives beside the hook
        table.write_text(json.dumps(reflex.DEFAULT, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("route.reflex installed")
