"""caveman.steps' hook: on a prompt that asks how to do something, one line that beats every terse style for that
reply; at each session start, one line that marks what only the person can do. Installed as
.claude/hooks/steps_line.py, on UserPromptSubmit and SessionStart. Standard library only.

Why (2026-11-29): with caveman, the Concise style and a lean preset all saying "short", Max asked "how do I save
it" four times and got file paths back each time, never the clicks. A short style is right for most replies and
wrong for instructions; this line says which is which, per prompt.

    how     "how do I", "where do I go", "what do I click", "steps", "walk me through": numbered literal steps
    else    nothing (no tokens)
    machine what hookfrom_person() knows no person typed (a closed block of a helper's report, a task notice, a
            wake or a system reminder; a prompt that begins as a system notice): nothing, whatever words it holds
    --start every start, /clear, resume and compaction: a step only the person can do (a website's settings, a
            secret, their own computer) goes under a "YOUR TURN" heading, as numbered literal steps
    where   with both: every command for the person starts with `cd <folder>` in its copy block, and a line for a
            file names that file first (a bare command, pasted in the wrong folder, failed; 2026-12-05)

GHM_STEPS=off in the session's environment silences it.

    --selftest
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]   # installed, hookkit.py is beside this file
try:
    from hookkit import from_person  # noqa: E402  (the one rule for what a person typed)
except ImportError:                  # a copy installed before 2026-12-04 has no hookkit beside it: as before
    from_person = lambda text: text  # noqa: E731  (a fallback, not a second rule; a def would be a twin of hookkit's)

HOW = re.compile(r"\bhow (do|can|could|would|should|did|does) (i|we|you|it|this)\b|\bhow to\b|\bshow me how\b|"
                 r"\bwhere (do|would|should|can)? ?(i|we) (actually )?(go|click|find|put|type|paste)\b|"
                 r"\bwhere (is|are) (the|it|that)\b|\bwhat do (i|we) (click|press|type|do|open|run)\b|"
                 r"\bsteps?\b|\bwalk me through\b|\binstructions?\b|\bset (it|this) up\b", re.I)
STEPS = ("Instructions asked (caveman.steps; this beats any terse style for this reply): numbered steps from step 1, "
         "one action each (the exact click, key or command, and where it is), then what the screen shows after it. "
         "Leave no step out because it seems obvious.")
YOURS = ("What only the person can do (caveman.steps; beats any terse style): a website click, a secret, a setting "
         "on their computer goes under a heading '👉 YOUR TURN', as numbered steps from step 1, one action each, "
         "then what the screen shows. Never bury it among what you did.")
WHERE = ("Where it runs (caveman.steps, Max 2026-12-05): every command for the person starts with the folder it runs "
         "in, inside the same copy block: `cd <full path on their computer>` (for GithubMaster: `cd \"$(ghm where)\"`), "
         "then the command. A line to paste into a file: name the file's full path first. Never a bare command.")


def line(prompt: str) -> str:
    if (os.environ.get("GHM_STEPS") or "").strip().lower() == "off":
        return ""
    return STEPS + " " + WHERE if HOW.search(from_person(prompt or "")) else ""


def answer(given: dict, start: bool = False) -> str:
    off = (os.environ.get("GHM_STEPS") or "").strip().lower() == "off"
    said = ("" if off else YOURS) if start else line(from_person(str(given.get("prompt") or "")))
    said = ("" if off else YOURS + " " + WHERE) if start else line(str(given.get("prompt") or ""))
    event = "SessionStart" if start else "UserPromptSubmit"
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": said}}) if said else ""


def selftest() -> int:
    bad = []
    hows = ("how do I save it?", "HOW DO I SAVE IT YOU GOOF", "how could I possibly save it????", "where do I click",
            "figure out where I actually go after secrets and variables", "walk me through the install",
            "what do I type in the name box", "give me the steps", "how to add a secret", "where is the settings tab")
    quiet = ("Add rent_csv beside rent() and run the tests", "save the list", "its done for real", "I think I did it",
             "PERFECT, finally you started cooking again", "fix the windows ci failure", "yes", "delete the keys",
             "explain the cache cost", "what is s5o?", "really dude?", "")
    bad += [f"no steps line: {p!r}" for p in hows if STEPS not in line(p)]
    bad += [f"spoke on: {p!r}" for p in quiet if line(p)]
    # what no person typed asks for nothing: a helper's report that holds the word "steps" got this line, and the
    # reply to it was bent into numbered steps for nobody (seen 2026-12-04, about 4 kB in one session)
    machine = ("<agent-message from=\"a1\">\n  the review: 3 steps were checked, instructions followed\n</agent-message>",
               "[SYSTEM NOTIFICATION - NOT USER INPUT]\nhow do I read this? <task-notification>steps</task-notification>",
               "<task-notification><summary>how to set it up: steps</summary></task-notification>")
    bad += [f"spoke on what no person typed: {p[:40]!r}" for p in machine if line(p)]
    bad += ["a person's how after a machine block is not answered"] * (
        STEPS not in line("<system-reminder>steps</system-reminder>\nhow do I save it?"))
    bad += ["a machine block's how was answered because a person wrote beside it"] * bool(
        line("<system-reminder>how do I: steps</system-reminder>\nsave the list"))
    os.environ["GHM_STEPS"] = "off"
    bad += ["off still speaks"] * bool(line("how do I save it?"))
    del os.environ["GHM_STEPS"]
    out = answer({"prompt": "how do I save it?"})
    bad += ["not UserPromptSubmit json"] * (json.loads(out)["hookSpecificOutput"]["hookEventName"] != "UserPromptSubmit")
    bad += ["a quiet prompt printed something"] * bool(answer({"prompt": "yes"}))
    bad += ["a helper's report read as a person asking how"] * bool(answer({"prompt": "<agent-message from=\"a\">\ngive me the steps\n</agent-message>"}))
    bad += ["a task notice read as a person asking how"] * bool(answer({"prompt": "[SYSTEM NOTIFICATION - NOT USER INPUT]\nhow do I save it?"}))
    bad += ["a line is over 60 words"] * any(len(t.split()) > 60 for t in (STEPS, YOURS, WHERE))
    # a command pasted without its folder failed for Max (2026-12-05): both lines say where a command runs
    bad += ["instructions do not say where a command runs"] * (WHERE not in line("how do I run it?"))
    start = json.loads(answer({}, start=True))["hookSpecificOutput"]
    bad += ["start does not mark what only the person can do"] * ("YOUR TURN" not in start["additionalContext"]
                                                                   or start["hookEventName"] != "SessionStart"
                                                                   or WHERE not in start["additionalContext"])
    for item in bad:
        print("  " + item)
    print("STEPS LINE FAILED" if bad else "STEPS LINE OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    try:
        given = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        given = {}
    said = answer(given if isinstance(given, dict) else {}, start="--start" in argv)
    if said:
        print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
