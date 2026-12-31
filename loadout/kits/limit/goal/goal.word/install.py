"""One-word starts: type `deep` (or batch, plan, review, away) alone and the session follows that type's steps and asks for one goal.

    python <GithubMaster>/loadout/kits/limit/goal/goal.word/install.py <repo>

A UserPromptSubmit hook. The types are read at install from loadout/presets/experiments/rhythm/*.json (name,
what it is for, its steps) into .claude/hooks/session_types.json. Any other prompt: the hook prints nothing.
Limit, in plain words: a hook cannot change settings mid-session, so the preset's pieces and limits are NOT
applied by typing the word; the steps are said to the model for this session and the choice is written to
.claude/session-type.txt. For the limits too, run `presetGHM.py apply <type> <repo>` and start a new session.
Stacks on anything. Safe to run again.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/goal_word.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "goal_word.py", dest / "goal_word.py")
    table = {}
    for f in sorted((G / "presets" / "experiments" / "rhythm").glob("*.json")):
        p = json.loads(f.read_text(encoding="utf-8"))
        table[p["name"].lower()] = {"for": p.get("for", ""), "workflow": p.get("workflow", [])}
    if not table:                               # moved or packed presets left an empty table, and nothing said so (2026-12-24)
        raise SystemExit("goal.word: no session types in loadout/presets/experiments/rhythm/, so its words would switch nothing")
    (dest / "session_types.json").write_text(json.dumps(table, indent=1), encoding="utf-8")
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("goal.word installed")
