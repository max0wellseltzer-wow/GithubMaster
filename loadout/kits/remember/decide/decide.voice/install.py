"""decide.voice: keeps the audience's own words (pain, dream, doubt) and scores copy against them.

Why: Max's notes of 2026-12-02 (the shipping video): the research step finds "the type of language that my audience
uses, because when you're actually repeating your audience's language back to them, it resonates more": who buys,
their pains, their dream outcomes, their doubts. Research read once in a plan is gone two sessions later. This keeps
it in a file, word for word, and measures whether the copy says it back.
What it adds: decide_voice.py and hookkit.py in .claude/hooks/; a UserPromptSubmit hook; docs/voice.md allowed as new.
Cost every session: 0 bytes at start; ~100 bytes on a `voice:` prompt, ~250 once a session on a prompt that asks for
copy when docs/voice.md holds something, silent otherwise. Measured: not measured.

    python -B install.py <repo>          copies decide_voice.py and hookkit.py to .claude/hooks/, wires the hook
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "decide_voice.py", {"UserPromptSubmit": ""}, "--hook")
    settings_merge.allow_new(repo, ["docs/voice.md"], "decide.voice")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("decide.voice installed")
