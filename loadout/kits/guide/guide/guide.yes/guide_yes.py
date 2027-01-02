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
                    discard, merge, publish, deploy, uninstall, purge, reset, destroy, nuke, rm -rf, and truncate or kill
                    aimed at data or a server), so the first option picked blind is safe.
                    An act only denied ("I delete nothing", "never force") or a "merge conflict" is no such act,
                    but "I delete nothing except the old branch" is one.

A refused plan or question is refused at most REFUSALS (2) times a session for each tool; after that it goes through,
so a session that cannot comply is never stuck. A hook cannot change Claude Code's own permission prompt, so in a
workspace with this piece install.py also sets GHM_CUT_SECOND=refuse: cut.ask then never hands a big cut or a weaker
test to a click; only a typed `cut: ok` line from the owner lets it through.

Cost: no model, no network. A bare yes adds ~480 bytes of context to that one prompt; every other prompt, and every
plan and question that complies, adds nothing. One small JSON file per checkout in its git folder (guide-yes.json:
refusal counts for the last SESSIONS (20) sessions). A malformed event leaves the hook silent. Not measured.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
kept, sys.dont_write_bytecode = sys.dont_write_bytecode, False     # hookkit is long: compiled once, not at every event
import hookkit as kit  # noqa: E402
sys.dont_write_bytecode = kept

STATE = "guide-yes.json"
REFUSALS = 2
SESSIONS = 20
YES = (r"(?:y|ya|yes+|yep|yup|yeah|yea|ok|okay|k|kk|sure|go ahead|go|do it|ship it|sounds good|proceed|approved?"
       r"|lgtm|fine|alright|confirm(?:ed)?|accept(?:ed)?|1|👍|✅)")
# several in a row are still a bare yes ("ok, do it please"); any other word is not
BARE = re.compile(rf"^\s*{YES}(?:(?:\s*[,.!]\s*|\s+)(?:{YES}|please|thanks|thank you))*\s*[.!]*\s*$", re.I)
VERIFY = re.compile(r"^[\s>*#\-\d.]*(verify|verification|check|tests?)\s*:", re.I | re.M)
UNDO = re.compile(r"^[\s>*#\-\d.]*(undo|rollback|roll back|revert)\s*:", re.I | re.M)
ACTS = (r"(delete|remove|drop|wipe|erase|force|overwrite|discard|merge|publish|deploy|uninstall|purge|reset|destroy|nuke"
        r"|rm\s+-[a-z]*[rf][a-z]*"
        # these two are ordinary words ("kill switch", "truncate long titles") unless what they act on holds data
        r"|truncate(?=[^.\n]{0,40}\b(?:table|database|db|collection|bucket|log|file)s?\b)"
        r"|kill(?=[^.\n]{0,30}\b(?:database|db|cluster|server|instance)s?\b))\b")
DANGER = re.compile(r"\b" + ACTS, re.I)
DENIED = re.compile(r"\bmerge conflicts?\b|\b" + ACTS + r"\s+nothing\b"
                    r"|(?:\b(?:not|never|nothing|no|without)|n['\u2019]t)\s+(?:(?:to|be|ever|any|(?:need|have|having) to)\s+)?" + ACTS, re.I)
SENTENCE = re.compile(r"(?<=[.!?;])\s+|\n+")
LEFT_OUT = re.compile(r"\b(?:except\w*|apart from|aside from|other than|save for|besides|beyond|unless|until)\b", re.I)
BUT = re.compile(r"\bbut\b", re.I)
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


def named(text: str) -> re.Match | None:
    """The act the text names, denied ones left out. "I delete nothing except the old branch" does delete, so in a
    sentence that makes an exception no act counts as denied."""
    left = []
    for sentence in SENTENCE.split(text):
        no = DENIED.search(sentence)
        excepted = no and (LEFT_OUT.search(sentence) or BUT.search(sentence, no.end()))
        left.append(sentence if excepted else DENIED.sub(" ", sentence))
    return DANGER.search("\n".join(left))


