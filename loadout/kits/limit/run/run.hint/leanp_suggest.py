"""UserPromptSubmit hook: when Max asks a one-line lookup question, the session is told leanp can answer it
cheaply. Installed by run.hint as .claude/hooks/leanp_suggest.py. Standard library only.

A lookup: one line, at most LONG characters, that starts with a lookup word (where, which, what, how many, ...)
or ends with `?`, and names no change (fix, add, build, ...). The hook only adds one line of context; the
session decides. Anything it does not understand: it prints nothing and exits 0.

    python leanp_suggest.py --selftest
"""

from __future__ import annotations

import json
import re
import sys

LONG = 160
LOOKUP = re.compile(r"^\s*(where|which|what|who|when|how many|how much|is there|does|do we|list|find|show me)\b", re.I)
CHANGE = re.compile(r"\b(fix|add|build|make|write|change|edit|remove|delete|rename|refactor|implement|commit|push|"
                    r"install|run|test|create|update|move)\b", re.I)
TIP = ("leanp tip: this looks like a one-line lookup. A cheap separate session (haiku, effort low, thinking off) "
       "can answer it instead of reading files here: "
       "python \"$CLAUDE_PROJECT_DIR/.claude/bin/leanp.py\" --read \"<the question>\" (prints the answer). "
       "Use it when the answer does not need this conversation's context.")


def lookup(prompt: str) -> bool:
    text = prompt.strip()
    if not text or "\n" in text or len(text) > LONG or text.startswith("/"):
        return False
    return bool(LOOKUP.match(text) or text.endswith("?")) and not CHANGE.search(text)


def selftest() -> int:
    yes = ["where is the gate's LIMIT set?", "which hook waits an hour", "how many kits are there?",
           "what does trim.pointer do?"]
    no = ["fix the gate", "add a test for leanp?", "/clear", "where is X?\nand then also Y", "x" * 200 + "?",
          "the build is slow, make it faster", "thanks"]
    bad = [p for p in yes if not lookup(p)] + [p for p in no if lookup(p)]
    print("LEANP SUGGEST FAILED: " + "; ".join(repr(b[:40]) for b in bad) if bad else
          f"LEANP SUGGEST OK ({len(yes)} lookups told, {len(no)} others not)")
    return 1 if bad else 0


def main() -> int:
    if sys.argv[1:2] == ["--selftest"]:
        return selftest()
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0
    if isinstance(event, dict) and lookup(str(event.get("prompt") or "")):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": TIP}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
