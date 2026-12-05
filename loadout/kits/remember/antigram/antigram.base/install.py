"""Give a repo an immune memory: a shell command like one that went wrong here gets that mistake's lesson as context.

    python <GithubMaster>/loadout/kits/remember/antigram/antigram.base/install.py <repo> [--incidents FILE] [--transcripts DIR]

Copies antigram.py to .claude/hooks/, builds .claude/hooks/antigram.json from the incidents file (default:
workshop/bench/incidents.txt of GithubMaster) and the transcripts folder (default: ~/.claude/projects), and adds a
PreToolUse hook on Bash and PowerShell. The hook adds a line of context on a match; it never refuses a call and never
allows one. No transcripts found: every rarity count is 0, so the signatures are weaker, and the install says so.
Safe to run again: the signatures are rebuilt from the same files.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/antigram.py"'
DEFAULT_INCIDENTS = G.parent / "workshop" / "bench" / "incidents.txt"
DEFAULT_TRANSCRIPTS = Path.home() / ".claude" / "projects"


def install(repo: Path, incidents: Path | None = None, transcripts: Path | None = None) -> dict:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "antigram.py", hooks / "antigram.py")
    sys.path.insert(0, str(HERE))
    import antigram  # noqa: E402
    incidents = Path(incidents or DEFAULT_INCIDENTS)
    transcripts = Path(transcripts or DEFAULT_TRANSCRIPTS)
    info = antigram.build(incidents, transcripts, hooks / "antigram.json")
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash|PowerShell",
                                                "hooks": [{"type": "command", "command": HOOK}]}]})
    if not info["corpus_commands"]:
        print("antigram.base: no transcripts found, so every trigram count is 0 and the signatures are weaker")
    return info


if __name__ == "__main__":
    args = sys.argv[1:]
    opt = lambda name: Path(args[args.index(name) + 1]) if name in args else None  # noqa: E731
    result = install(Path(args[0]), opt("--incidents"), opt("--transcripts"))
    print(f"antigram.base installed: {result['signatures']} signatures from {result['shell_incidents']} shell incidents "
          f"({result['other_incidents']} not shell), rarity counted over {result['corpus_commands']} commands")
