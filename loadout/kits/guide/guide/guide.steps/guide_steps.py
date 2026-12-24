"""A prompt that asks how to do something is told to answer as exact numbered steps.

    UserPromptSubmit hook:  python -S -B .claude/hooks/guide_steps.py
    python guide_steps.py --selftest

Fires on "how do i", "how to", "how can i", "steps", "set up", "install", "walk me through" (whole phrases,
any case), in the person's own words: a list or a log pasted into a long prompt is not read (hookkit.own_words). Silent
on every other prompt.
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
    return kit.context("UserPromptSubmit", RULE) if ASKS.search(kit.asked(ev)) else None


def selftest() -> int:
    bad = [f"silent on {p!r}" for p in ("How do I deploy?", "walk me through it", "please install x", "set up the db")
           if not reply({"prompt": p})]
    bad += [f"spoke on {p!r}" for p in ("fix the bug", "the installer is broken", "") if reply({"prompt": p})]
    paste = "\n".join(f"{n}. the next steps are listed in the ticket" for n in range(40))
    bad += ["a word in a pasted list fired"] * bool(reply({"prompt": "What do you make of this?\n\n" + paste}))
    bad += ["a how-to asked above a pasted list was missed"] * (not reply({"prompt": "How do I do this?\n\n" + paste}))
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit and wires the hook
    if home.is_file():
        import subprocess, tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("guide_steps.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8") if (repo / ".claude" / "settings.json").is_file() else ""
        bad += ["install did not wire the hook"] * ("guide_steps.py" not in settings)
    bad += ["a how-to phrase inside a longer word fired"] * bool(reply({"prompt": "my installer is broken, reinstalling"}))
    return kit.report("GUIDE STEPS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
