"""route.hands: the simple jobs Claude does in many turns (replace, move, bump, tidy, tables, counts, data) are one command done by code: checked, all or nothing, undoable.

    python <GithubMaster>/loadout/kits/reflex/route/route.hands/install.py <repo>

Why: Max, 2026-12-25: "craft software that will do many many of claudes more simple or easy to understand jobs for
claude seamlessly and in foolproof ways ... no claude usage or almost no claude usage". What a session costs is its
round trips, each of which reads the whole context again; a rename over 12 files by Edit is a search, 12 reads and 12
edits, and here it is one call, or none when a person types it as `do: replace old new`.
Copies route_hands.py, hands_desk.py, hands_jobs.py, hands_code.py, hands_move.py and kits/hookkit.py to .claude/hooks/
and wires three hooks: UserPromptSubmit (answers `do:` prompts by code), SessionStart (startup: one fixed line that
names the command) and PostToolUse (Edit: names the command once, when the same edit is made in a second file).
Cost every session: that line at start (under 330 bytes); one small hook process per prompt and per Edit.
Measured: not on the bench. Its selftest runs every chore and every refusal, and undoes each write byte for byte.
Stacks on anything: a chore asks the workspace's own PreToolUse guards before it writes. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

PARTS = ("hands_desk.py", "hands_jobs.py", "hands_code.py", "hands_move.py")


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, *PARTS)            # before the hook that needs them is wired
    settings_merge.kit(HERE, repo, "route_hands.py", {"UserPromptSubmit": "", "SessionStart": "startup", "PostToolUse": "Edit"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print('route.hands installed. In a new session type: do: list')
