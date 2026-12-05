"""guide.yes: a yes the owner gives without reading cannot lower quality.

    UserPromptSubmit, PreToolUse hook:  python -S -B .claude/hooks/guide_yes.py --hook
    python guide_yes.py --selftest

Some owners say yes to plans, questions and permission prompts without reading them (Max, 2026-12-05: "I like to do
dumbstuff like not read the things I say yes or no to. Make githubmaster foolproof for creating quality even
dealing with a user like that."). So nothing that matters may hang on a yes being read. Three places a yes lands:

    a bare yes      UserPromptSubmit: a prompt that is only "yes", "y", "ok", "go", "do it", "sure", "sounds good",
                    "proceed", "approved", "lgtm", "1", "👍" and the like. The session is told: the owner may not have
                    read what they agreed to; the yes covers only the last step named that can be undone; anything
                    that cannot be undone (delete, force push, merge, publish, send, deploy, spend) is asked again, by
                    name, in the question's first words; the work is not widened; the check that proves the step is
                    run; after acting, one line says what the yes covered and how to undo it. Silent on other prompts.
    a plan          PreToolUse ExitPlanMode: a plan is refused unless it holds a `Verify:` line (the command or check
                    that proves it worked) and an `Undo:` line (how to take it back), so a plan approved unread still
                    carries its own proof and its way back. A plan the hook cannot see (no `plan` text) goes through.
    a question      PreToolUse AskUserQuestion: each question's FIRST option must be marked "(Recommended)" and must
                    not name an act that cannot be undone (delete, remove, drop, wipe, erase, force, overwrite,
                    discard, merge, publish, deploy, uninstall, purge, reset), so the first option picked blind is safe.

A refused plan or question is refused at most REFUSALS (2) times a session for each tool; after that it goes through,
so a session that cannot comply is never stuck. A hook cannot change Claude Code's own permission prompt, so in a
workspace with this piece install.py also sets GHM_CUT_SECOND=refuse: cut.ask then never hands a big cut or a weaker
test to a click; only a typed `cut: ok` line from the owner lets it through.

Cost: no model, no network. A bare yes adds ~480 bytes of context to that one prompt; every other prompt, and every
plan and question that complies, adds nothing. One small JSON file per checkout in its git folder (guide-yes.json:
refusal counts for the last SESSIONS (20) sessions). A malformed event leaves the hook silent. Not measured.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

STATE = "guide-yes.json"
REFUSALS = 2
SESSIONS = 20
BARE = re.compile(r"^\s*(y|ya|yes+|yep|yup|yeah|yea|ok|okay|k|kk|sure|go|go ahead|do it|sounds good|proceed|approved?"
                  r"|lgtm|fine|alright|confirm(ed)?|accept(ed)?|1|👍|✅)\s*[.!]*\s*$", re.I)
VERIFY = re.compile(r"^[\s>*#\-\d.]*(verify|verification|check|tests?)\s*:", re.I | re.M)
UNDO = re.compile(r"^[\s>*#\-\d.]*(undo|rollback|roll back|revert)\s*:", re.I | re.M)
DANGER = re.compile(r"\b(delete|remove|drop|wipe|erase|force|overwrite|discard|merge|publish|deploy|uninstall|purge"
                    r"|reset)\b", re.I)
RECOMMENDED = re.compile(r"\(recommended\)", re.I)

NARROW = ("[guide.yes] The owner answered with a bare yes and may not have read what they agreed to. Treat it as yes "
          "only to the last step you named that can be undone. Anything that cannot be undone (delete, force push, "
          "merge, publish, send, deploy, spend money) is NOT covered: ask again, naming that one act in the "
          "question's first words. Do not widen the work. Run the check that proves the step worked. After acting, "
          "say in one line what the yes covered and how to undo it.")


def plan_fault(given: dict) -> str:
    plan = given.get("plan")
    if not isinstance(plan, str) or not plan.strip():
        return ""
    missing = [name for name, rule in (("Verify:", VERIFY), ("Undo:", UNDO)) if not rule.search(plan)]
    if not missing:
        return ""
    return (f"[guide.yes] REFUSED: the plan has no {' and no '.join(missing)} line. The owner may approve it without "
            "reading, so the plan must carry its own proof and its way back. Add a line `Verify: <the exact command or "
            "check that shows it worked>` and a line `Undo: <how to take it back>`, then present it again.")


def question_fault(given: dict) -> str:
    questions = given.get("questions")
    if not isinstance(questions, list):
        return ""
    for at, one in enumerate(questions, 1):
        options = one.get("options") if isinstance(one, dict) else None
        if not isinstance(options, list) or not options or not isinstance(options[0], dict):
            continue
        first = str(options[0].get("label") or "")
        risky = DANGER.search(f"{first} {options[0].get('description') or ''}")
        if not RECOMMENDED.search(first):
            return (f"[guide.yes] REFUSED: question {at}'s first option {first!r} is not marked \"(Recommended)\". "
                    "The owner may pick the first option without reading. Put the option you recommend first, with "
                    "\"(Recommended)\" at the end of its label, then ask again.")
        if risky:
            return (f"[guide.yes] REFUSED: question {at}'s first option {first!r} names an act that cannot be undone "
                    f"({risky.group(0)}). The owner may pick the first option without reading. Put the safe, undoable "
                    "option first and recommend it; leave the risky one lower, then ask again.")
    return ""


def refused_enough(top: Path, sid: str, kind: str) -> bool:
    """Count one refusal of this kind for this session; True when REFUSALS were already spent (let it through)."""
    state = kit.load(top, STATE)
    state = state if isinstance(state, dict) else {}
    mine = state.get(sid) if isinstance(state.get(sid), dict) else {}
    if mine.get(kind, 0) >= REFUSALS:
        return True
    rest = {k: v for k, v in state.items() if k != sid}
    kit.save(top, STATE, dict(list((rest | {sid: {**mine, kind: mine.get(kind, 0) + 1}}).items())[-SESSIONS:]))
    return False


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    if name == "UserPromptSubmit":
        return kit.context("UserPromptSubmit", NARROW) if BARE.match(kit.prompt(ev)) else None
    if name != "PreToolUse":
        return None
    given = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    tool = ev.get("tool_name")
    fault = plan_fault(given) if tool == "ExitPlanMode" else question_fault(given) if tool == "AskUserQuestion" else ""
    if not fault or refused_enough(kit.root(ev), str(ev.get("session_id") or ""), str(tool)):
        return None
    return kit.deny(fault)


def selftest() -> int:
    top = kit.sandbox()

    def say(text: str):
        return reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "s1", "prompt": text})

    def tool(name: str, sid: str = "s1", **given):
        return reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid, "tool_name": name,
                      "tool_input": given})

    def denied(got) -> bool:
        return bool(got) and got["hookSpecificOutput"].get("permissionDecision") == "deny"

    bad = [f"silent on bare yes {p!r}" for p in ("yes", "Y", "ok!", "do it", "sounds good.", "  go ahead ", "👍", "1")
           if "may not have read" not in str(say(p))]
    bad += [f"spoke on {p!r}" for p in ("yes, but only the tests", "fix the bug", "okay so the build fails", "")
            if say(p) is not None]
    bad += ["plan without Verify/Undo let through"] * (not denied(tool("ExitPlanMode", plan="1. edit a.py\n2. done")))
    bad += ["refusal does not name both lines"] * ("no Verify: and no Undo:" not in str(tool("ExitPlanMode", "p2", plan="x")))
    good = "## Plan\n1. edit a.py\nVerify: pytest -q tests/test_a.py\n- Undo: git revert HEAD\n"
    bad += ["good plan refused"] * (tool("ExitPlanMode", "p3", plan=good) is not None)
    bad += ["plan with no text refused"] * (tool("ExitPlanMode", "p4") is not None)
    unmarked = [{"question": "Which?", "options": [{"label": "A"}, {"label": "B (Recommended)"}]}]
    risky = [{"question": "Which?", "options": [{"label": "Delete the old files (Recommended)"}, {"label": "Keep them"}]}]
    fine = [{"question": "Which?", "options": [{"label": "Keep them (Recommended)"}, {"label": "Delete them"}]}]
    bad += ["unmarked first option let through"] * (not denied(tool("AskUserQuestion", "q1", questions=unmarked)))
    bad += ["risky first option let through"] * (not denied(tool("AskUserQuestion", "q2", questions=risky)))
    bad += ["safe recommended first option refused"] * (tool("AskUserQuestion", "q3", questions=fine) is not None)
    for _ in range(REFUSALS - 1):
        tool("AskUserQuestion", "q1", questions=unmarked)
    bad += [f"still refused after {REFUSALS} refusals (a session could be stuck)"] * \
        (tool("AskUserQuestion", "q1", questions=unmarked) is not None)
    bad += ["spoke on another tool"] * (tool("Bash", "b1", command="rm -rf x") is not None)
    bad += ["a malformed question broke it"] * (tool("AskUserQuestion", "m1", questions="nope") is not None)
    return kit.report("guide.yes", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
