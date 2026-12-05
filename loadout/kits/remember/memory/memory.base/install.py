"""Give a repo a long-term memory: dated notes sorted by type, added and replaced, never edited.

    python <GithubMaster>/loadout/kits/remember/memory/memory.base/install.py <repo>

Copies memory.py to .claude/hooks/ (the command, the SessionStart print and the edit guard: see its
docstring) and writes config/memory-types.txt, which sessions cannot edit.

Types: working (short-term), events, facts, procedures, decisions, failures, glossary, and drafts (the one
malleable folder). Each gets memory/<type>/ unless the repo already has a folder for that kind of note
(EXISTING below): then the type points at that folder, because a second decisions folder beside the first
is the duplicate this preset exists to prevent. A type already in the file is kept. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

TYPES = ["working", "events", "facts", "procedures", "decisions", "failures", "glossary", "drafts"]
EXISTING = {"decisions": "docs/50-decisions", "events": "docs/80-sessions/handoffs", "procedures": "docs/20-how-to"}
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/memory.py"'
FILE = "config/memory-types.txt"


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "memory.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "memory.py", dest)
    target = repo / FILE
    have = {line.split("=")[0].strip() for line in (target.read_text(encoding="utf-8").splitlines()
                                                    if target.is_file() else []) if "=" in line}
    lines = [f"{name} = {EXISTING[name] if (repo / EXISTING.get(name, '?')).is_dir() else 'memory/' + name}"
             for name in TYPES if name not in have]
    settings_merge.append_lines(target, lines, f"# type = folder. {settings_merge.owner()} adds a type; sessions cannot edit this file.")
    settings_merge.append_lines(repo / "config" / "do-not-edit.txt", [FILE])
    settings_merge.allow_new(repo, ["memory/*", FILE], "memory.base")
    settings_merge.merge(repo, {
        # no SessionStart line (Max, 2026-12-05): it told every session to write notes nobody asked for
        "PreToolUse": [{"matcher": "Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
    }, [f"Edit({FILE})", f"Write({FILE})"])


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.base installed")
