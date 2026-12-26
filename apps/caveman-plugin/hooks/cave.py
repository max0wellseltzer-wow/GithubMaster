"""cave.py - the hooks of GithubMaster's caveman plugin (caveman@githubmaster). Standard library only.

    python3 -S -B cave.py --start     SessionStart: the rules (skills/caveman/SKILL.md) at a start, /clear and
                                      compaction; one line on a resume, whose context still holds them
    python3 -S -B cave.py --prompt    UserPromptSubmit: the switches, a one-line reminder, and the steps or explain
                                      line when the prompt asks how or asks to have something explained
    python3 -S -B cave.py --sub       SubagentStart: a helper's report to its parent is cut (Max never reads it)
    python3 -S -B cave.py --selftest

Why a plugin of GithubMaster's own (2026-11-29): the third-party caveman plugin (caveman@caveman) put "no
walkthroughs" into every prompt while Max's own rule is "tell me how step by step", and caveman.steps had to fight
it with a second hook. Here one ruleset says which rule wins (skills/caveman/SKILL.md, "Who wins"), every hook
line agrees with it, and the selftest refuses a line that does not.

The rules are read from skills/caveman/SKILL.md, never copied here: one text, so the skill a person types and
the rules a session is given cannot drift apart. On or off is kept per session in the plugin's data folder
(CLAUDE_PLUGIN_DATA, else ~/.claude/caveman-ghm). GHM_CAVE=off in the environment turns it off everywhere (the
same switch the caveman kit's cave_line.py reads); GHM_STEPS=off silences the steps line (as caveman.steps).
This file cannot import GithubMaster's code: Claude Code copies a plugin's folder into its own cache.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # the plugin's folder
RULES = ROOT / "skills" / "caveman" / "SKILL.md"
KEEP = 30 * 24 * 3600                                  # seconds a session's on/off is remembered

OFF = re.compile(r"^\s*/caveman:off\b|\bstop caveman\b|\bnormal mode\b|\btalk normally\b", re.I)
ON = re.compile(r"^\s*/caveman(:caveman)?\s*$|^\s*/caveman:caveman\b|\bcaveman on\b", re.I)
STATUS = re.compile(r"^\s*/caveman:status\b|\bcaveman status\b|\bis caveman on\b", re.I)
# the same "how" as caveman.steps' steps_line.py, so a workspace with both gives one answer
HOW = re.compile(r"\bhow (do|can|could|would|should|did|does) (i|we|you|it|this)\b|\bhow to\b|\bshow me how\b|"
                 r"\bwhere (do|would|should|can)? ?(i|we) (actually )?(go|click|find|put|type|paste)\b|"
                 r"\bwhere (is|are) (the|it|that)\b|\bwhat do (i|we) (click|press|type|do|open|run)\b|"
                 r"\bsteps?\b|\bwalk me through\b|\binstructions?\b|\bset (it|this) up\b|^\s*/caveman:steps\b", re.I)
EXPLAIN = re.compile(r"\bexplain\b|\bwhat does (that|this|it) mean\b|\bi don'?t (get|understand)\b|\bconfus|"
                     r"\bwhat do you mean\b|\bwhy (is|did|does|do|are|was|were|would)\b|^\s*/caveman:explain\b", re.I)

REMIND = ("caveman on (rules: /caveman:caveman). Short, plain, exact; fragments fine. Max must act or asks how: "
          "numbered steps under 👉 YOUR TURN, none skipped; nothing for Max to do: no YOUR TURN. Length fits the need. "
          "No test costs. Safety, errors, test output, confirms: in full. "
          "Saved text (commits, PRs, docs): normal prose. Claim only what you checked.")
STEPS = ("Steps asked (caveman; beats every short style for this reply): numbered steps from step 1 under "
         "👉 YOUR TURN, one action each (the exact click, key or command, and where it is), then what the screen "
         "shows. No step left out because it seems obvious.")
EXPLAIN_LINE = ("Explanation asked (caveman; beats every short style for this reply): first line the plain answer, "
                "then why in short numbered points, and a few plain words for every term Max may not know.")
SUB = ("You are a helper: your report goes to the parent session, not to Max. Write fragments: facts, paths, "
       "line numbers, numbers, errors verbatim. No prose, no advice the parent did not ask for.")
OFF_START = "caveman off in this session (/caveman:caveman turns it on). Steps, exact words and checked claims still hold."
RESUMED = "caveman on: the rules given at this session's start still hold (/caveman:caveman shows them)."
# words the old plugin's reminder used that Max's rules forbid: no line here may say them (the selftest checks)
BANNED = ("no walkthrough", "walkthroughs", "answer only what was asked", "no follow-up", "no unrequested")


def rules() -> str:
    """skills/caveman/SKILL.md without its frontmatter: the rules, as the skill a person types gives them."""
    text = RULES.read_text(encoding="utf-8")
    return re.sub(r"\A---\n.*?\n---\n\s*", "", text, count=1, flags=re.S).strip()


def store() -> Path:
    return Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".claude" / "caveman-ghm") / "state.json"


def load() -> dict:
    try:
        held = json.loads(store().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    now = time.time()
    return {k: v for k, v in held.items() if isinstance(v, dict) and isinstance(v.get("at"), (int, float)) and now - v["at"] < KEEP} if isinstance(held, dict) else {}


def mode(session: str) -> str:
    if (os.environ.get("GHM_CAVE") or "").strip().lower() == "off":
        return "off"
    return load().get(session, {}).get("mode", "on")


def set_mode(session: str, to: str) -> None:
    held = load()
    held[session] = {"mode": to, "at": time.time()}
    path = store()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.with_suffix(".tmp").write_text(json.dumps(held, indent=1), encoding="utf-8")
        os.replace(path.with_suffix(".tmp"), path)
    except OSError:
        pass                     # not remembered: the next prompt is told the default; never stops a prompt


def status(session: str) -> list[str]:
    forced = (os.environ.get("GHM_CAVE") or "").strip().lower() == "off"
    return [f"caveman status: {mode(session)} in this session" + (" (GHM_CAVE=off turns it off everywhere)" if forced else ""),
            "caveman status: hooks run: SessionStart cave.py --start, UserPromptSubmit cave.py --prompt, SubagentStart cave.py --sub",
            f"caveman status: rules from {RULES} ({RULES.stat().st_size if RULES.is_file() else 0} bytes)"]


def answer(event: str, given: dict) -> str:
    """What one hook event is given, as Claude Code's hook JSON ("" for nothing)."""
    session = str(given.get("session_id") or "")
    if event == "SubagentStart":
        said = SUB
    elif event == "SessionStart":
        said = OFF_START if mode(session) == "off" else RESUMED if given.get("source") == "resume" else rules()
    else:
        prompt, lines = str(given.get("prompt") or ""), []
        if OFF.search(prompt):
            set_mode(session, "off")
            lines.append("caveman now off for this session: write normal, complete sentences.")
        elif ON.search(prompt) and mode(session) == "off":
            set_mode(session, "on")
            lines.append("caveman now on for this session: follow skills/caveman (shown by /caveman:caveman).")
        if STATUS.search(prompt):
            lines += status(session)
        if mode(session) == "on" and not lines:
            lines.append(REMIND)
        if HOW.search(prompt) and (os.environ.get("GHM_STEPS") or "").strip().lower() != "off":
            lines.append(STEPS)          # steps are Max's rule, not caveman's: given with caveman off too
        if EXPLAIN.search(prompt):
            lines.append(EXPLAIN_LINE)
        said = "\n".join(lines)
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": said}}) if said else ""


