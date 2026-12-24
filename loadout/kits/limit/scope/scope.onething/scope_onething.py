"""scope.onething: holds the one thing a build must do well, and names a prompt that asks for more than it.

    UserPromptSubmit hook:  python -S -B .claude/hooks/scope_onething.py --hook
    SessionStart hook:      python -S -B .claude/hooks/scope_onething.py --hook     startup|clear
    python scope_onething.py --selftest

`one: <the one thing>` sets it (kept in the git folder, never tracked); `one: clear` drops it. While one is set, a
prompt that adds scope ("also add", "while you're at it", "one more feature", "can it also"...) is answered with the
one thing and a request: say in a line whether the ask serves it; if not, park it in docs/later.md for after the MVP
ships. It refuses nothing. A new session is told the one thing once, at start. Silent when none is set.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "scope-onething.json"
CREEP = re.compile(r"\b(also add|and also|while you'?re at it|one more (feature|thing|page|section)|another feature|"
                   r"can (it|we|you) also|what if it also|add (a|an) (whole|entire|extra)|on top of that|as well as a)\b", re.I)


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    held = kit.load(top, STATE)
    if ev.get("hook_event_name") == "SessionStart":
        return kit.context("SessionStart", f"[scope.onething] The one thing this build must do well: {held['one']}"
                           ) if held.get("one") else None
    text = kit.prompt(ev).strip()
    if text.lower().startswith("one:"):
        thing = " ".join(text[4:].split())
        if not thing:
            return None
        if thing.lower() == "clear":
            kit.save(top, STATE, {})
            return kit.context("UserPromptSubmit", "[scope.onething] cleared: no one thing is held now.")
        kit.save(top, STATE, {"one": thing, "creep": 0})
        return kit.context("UserPromptSubmit", f"[scope.onething] held: {thing}. Build that first; the rest waits.")
    found = CREEP.search(text)
    if not held.get("one") or not found:
        return None
    held["creep"] = int(held.get("creep") or 0) + 1
    kit.save(top, STATE, held)
    return kit.context("UserPromptSubmit",
                       f"[scope.onething] \"{found.group(0)}\" adds scope (ask {held['creep']} this build). The one thing: "
                       f"{held['one']}. Say in one line whether this serves it. If not, add it to docs/later.md and "
                       "build it after the MVP ships and people have used it.")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    say = lambda text: (reply(ev("UserPromptSubmit", prompt=text)) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad = ["spoke at start with none held"] * (reply(ev("SessionStart")) is not None)
    bad += ["named creep with none held"] * bool(say("can it also do payments"))
    bad += ["did not hold"] * ("held: let runners reserve a band" not in say("one:  let runners reserve a band"))
    bad += ["start did not say it"] * ("reserve a band" not in str(reply(ev("SessionStart"))))
    first, second = say("great, while you're at it add a blog"), say("Can it also track sleep?")
    bad += ["missed creep"] * (not ("ask 1" in first and "ask 2" in second and "docs/later.md" in first))
    bad += ["spoke on a plain prompt"] * bool(say("make the button bigger"))
    bad += ["did not clear"] * ("cleared" not in say("one: clear") or reply(ev("SessionStart")) is not None)
    return kit.report("scope.onething", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
