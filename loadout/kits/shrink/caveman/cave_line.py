"""Caveman's few lines, given by a hook instead of the caveman plugin's 600-1,200-token rule block. Installed by
caveman.core (SessionStart), caveman.gate (UserPromptSubmit) and caveman.sub (SubagentStart) as
.claude/hooks/cave_line.py. Standard library only.

Ticket 21-e3 found caveman's output cut real (-31% to -39%) and its bill higher (+10% to +47%): the plugin's
rules are a fresh cache write at every session start, and that write cost more than the output it saved. These
lines are the same idea in about 70 tokens, so the cut can pay. Which event the hook answers is the argument:

    --start    every start, /clear, resume and compaction: the reply style for the whole session
    --prompt   one prompt: a line only when the prompt asks something a person will read (a question, an
               explanation); a build order gets nothing
    --sub      a subagent: its report to the parent is cut, so the parent carries less
    --later    one prompt: nothing until the session's AFTER+1th prompt, then caveman's full ultracave rules
               once (read from the installed caveman plugin, never copied here; CORE when it is not
               installed), and once again after each compaction; every prompt after that, a one-line
               reminder. Ticket 22-E2: the plugin's rules cost more
               on reply 1 and less on every reply after, even by reply 2-3; a one-question session pays nothing

GHM_CAVE in the session's environment picks the text: `gloss` (the default; every id the reader may not know
gets a few words, after the 2026-11-07 "what is s5o?" incident) or `terse`. `off` gives nothing.

    --selftest
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

CORE = ("Reply style (caveman.core, a hook of this workspace): write every reply to a person in terse fragments. "
        "Drop filler, pleasantries, hedges, restating and closing recaps. Keep every fact, number, negation, path, "
        "command, code and error string verbatim. Code, commits, files and docs: normal prose.")
GLOSS = " An id, file name or coined term the reader may not know: a few plain words on first use."
GATE = "Reply terse (caveman.gate): fragments, no filler or recap, every fact and number kept."
SUB = ("Report style (caveman.sub): your final report goes to another model, not a person. Fragments only: "
       "findings, paths with line numbers, verbatim errors. No preamble, no recap, nothing it did not ask for.")
EVENT = {"--start": "SessionStart", "--prompt": "UserPromptSubmit", "--sub": "SubagentStart", "--later": "UserPromptSubmit"}
AFTER = 2
REMIND = "Caveman ultracave still on (caveman.later): terse fragments, every fact kept."
PLUGINS = Path.home() / ".claude" / "plugins" / "installed_plugins.json"


def plugin_rules(record: Path = PLUGINS) -> str:
    """The installed caveman plugin's ultracave skill, without its front matter; '' when it is not there."""
    try:
        where = json.loads(record.read_text(encoding="utf-8-sig"))["plugins"]["caveman@caveman"][0]["installPath"]
        text = (Path(where) / "skills" / "ultracave" / "SKILL.md").read_text(encoding="utf-8")
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return ""
    return re.sub(r"\A---\n.*?\n---\n+", "", text, flags=re.S).strip()


def prompts_so_far(transcript: str) -> int:
    """User prompts typed in this session before this one, counted from the transcript (tool results are not)."""
    count = 0
    try:
        with open(transcript, encoding="utf-8", errors="replace") as lines:
            for line in lines:
                if '"type":"user"' not in line.replace(" ", ""):
                    continue
                try:
                    content = json.loads(line).get("message", {}).get("content")
                except ValueError:
                    continue
                if isinstance(content, list):
                    content = "\n".join(c.get("text") or "" for c in content if isinstance(c, dict) and c.get("type") == "text")
                # hook-injected text (system-reminder, task-notification) is not a prompt the person typed
                count += isinstance(content, str) and bool(INJECTED.sub("", content).strip())
    except OSError:
        return 0
    return count


def later(given: dict, state: Path) -> str:
    """The rules once, from the AFTER+1th prompt on; again after a compaction (the transcript says compact)."""
    sid = re.sub(r"\W", "", str(given.get("session_id") or "nosession"))
    transcript = str(given.get("transcript_path") or "")
    if prompts_so_far(transcript) < AFTER:
        return ""
    compactions = 0
    try:
        compactions = Path(transcript).read_text(encoding="utf-8", errors="replace").count('"compact_boundary"')
    except OSError:
        pass
    mark = state / f"{sid}.{compactions}"
    if mark.exists():
        return REMIND               # a rule given once in a user turn fades (22-E2: reply 3 short, 4-8 not)
    state.mkdir(parents=True, exist_ok=True)
    mark.write_text("given\n", encoding="utf-8")
    rules = plugin_rules()
    head = "Reply style from now on (caveman.later: this session has grown long enough to pay for it). "
    return head + ("\n\n" + rules if rules else CORE)
