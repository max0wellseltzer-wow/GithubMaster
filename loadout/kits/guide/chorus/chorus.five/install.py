"""chorus.five: Haiku helps by itself in five ways that share one page, one daily limit and one off switch.

A new or compacted session is told where the work stopped (with a haiku of it), a trouble you describe gets the piece made for it,
a correction becomes a rule, a command that keeps failing gets fresh eyes, and what a reply left out is brought back.

Why: Max, 2026-12-26: "let us automate the haiku calls in a really cool and harmonious and inspirational set of ways".
`ghm "<words>"` asks Haiku only when someone types it; these five notice the moment themselves.
Cost every session: 0 bytes at start; one hook run at start, per prompt, per failed shell command and per stop. A voice
that spoke adds one line of at most 900 characters to the next prompt. The calls are Haiku's, in the background, until
25 cents a day are spent over all folders; `ghm haiku` prints today's number and price.
Measured (2026-12-26, workshop/research/2026-12-26_ghm-on-ghm/): one call is one request with about 550 tokens of Claude
Code's own around it. Fixed words, no call: 21 of 2,002 ordinary prompts woke hint or lesson, 472 held two asks.
`ghm haiku try` puts cases.json to Haiku for real and prints right answers, seconds and dollars. Not measured: whether a
session goes better for it.
The hook is chorus_five.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies chorus_five.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "chorus_five.py", {"SessionStart": "startup|clear|compact", "UserPromptSubmit": "",
                                                      "PostToolUseFailure": "Bash|PowerShell", "Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("chorus.five installed: Haiku helps by itself here (ghm haiku: today's calls; ghm haiku off: none at all)")
