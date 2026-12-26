"""chorus.five: Haiku helps by itself in five ways that share one page, one daily limit and one off switch.

A new session is told where the last one stopped (with a haiku of it), a trouble you describe gets the piece made for it,
a correction becomes a rule, a command that failed three times gets fresh eyes, and what a reply left out is brought back.

Why: Max, 2026-12-26: "let us automate the haiku calls in a really cool and harmonious and inspirational set of ways".
`ghm "<words>"` asks Haiku only when someone types it; these five notice the moment themselves.
Cost every session: 0 bytes at start; one hook run at start, per prompt, per failed shell command and per stop. A voice
that spoke adds one line of at most 900 characters to the next prompt. The calls are Haiku's, in the background, at most
20 a day over all folders; `ghm haiku` prints today's number and price.
Measured: fixed words, no call: 16 of 2,002 ordinary prompts woke hint or lesson (situations.router's corpus), 295 held
three asks. The four instructions were read by Haiku in a helper agent on 14 made-up cases, all 14 answered as meant
(2026-12-26, workshop/research/2026-12-26_ghm-on-ghm/). Not measured: whether a session goes better for it.
The hook is chorus_five.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies chorus_five.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "chorus_five.py", {"SessionStart": "startup", "UserPromptSubmit": "",
                                                      "PostToolUseFailure": "Bash|PowerShell", "Stop": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("chorus.five installed: Haiku helps by itself here (ghm haiku: today's calls; ghm haiku off: none at all)")
