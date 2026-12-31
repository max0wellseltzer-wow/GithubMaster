"""scope.onething: holds the one thing a build must do well, and tells it to every new session.

    UserPromptSubmit hook:  python -S -B .claude/hooks/scope_onething.py --hook
    SessionStart hook:      python -S -B .claude/hooks/scope_onething.py --hook     startup|clear
    python scope_onething.py --selftest

`one: <the one thing>` sets it (kept in the git folder, never tracked); `one:` alone shows it; `one: clear` drops it.
A new session, also after /clear, is told the one thing once, at start, and what to do with an ask that does not serve
it: say so in a line and offer docs/later.md. It refuses nothing. Silent when none is set. (Until 2026-12-24 a word list
also answered "also add", "can you also"...: on real prompts it was wrong more often than right.)
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "scope-onething.json"
KEEP = "A new feature that does not serve it: say so in one line and offer to note it in docs/later.md instead."


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    held = kit.load(top, STATE)
    if ev.get("hook_event_name") == "SessionStart":
        return kit.context("SessionStart", f"[scope.onething] The one thing this build must do well: {held['one']}. {KEEP}"
                           ) if held.get("one") else None
    text = kit.prompt(ev).strip()
    if not text.lower().startswith("one:"):
        return None
    thing = " ".join(text[4:].split())
    if not thing:
        return kit.context("UserPromptSubmit", f"[scope.onething] The one thing held now: {held.get('one') or '(none)'}")
    if thing.lower() == "clear":
        kit.save(top, STATE, {})
        return kit.context("UserPromptSubmit", "[scope.onething] cleared: no one thing is held now.")
    kit.save(top, STATE, {"one": thing})
    return kit.context("UserPromptSubmit", f"[scope.onething] held: {thing}. Build that first; the rest waits. {KEEP}")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    say = lambda text: (reply(ev("UserPromptSubmit", prompt=text)) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["spoke at start with none held"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke with none held"] * bool(say("can it also do payments"))
    bad += ["did not hold"] * ("held: let runners reserve a band" not in say("one:  let runners reserve a band"))
    bad += ["start did not say it"] * ("reserve a band" not in str(reply(ev("SessionStart"))))
    first, second = say("great, while you're at it add a blog"), say("Can it also track sleep?")
    # 2026-12-24: the word list named 5 of 7 ordinary asks and 3 of 10 real additions, so it is gone
    bad += ["spoke on an ordinary ask"] * any(map(bool, (first, second, say("can you also run the tests?"), say("fix the test and also rename the helper"))))
    bad += ["`one:` alone did not say what is held"] * ("reserve a band" not in say("one:"))
    bad += ["spoke on a plain prompt"] * bool(say("make the button bigger"))
    bad += ["did not clear"] * ("cleared" not in say("one: clear") or reply(ev("SessionStart")) is not None)
    return kit.report("scope.onething", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
