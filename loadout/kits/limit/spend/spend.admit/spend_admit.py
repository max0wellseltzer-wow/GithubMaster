"""spend.admit: flags a prompt over N bytes and asks Max to confirm; never blocks.

    UserPromptSubmit hook:  python -S -B .claude/hooks/spend_admit.py --hook
    python spend_admit.py --selftest

Card 131 (bred: budget.startgate x mistral-spend-governor). The start gate checks a session; this checks each prompt,
so a huge paste is flagged before the model works on it. The limit is GHM_ADMIT_BYTES (default 20000). Over it the
hook adds one context line telling the session to ask Max to confirm before acting on the paste; it never blocks and
never edits the prompt. Under it, and with a limit that is not a whole number above 0 falling back to the default,
it is silent. Cost every session: 0 at start; one hook run a prompt. Measured: not measured. Standard library only.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

DEFAULT = 20000


def limit() -> int:
    text = os.environ.get("GHM_ADMIT_BYTES", "")
    return int(text) if text.isdigit() and int(text) > 0 else DEFAULT


def reply(ev: dict) -> dict | None:
    size = len(kit.prompt(ev).encode("utf-8"))
    if ev.get("hook_event_name") != "UserPromptSubmit" or size <= limit():
        return None
    return kit.context("UserPromptSubmit", f"[spend.admit] this prompt is {size} bytes (over {limit()}). "
                       "Ask Max to confirm before spending effort on all of it.")


def selftest() -> int:
    ev = lambda text: {"hook_event_name": "UserPromptSubmit", "cwd": str(kit.sandbox()), "prompt": text}
    bad = ["spoke on a short prompt"] * (reply(ev("hello")) is not None)
    big = reply(ev("x" * 20001))
    bad += ["no note on a big prompt"] * (big is None or "20001" not in str(big))
    bad += ["spoke at exactly the limit"] * (reply(ev("x" * 20000)) is not None)
    os.environ["GHM_ADMIT_BYTES"] = "10"
    bad += ["ignored GHM_ADMIT_BYTES"] * (reply(ev("x" * 11)) is None)
    os.environ["GHM_ADMIT_BYTES"] = "junk"
    bad += ["junk limit not defaulted"] * (reply(ev("x" * 100)) is not None)
    bad += ["spoke on another event"] * (reply({"hook_event_name": "Stop", "prompt": "x" * 30000}) is not None)
    return kit.report("spend.admit", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
