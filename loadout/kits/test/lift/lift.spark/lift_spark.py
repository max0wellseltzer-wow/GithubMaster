"""lift.spark: the five SPARK standing behaviours, read once at session start from spark.md beside this script.

    SessionStart hook:  python -S -B .claude/hooks/lift_spark.py --hook      (startup, clear, compact)
    python lift_spark.py --selftest

Text only. Prints spark.md (1,850 bytes) as context at startup, /clear and compaction, so the cache pays for it once.
Silent on resume, or if spark.md is missing.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402


def reply(ev: dict, text: str | None = None) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") not in (None, "startup", "clear", "compact"):
        return None
    try:
        text = text if text is not None else (HERE / "spark.md").read_text(encoding="utf-8")
    except OSError:
        return None
    return kit.context("SessionStart", text.strip()) if text.strip() else None


def selftest() -> int:
    real = (HERE / "spark.md").read_text(encoding="utf-8")
    got = reply({"hook_event_name": "SessionStart", "source": "startup"})
    shown = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad = ["startup did not show the five behaviours"] * (not all(f"\n{n}. " in "\n" + shown for n in "12345"))
    bad += ["text is not the file's"] * (shown != real.strip())
    bad += ["spoke on resume"] * (reply({"hook_event_name": "SessionStart", "source": "resume"}) is not None)
    bad += ["spoke on a prompt"] * (reply({"hook_event_name": "UserPromptSubmit"}) is not None)
    bad += ["spoke with an empty text"] * (reply({"hook_event_name": "SessionStart"}, "  ") is not None)
    bad += ["text is over 2,000 bytes"] * (len(real.encode("utf-8")) > 2000)
    return kit.report("lift.spark", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
