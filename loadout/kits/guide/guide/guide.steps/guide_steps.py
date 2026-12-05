"""A prompt that asks how to do something is told to answer as exact numbered steps.

    UserPromptSubmit hook:  python -S -B .claude/hooks/guide_steps.py
    python guide_steps.py --selftest

Fires on "how do i", "how to", "how can i", "steps", "set up", "install", "walk me through" (whole phrases,
any case). Silent on every other prompt.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

ASKS = re.compile(r"\b(how do i|how to|how can i|steps|set ?up|install|walk me through)\b", re.I)
RULE = ("[guide.steps] Answer as numbered steps. One action per step. Every command exact, in its own code block. "
        "Say where to run it and what the owner should see after.")


def reply(ev: dict) -> dict | None:
    return kit.context("UserPromptSubmit", RULE) if ASKS.search(kit.prompt(ev)) else None


def selftest() -> int:
    bad = [f"silent on {p!r}" for p in ("How do I deploy?", "walk me through it", "please install x", "set up the db")
           if not reply({"prompt": p})]
    bad += [f"spoke on {p!r}" for p in ("fix the bug", "the installer is broken", "") if reply({"prompt": p})]
    return kit.report("GUIDE STEPS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
