"""watch.herald: a session that waits for you and gets no answer says so aloud, once.

The question a reply ends on, and what chorus.five found left open, are spoken after three minutes with no prompt.
Why: a finished or stuck session tells nobody who is not looking at it.
Cost every session: 0 bytes in context; one hook run per prompt and per stop, and one sleeping process while a
question waits. Kokoro is used when this Python has it with its model downloaded, else the computer's own voice.
Measured on 38 reply endings (18 and 14 by its author, 6 from chorus.five): a final question mark is right on 24,
never speaking on 20, always speaking on 18, no false alarm. On the 20 it was not written against, 12, 12 and 8: most
ways of asking without a question mark are missed. Whether anyone comes back sooner is not measured, and no real voice
(Kokoro or the computer's) was run.
The hook is watch_herald.py beside this file, built on loadout/kits/hookkit.py; its selftest is the proof.

    python -B install.py <repo>          copies watch_herald.py, chorus_five.py and hookkit.py to .claude/hooks/
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(LOADOUT / "kits" / "guide" / "chorus" / "chorus.five", repo, "chorus_five.py")
    settings_merge.kit(HERE, repo, "watch_herald.py", {"Stop": "", "UserPromptSubmit": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("watch.herald installed: a question left unanswered for 3 minutes is spoken (GHM_HERALD=off: none)")
