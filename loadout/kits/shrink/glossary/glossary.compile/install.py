"""A short code for each long string this repo's tool outputs keep repeating, told once at the start, used after.

    python <GithubMaster>/loadout/kits/shrink/glossary/glossary.compile/install.py <repo>

Copies glossary.py and compact.drop's compact_drop.py (its tool-result reader) to .claude/hooks/ and adds it as a
SessionStart hook (each start: the glossary told, and at a first start compiled again from the repo's transcripts
into .claude/glossary.md) and a PostToolUse hook on Bash and PowerShell (each long string in the output given its
code). It changes what the session reads, never what runs; a file's text (cat, git diff...) is never coded. One hook
process after every shell call; no tokens unless it acts, and then fewer. Stacks on anything: trim.pointer,
trim.novel and trim.paths included (trim.paths makes paths relative, and a relative path is short, so fewer get a
code). Safe to run again. """

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/glossary.py"'


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "glossary.py")
    settings_merge.place(HERE.parents[2] / "remember" / "compact" / "compact.drop", repo, "compact_drop.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(Path(repo).resolve(), {
        "SessionStart": [{"hooks": hook}],
        "PostToolUse": [{"matcher": "Bash|PowerShell", "hooks": hook}],
    })


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("glossary.compile installed")