def selftest() -> int:
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["CLAUDE_PLUGIN_DATA"] = tmp
        for name in ("GHM_CAVE", "GHM_STEPS"):
            os.environ.pop(name, None)
        text = rules()
        bad += ["the rules lost their frontmatter badly or their 'Who wins' part"] * (text.startswith("---") or "Who wins" not in text)

        def ctx(event: str, given: dict) -> str:
            return (json.loads(answer(event, given) or "{}").get("hookSpecificOutput") or {}).get("additionalContext", "")

        bad += ["a start was not given the whole rules"] * (ctx("SessionStart", {"session_id": "a", "source": "startup"}) != text)
        bad += ["a compaction was not given the rules again"] * (ctx("SessionStart", {"session_id": "a", "source": "compact"}) != text)
        bad += ["a resume was given the whole rules again"] * (ctx("SessionStart", {"session_id": "a", "source": "resume"}) != RESUMED)
        bad += ["an ordinary prompt got no reminder"] * (REMIND not in ctx("UserPromptSubmit", {"session_id": "a", "prompt": "fix the test"}))
        for off in ("/caveman:off", "stop caveman please", "normal mode", "can you talk normally"):
            ctx("UserPromptSubmit", {"session_id": "b", "prompt": "/caveman:caveman"})
            said = ctx("UserPromptSubmit", {"session_id": "b", "prompt": off})
            bad += [f"{off!r} did not turn it off"] * ("now off" not in said or mode("b") != "off")
        bad += ["off still reminds"] * (REMIND in ctx("UserPromptSubmit", {"session_id": "b", "prompt": "fix the test"}))
        bad += ["off is not told at a start"] * (ctx("SessionStart", {"session_id": "b", "source": "startup"}) != OFF_START)
        bad += ["off in one session turned another off"] * (mode("a") != "on")
        bad += ["/caveman:caveman did not turn it on"] * ("now on" not in ctx("UserPromptSubmit", {"session_id": "b", "prompt": "/caveman:caveman"}) or mode("b") != "on")
        hows = ("how do I save it?", "where do I click", "walk me through the install", "give me the steps", "/caveman:steps")
        quiet = ("Add rent_csv beside rent() and run the tests", "save the list", "yes", "delete the keys")
        bad += [f"no steps line: {p!r}" for p in hows if STEPS not in ctx("UserPromptSubmit", {"session_id": "a", "prompt": p})]
        bad += [f"a steps line on {p!r}" for p in quiet if STEPS in ctx("UserPromptSubmit", {"session_id": "a", "prompt": p})]
        ctx("UserPromptSubmit", {"session_id": "c", "prompt": "normal mode"})
        bad += ["off silenced the steps line (steps are Max's rule, not caveman's)"] * (STEPS not in ctx("UserPromptSubmit", {"session_id": "c", "prompt": "how do I save it?"}))
        explains = ("explain the cache cost", "what does that mean", "I don't get it", "why did it break", "/caveman:explain")
        bad += [f"no explain line: {p!r}" for p in explains if EXPLAIN_LINE not in ctx("UserPromptSubmit", {"session_id": "a", "prompt": p})]
        bad += ["status was not told"] * ("caveman status: on" not in ctx("UserPromptSubmit", {"session_id": "a", "prompt": "/caveman:status"}))
        os.environ["GHM_CAVE"] = "off"
        bad += ["GHM_CAVE=off did not turn it off"] * (mode("a") != "off" or REMIND in ctx("UserPromptSubmit", {"session_id": "a", "prompt": "x"}))
        del os.environ["GHM_CAVE"]
        os.environ["GHM_STEPS"] = "off"
        bad += ["GHM_STEPS=off did not silence the steps line"] * (STEPS in ctx("UserPromptSubmit", {"session_id": "a", "prompt": "how do I save it?"}))
        del os.environ["GHM_STEPS"]
        bad += ["a subagent was not told its report is cut"] * (ctx("SubagentStart", {}) != SUB)
        for line_name, line in (("REMIND", REMIND), ("STEPS", STEPS), ("EXPLAIN_LINE", EXPLAIN_LINE), ("SUB", SUB),
                                ("OFF_START", OFF_START), ("RESUMED", RESUMED), ("the rules", text)):
            bad += [f"{line_name} says {word!r}, which Max's rules forbid" for word in BANNED if word in line.lower()]
        bad += ["a prompt line is over 60 words"] * any(len(line.split()) > 60 for line in (REMIND, STEPS, EXPLAIN_LINE, SUB))
        # every switch the rules name is a skill this plugin has, and every skill is named by the rules
        named = set(re.findall(r"/caveman:(\w+)", text))
        have = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        bad += [f"the rules name /caveman:{n}, and no skill has that name" for n in sorted(named - have)]
        bad += [f"the skill {n} is not named in the rules' switches" for n in sorted(have - named)]
        for skill in (ROOT / "skills").glob("*/SKILL.md"):
            head = re.match(r"\A---\n(.*?)\n---\n", skill.read_text(encoding="utf-8"), re.S)
            bad += [f"{skill.parent.name}/SKILL.md has no frontmatter name equal to its folder"] * (
                not head or f"name: {skill.parent.name}" not in head.group(1) or "description:" not in head.group(1))
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        wired = {event: " ".join(h["command"] for g in groups for h in g["hooks"]) for event, groups in hooks.items()}
        bad += [f"hooks.json does not run cave.py {flag} on {event}" for event, flag in
                (("SessionStart", "--start"), ("UserPromptSubmit", "--prompt"), ("SubagentStart", "--sub"))
                if flag not in wired.get(event, "") or "cave.py" not in wired.get(event, "")]
        manifest = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        bad += ["plugin.json is not named caveman, so its skills are not /caveman:<name>"] * (manifest.get("name") != "caveman")
    for item in bad:
        print("  " + item)
    print("CAVE PLUGIN FAILED" if bad else "CAVE PLUGIN OK")
    return 1 if bad else 0


def main(argv: list) -> int:
    if "--selftest" in argv:
        return selftest()
    event = "SessionStart" if "--start" in argv else "SubagentStart" if "--sub" in argv else "UserPromptSubmit"
    try:
        given = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        given = {}
    try:
        said = answer(event, given if isinstance(given, dict) else {})
    except Exception as error:   # a broken hook must never stop a prompt or a start: say it, give nothing else
        said = json.dumps({"systemMessage": f"caveman plugin hook failed: {type(error).__name__}: {error}"})
    if said:
        sys.stdout.reconfigure(encoding="utf-8")
        print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
