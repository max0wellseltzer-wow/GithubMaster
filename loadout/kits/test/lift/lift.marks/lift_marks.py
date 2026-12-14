"""A card or handoff line says how it is known (`saw`, `recall`, `did`); a `did` with no receipt number is refused.

    PreToolUse hook (Write|Edit|MultiEdit):  python -S -B .claude/hooks/lift_marks.py --hook
    python lift_marks.py check FILE        prints each bad line, exit 1 on any
    python lift_marks.py --selftest

Judges only files whose name holds handoff, card, packet or brief. A line with the proof word `did` (or `saw`) must
carry exactly one receipt `@N`; `recall` and the others need none. Core only: it checks the form, not that @N is true
(lift.cage does that against the log).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAMES = re.compile(r"handoff|card|packet|brief", re.I)
NEEDS = re.compile(r"\b(did|saw)\b")


def bad_lines(text: str) -> list[str]:
    return [x.strip() for x in text.splitlines()
            if NEEDS.search(x) and len(re.findall(r"@\d+\b", x)) != 1]


def reply(ev: dict) -> dict | None:
    ask = ev.get("tool_input") or {}
    path = str(ask.get("file_path") or "")
    if ev.get("hook_event_name") != "PreToolUse" or not NAMES.search(Path(path).name):
        return None
    text = "\n".join(str(e.get("new_string", "")) for e in ask.get("edits") or [] if isinstance(e, dict))
    text += str(ask.get("content") or "") + str(ask.get("new_string") or "")
    found = bad_lines(text)
    if not found:
        return None
    return kit.deny(f"[marks] {len(found)} line(s) say did/saw with no single receipt @N, e.g. \"{found[0][:80]}\". "
                    "Add the receipt number, or word it as recall.")


def selftest() -> int:
    ev = lambda path, **kw: {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"file_path": path, **kw}}
    bad = []
    bad += ["refused a true card"] * (reply(ev("docs/handoff.md", content="- tests pass: saw @3\n- fixed login: did @4\n- maybe slow: recall\n")) is not None)
    bad += ["let a bare did pass"] * (reply(ev("docs/handoff.md", content="- fixed login: did\n")) is None)
    bad += ["two receipts passed"] * (reply(ev("card.md", new_string="we did it @1 @2")) is None)
    bad += ["spoke on other file"] * (reply(ev("src/app.py", content="did it")) is not None)
    bad += ["edits unseen"] * (reply(ev("packet.md", edits=[{"new_string": "I did the thing"}])) is None)
    bad += ["check form"] * (bad_lines("a saw @1\nb did\n") != ["b did"])
    return kit.report("LIFT MARKS", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"] and len(sys.argv) == 3:
        found = bad_lines(Path(sys.argv[2]).read_text(encoding="utf-8"))
        print("\n".join(found) or "ok")
        sys.exit(1 if found else 0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