def question_fault(given: dict) -> str:
    questions = given.get("questions")
    if not isinstance(questions, list):
        return ""
    for at, one in enumerate(questions, 1):
        options = one.get("options") if isinstance(one, dict) else None
        if not isinstance(options, list) or not options or not isinstance(options[0], dict):
            continue
        first = str(options[0].get("label") or "")
        risky = named(f"{first} {options[0].get('description') or ''}")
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
    bad += [f"silent on a longer bare yes {p!r}" for p in ("yes please", "yes, go ahead", "ok do it", "ship it", "Yes, please. Thanks!")
            if "may not have read" not in str(say(p))]
    bad += [f"an act that cannot be undone was not named: {w!r}" for w in (
        "Yes, rm -rf the data folder", "rm -r build", "Truncate the users table", "Destroy the stack", "kill the database",
        "Nuke the cache volume") if not named(w)]
    bad += [f"a harmless first option was named as an act: {w!r}" for w in (
        "Add a kill switch", "Truncate long titles with an ellipsis", "Format the file with rm_old() kept", "Never truncate the table") if named(w)]
    bad += [f"spoke on {p!r}" for p in ("please", "ship it to staging after the tests", "yes, but only the tests", "fix the bug", "okay so the build fails", "")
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
    for n in range(REFUSALS):
        bad += [f"refusal {n + 1} of {REFUSALS} was not given"] * (not denied(tool("AskUserQuestion", "cnt", questions=unmarked)))
    bad += ["refusals are counted per session: a new session was let through"] * (not denied(tool("AskUserQuestion", "cnt2", questions=unmarked)))
    bad += ["a question with no options, empty options or a bare string broke it or was refused"] * any(
        tool("AskUserQuestion", f"o{n}", questions=[{"question": "x", **extra}]) is not None
        for n, extra in enumerate(({}, {"options": []}, {"options": ["A"]}, {"options": None})))
    bad += ["another event was answered"] * (reply({"hook_event_name": "SessionStart", "cwd": str(top), "prompt": "yes"}) is not None)
    bad += ["a tool_input that is not an object broke it"] * (reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": "t",
                                                                       "tool_name": "ExitPlanMode", "tool_input": ["x"]}) is not None)
    bad += ["a plan with Verify and Undo in other forms was refused"] * (tool("ExitPlanMode", "p5", plan="1. a\n2. Check: ls\n3. Rollback: git revert") is not None)
    bad += ["a plan with only Verify was let through"] * (not denied(tool("ExitPlanMode", "p6", plan="Verify: pytest")))
    bad += ["a plan with only Undo was let through"] * (not denied(tool("ExitPlanMode", "p7", plan="Undo: git revert")))
    bad += ["a risky word in a later option refused a safe first one"] * (
        tool("AskUserQuestion", "p8", questions=[{"question": "q", "options": [{"label": "Keep (Recommended)"}, {"label": "Delete"}]}]) is not None)
    bad += ["a risky word in the first option's description was not caught"] * (not denied(tool("AskUserQuestion", "p9", questions=[
        {"question": "q", "options": [{"label": "Go (Recommended)", "description": "will wipe the folder"}]}])))
    first = lambda n, label, words: denied(tool("AskUserQuestion", n, questions=[  # noqa: E731
        {"question": "q", "options": [{"label": label + " (Recommended)", "description": words}]}]))
    bad += [f"a safe first option was refused for its description: {w!r}" for n, (label, w) in enumerate((
        ("Fix broken PRs", "#428 has merge conflicts"), ("Keep everything", "I delete nothing."), ("Look first", "It does not remove any file, and won't force push."),
        ("Copy it", "Done without having to overwrite the old one"),
        ("Look again", "All but one test pass. I delete nothing."))) if first(f"safe{n}", label, w)]
    bad += [f"a risky first option was let through: {w!r}" for n, w in enumerate((
        "Fix the merge conflicts, then merge", "Not only delete the copy but the branch", "If the test does not pass I delete the branch",
        "Nothing is lost. Then wipe the folder", "I delete nothing except the old branch", "Nothing but the old branch: I never delete anything else, except that",
        "I delete nothing but the old branch.", "Apart from the old branch, I delete nothing.", "It will not merge unless the checks pass",
        "I don't delete any file other than the log")) if not first(f"risk{n}", "Go", w)]
    bad += ["a second question was not checked"] * (not denied(tool("AskUserQuestion", "p10", questions=[
        {"question": "a", "options": [{"label": "Keep (Recommended)"}]}, {"question": "b", "options": [{"label": "No mark"}]}])))
    bad += [f"the doc says {REFUSALS} refusals and {SESSIONS} sessions kept"] * (REFUSALS != 2 or SESSIONS != 20)
    for n in range(SESSIONS + 5):
        tool("AskUserQuestion", f"many{n}", questions=unmarked)
    kept = kit.load(top, STATE)
    bad += [f"the state kept {len(kept)} sessions, not the last {SESSIONS}"] * (len(kept) != SESSIONS or f"many{SESSIONS + 4}" not in kept or "many0" in kept)
    kit.save(top, STATE, ["junk", 3])
    bad += ["a state file that is not an object broke the count"] * (not denied(tool("AskUserQuestion", "junkstate", questions=unmarked)))
    bad += ["strings in the question list broke it"] * (tool("AskUserQuestion", "strs", questions=["nope", 5, None]) is not None)
    bad += ["a post-tool event with a bad plan was refused"] * (reply({"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": "pp",
                                                                       "tool_name": "ExitPlanMode", "tool_input": {"plan": "x"}}) is not None)
    bad += ["another tool carrying questions was refused"] * (tool("Bash", "bq", questions=unmarked, command="ls") is not None)
    second = json.dumps(tool("AskUserQuestion", "n2", questions=[{"question": "a", "options": [{"label": "Keep (Recommended)"}]},
                                                          {"question": "b", "options": [{"label": "No mark"}]}]))
    bad += ["the refusal does not number the question it is about"] * ("question 2's first option" not in second or "question 1's" in second)
    import subprocess
    home = HERE / "install.py"       # in GithubMaster: the installer copies the tool and hookkit, wires both events, sets the env
    if home.is_file():
        import tempfile
        repo = Path(tempfile.mkdtemp())
        subprocess.run([sys.executable, "-B", str(home), str(repo)], capture_output=True, timeout=60)
        bad += [f"install did not place {n}" for n in ("guide_yes.py", "hookkit.py") if not (repo / ".claude" / "hooks" / n).is_file()]
        conf = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")) if (repo / ".claude" / "settings.json").is_file() else {}
        bad += ["install did not wire UserPromptSubmit and PreToolUse ExitPlanMode|AskUserQuestion"] * (
            set(conf.get("hooks", {})) != {"UserPromptSubmit", "PreToolUse"}
            or conf.get("hooks", {}).get("PreToolUse", [{}])[0].get("matcher") != "ExitPlanMode|AskUserQuestion")
        bad += ["install did not set GHM_CUT_SECOND=refuse"] * (conf.get("env", {}).get("GHM_CUT_SECOND") != "refuse")
    return kit.report("guide.yes", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
