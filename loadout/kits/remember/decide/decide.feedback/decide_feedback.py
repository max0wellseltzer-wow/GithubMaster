"""decide.feedback: feedback from people is logged, shown open at start, and closed when fixed.

    UserPromptSubmit hook:  python -S -B .claude/hooks/decide_feedback.py --hook   `feedback: <what they said>`, `fixed: <n>`
    SessionStart hook:      python -S -B .claude/hooks/decide_feedback.py --hook   startup|clear: open count, oldest three
    python decide_feedback.py --selftest

Ship the MVP, then build from what people say. A prompt `feedback: <text>` (optionally `feedback: <who> | <text>`)
appends an open item to docs/feedback.md; `fixed: 2` closes the second open one, dated. A new session is told how
many are open and the oldest three, so the next round of work starts from the market, not from taste. Silent when
nothing is open. docs/feedback.md is tracked: the owner commits it.
"""

from __future__ import annotations

import datetime
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("docs") / "feedback.md"
OPEN = "- [ ] "


def reply(ev: dict) -> dict | None:
    path, day = kit.root(ev) / FILE, datetime.date.today().isoformat()
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    opened = [n for n, x in enumerate(lines) if x.startswith(OPEN)]
    if ev.get("hook_event_name") == "SessionStart":
        if not opened:
            return None
        shown = "\n".join("  " + lines[n][len(OPEN):] for n in opened[:3])
        return kit.context("SessionStart", f"[decide.feedback] {len(opened)} open in {FILE.as_posix()}, oldest first:\n"
                           f"{shown}\nClose one with a prompt `fixed: <n>` once it is shipped.")
    text = kit.prompt(ev).strip()
    fixed = re.match(r"fixed:\s*(\d+)\s*$", text, re.I)
    if fixed:
        n = int(fixed.group(1))
        if not 1 <= n <= len(opened):
            return kit.context("UserPromptSubmit", f"[decide.feedback] no open item {n}: {len(opened)} open.")
        at = opened[n - 1]
        lines[at] = "- [x] " + lines[at][len(OPEN):] + f" (fixed {day})"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", errors="replace")
        return kit.context("UserPromptSubmit", f"[decide.feedback] closed: {lines[at][6:]}")
    if not text.lower().startswith("feedback:") or not text[9:].strip():
        return None
    who, _, said = text[9:].partition("|")
    item = f"{' '.join(said.split())} (from {who.strip()}, {day})" if said.strip() else f"{' '.join(who.split())} ({day})"
    path.parent.mkdir(parents=True, exist_ok=True)
    if not lines:
        lines = ["# Feedback", "", "What people said, oldest first. Open items are the next round of work.", ""]
    path.write_text("\n".join(lines + [OPEN + item]) + "\n", encoding="utf-8", errors="replace")      # half an emoji: "?", not a crash
    return kit.context("UserPromptSubmit", f"[decide.feedback] logged as open item {len(opened) + 1}: {item}")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    say = lambda text: str(reply(ev("UserPromptSubmit", prompt=text)))
    bad = ["spoke at start with nothing open"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on a plain prompt"] * (reply(ev("UserPromptSubmit", prompt="fix the header")) is not None)
    bad += ["did not log"] * ("open item 1" not in say("feedback: Sam | the band covers his face"))
    for text in ("feedback: the cursor glow is distracting", "feedback: what does it sell?", "feedback: price?"):
        say(text)
    start = str(reply(ev("SessionStart")))
    bad += ["start wrong"] * (not ("4 open" in start and "from Sam" in start and "price?" not in start))
    bad += ["did not close"] * ("closed: the cursor glow" not in say("fixed: 2"))
    bad += ["closed a missing one"] * ("no open item 9" not in say("fixed: 9"))
    body = (top / FILE).read_text(encoding="utf-8")
    bad += ["file wrong"] * (body.count("- [ ] ") != 3 or "- [x] the cursor glow is distracting" not in body)
    return kit.report("decide.feedback", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