INJECTED = re.compile(r"<(system-reminder|command-[a-z]+|local-command-[a-z]+|task-notification|user-prompt-submit-hook)"
                      r"\b[^>]*>.*?</\1>", re.S)             # as remember/compact.base's compact_keep.py: what the harness wraps
ASKS = re.compile(r"\?|^\s*(what|why|how|which|who|when|where|explain|"
                  r"tell|describe|summari[sz]e|address|compare|walk me)\b", re.I | re.M)   # yes/no verbs only with a "?": "Do the refactor" is an order


def line(event: str, prompt: str = "", style: str | None = None) -> str:
    style = (style or os.environ.get("GHM_CAVE") or "gloss").strip().lower()
    if style == "off":
        return ""
    if event == "--sub":
        return SUB
    if event == "--prompt":
        return GATE + (GLOSS if style == "gloss" else "") if ASKS.search(prompt or "") else ""
    return CORE + (GLOSS if style == "gloss" else "")


def answer(event: str, given: dict, state: Path | None = None) -> str:
    state = state or Path(__file__).resolve().parent / ".cave_later"
    said = later(given, state) if event == "--later" else line(event, str(given.get("prompt") or ""))
    return json.dumps({"hookSpecificOutput": {"hookEventName": EVENT[event], "additionalContext": said}}) if said else ""


def selftest() -> int:
    bad = []
    bad += ["start gives nothing"] * (not line("--start", style="terse"))
    bad += ["gloss is not added by default"] * (GLOSS not in line("--start", style="gloss"))
    bad += ["off still speaks"] * bool(line("--start", style="off") or line("--sub", style="off"))
    bad += ["a question got no line"] * (not line("--prompt", "what is s5o?", "terse"))
    bad += ["an explanation got no line"] * (not line("--prompt", "Explain the cache cost", "terse"))
    bad += ["a build order got a line"] * bool(line("--prompt", "Add rent_csv beside rent() and run the tests", "terse"))
    bad += ["'Do the refactor' got a line"] * bool(line("--prompt", "Do the refactor in src/", "terse"))
    bad += ["'Can you add' without a question mark got a line"] * bool(line("--prompt", "Can you add a test for rent()", "terse"))
    bad += ["the core is over 120 words"] * (len((CORE + GLOSS).split()) > 120)
    out = json.loads(answer("--sub", {}))["hookSpecificOutput"]
    bad += ["the subagent answer is not SubagentStart"] * (out["hookEventName"] != "SubagentStart")
    bad += ["silence is not empty"] * bool(answer("--prompt", {"prompt": "run it"}))
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    talk = tmp / "t.jsonl"
    say = lambda n: talk.write_text("".join(json.dumps({"type": "user", "message": {"content": f"q{i}"}}) + "\n"
                                            for i in range(n)), encoding="utf-8")
    given = {"session_id": "s1", "transcript_path": str(talk)}
    say(1)
    bad += ["later spoke on the 2nd prompt"] * bool(answer("--later", given, tmp / "st"))
    say(2)
    bad += ["later gave nothing on the 3rd prompt"] * (not answer("--later", given, tmp / "st"))
    again = answer("--later", given, tmp / "st")
    bad += ["later gave the rules twice, or no reminder"] * (REMIND not in again or len(again) > 400)
    with open(talk, "a", encoding="utf-8") as more:
        more.write(json.dumps({"type": "system", "subtype": "compact_boundary"}) + "\n")
    bad += ["later did not give them again after a compaction"] * (not answer("--later", given, tmp / "st"))
    mixed = tmp / "mixed.jsonl"                             # one typed prompt and two hook-injected turns count 1
    mixed.write_text("".join(json.dumps(r) + "\n" for r in [
        {"type": "user", "message": {"content": "why does it cost more?"}},
        {"type": "user", "message": {"content": [{"type": "text", "text": "<system-reminder>x</system-reminder>"}]}},
        {"type": "user", "message": {"content": "<task-notification>done</task-notification>"}}]), encoding="utf-8")
    bad += ["injected turns were counted as prompts"] * (prompts_so_far(str(mixed)) != 1)
    bad += ["no plugin, no fallback"] * (plugin_rules(tmp / "none.json") != "")
    for item in bad:
        print("  " + item)
    print("CAVE LINE FAILED" if bad else "CAVE LINE OK")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    event = next((a for a in argv if a in EVENT), "--start")
    try:
        given = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        given = {}
    said = answer(event, given if isinstance(given, dict) else {})
    if said:
        print(said)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
