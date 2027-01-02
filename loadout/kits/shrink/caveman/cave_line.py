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
gets a few words, after the 2026-11-07 "what is s5o?" incident), `terse`, or `tight` (2026-12-18: the third-party
plugin's ultracave rules cut to what did the work there, two bad/good pairs and "then cut again", at session start
only and with no line per prompt; --start only, the other events read it as terse). `off` gives nothing.

"stop caveman", "caveman off" or "normal mode" typed in the session turns the lines for a person off until "caveman mode
on" or /caveman: read back from the transcript, so it holds after a compaction or a resume. The words and the safety
exception are caveman's (JuliusBrussee/caveman, Apache-2.0).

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
        "command, code and error string verbatim. Code, commits, files and docs: normal prose. "
        "Full sentences for security warnings, confirming anything irreversible, and steps the person must follow.")
TIGHT = ("Reply style (caveman.core tight): every reply to a person is payload only. "
         "Answer what was asked, then stop: no background, no examples, no offers, no recap, each fact once. "
         "Fragments where the order stays clear; one word when one word is enough. Then cut again.\n"
         "Bad: \"Yes, that should work, though you'll want a null check first.\" Good: \"Yes. Null check first.\"\n"
         "Bad: \"The component re-renders because an inline object prop creates a new reference each render.\" "
         "Good: \"Inline object prop, new ref, re-render. `useMemo`.\"\n"
         "Never cut: code, commands, paths, numbers, error strings, not/never/only, a doubt, anything odd in the data. "
         "The person must act or asks how: these rules stop. Numbered steps for a beginner, none skipped: where to "
         "click, the exact command and where to type it, how to check each step worked, what success looks like. "
         "Full sentences also for: a security warning, a confirm before something irreversible, a fragment with "
         "two readings. "
         "Saved text (code, commits, files, docs): normal prose.\n"
         # Terse Opus broke 7 of 48 renames in silence, 0 of 48 in normal style. With this line 0 of 16, among 60 files 0 of 16.
         # Measured word for word (arms/terse-doubt.md, BLIND.md of 2026-12-24_where-claude-breaks): change it, measure it.
         "Renaming or removing a function: search for parts of its name; a caller may build it from pieces "
         "(\"do_\" + word) or spell it clean-rows.")
GLOSS = " An id, file name or coined term the reader may not know: a few plain words on first use."
GATE = ("Reply terse (caveman.gate): fragments, no filler or recap, every fact and number kept; "
        "warnings, irreversible actions and steps in full sentences.")
SUB = ("Report style (caveman.sub): your final report goes to another model, not a person. Fragments only: "
       "findings, paths with line numbers, verbatim errors. No preamble, no recap, nothing it did not ask for.")
EVENT = {"--start": "SessionStart", "--prompt": "UserPromptSubmit", "--sub": "SubagentStart", "--later": "UserPromptSubmit"}
AFTER = 2
REMIND = "Caveman ultracave still on (caveman.later): terse fragments, every fact kept; warnings and steps in full."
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
                count += isinstance(content, str) or (isinstance(content, list) and any(
                    isinstance(c, dict) and c.get("type") == "text" for c in content))
    except OSError:
        return 0
    return count


LEAD = r"(?:^|[.!?]\s+)\s*(?:(?:ok|okay|thanks|please|now),?\s+)*"    # the words are an order, not a mention
OFF = (r"(?:stop|disable|turn off|quit)\s+(?:the\s+)?caveman\b|caveman(?:\s+mode)?\s+off\b|"
       r"(?:(?:go|switch|return)\s+)?(?:back\s+)?(?:to\s+)?normal\s+mode(?=\s*(?:please|again)?\s*(?:$|[.!?,;]))")
ON = r"/(?:caveman:)?(?:caveman|ultracave)\b(?!\s+off)|caveman(?:\s+mode)?\s+on\b"
SWITCH = re.compile(f"{LEAD}(?:(?P<off>{OFF})|(?P<on>{ON}))", re.I)
HINT = re.compile(rb"[Cc][Aa][Vv][Ee][Mm][Aa][Nn]|[Nn]ormal\s+[Mm]ode")
QUOTED = re.compile(r'(["`])(?:(?!\1).)*\1')                          # a prompt that quotes the words gives no order


def typed_prompts(transcript: str):
    """The text of each prompt the person typed that could hold a switch; summaries, tool results and metadata are not."""
    try:
        raw = Path(transcript).read_bytes()
    except OSError:
        return
    end = 0
    for found in HINT.finditer(raw):                                 # only the lines that hold the words are parsed
        if found.start() < end:
            continue
        end = raw.find(b"\n", found.start())
        end = len(raw) if end < 0 else end
        line = raw[raw.rfind(b"\n", 0, found.start()) + 1:end]
        try:
            row = json.loads(line)
            if row["type"] != "user" or row.get("isMeta") or row.get("isCompactSummary") or row.get("isSidechain"):
                continue
            content = row["message"]["content"]
            if isinstance(content, str):
                yield content
            else:
                yield from (part["text"] for part in content if part.get("type") == "text")
        except (ValueError, KeyError, TypeError, AttributeError):
            continue


def caveman_off(transcript: str, prompt: str = "") -> bool:
    """True when the last switch the person typed, in the transcript or this prompt, was off."""
    off = False
    for text in [*typed_prompts(transcript), prompt]:
        for found in SWITCH.finditer(QUOTED.sub(" ", text)):
            off = found.group("off") is not None
    return off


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
ASKS = re.compile(r"\?|^\s*(what|why|how|which|who|when|where|is|are|does|do|did|should|can|could|would|explain|"
                  r"tell|describe|summari[sz]e|address|compare|walk me)\b", re.I | re.M)


def line(event: str, prompt: str = "", style: str | None = None) -> str:
    style = (style or os.environ.get("GHM_CAVE") or "gloss").strip().lower()
    if style == "off":
        return ""
    if event == "--sub":
        return SUB
    if event == "--prompt":
        return GATE + (GLOSS if style == "gloss" else "") if ASKS.search(prompt or "") else ""
    return TIGHT if style == "tight" else CORE + (GLOSS if style == "gloss" else "")


def answer(event: str, given: dict, state: Path | None = None) -> str:
    state = state or Path(__file__).resolve().parent / ".cave_later"
    prompt = str(given.get("prompt") or "")
    if event != "--sub" and caveman_off(str(given.get("transcript_path") or ""), prompt):   # a report has no reader to ask
        return ""
    said = later(given, state) if event == "--later" else line(event, prompt)
    return json.dumps({"hookSpecificOutput": {"hookEventName": EVENT[event], "additionalContext": said}}) if said else ""


def selftest() -> int:
    bad = []
    bad += ["start gives nothing"] * (not line("--start", style="terse"))
    bad += ["gloss is not added by default"] * (GLOSS not in line("--start", style="gloss"))
    bad += ["off still speaks"] * bool(line("--start", style="off") or line("--sub", style="off"))
    bad += ["a question got no line"] * (not line("--prompt", "what is s5o?", "terse"))
    bad += ["an explanation got no line"] * (not line("--prompt", "Explain the cache cost", "terse"))
    bad += ["a build order got a line"] * bool(line("--prompt", "Add rent_csv beside rent() and run the tests", "terse"))
    bad += ["tight is not the tight rules at a start"] * (line("--start", style="tight") != TIGHT)
    bad += ["tight is over 190 words, or loses the steps rule"] * (
        len(TIGHT.split()) > 190 or "Numbered steps for a beginner, none skipped" not in TIGHT)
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
    bad += ["no plugin, no fallback"] * (plugin_rules(tmp / "none.json") != "")
    bad += ["the default rules have no safety exception"] * any("warnings" not in rule for rule in (CORE, GATE, REMIND))
    off = tmp / "off.jsonl"
    def typed(*prompts, **more):
        off.write_text("".join(json.dumps({"type": "user", "message": {"content": p}, **more}) + "\n" for p in prompts),
                       encoding="utf-8")
        return {"session_id": "s2", "transcript_path": str(off)}
    for words in ("normal mode", "Normal mode please.", "ok, stop caveman", "Thanks. Go back to normal mode", "caveman off"):
        bad += [f"{words!r}: the rules came back after a compaction"] * bool(answer("--start", typed(words, "next")))
    for words in ("how do I leave vim normal mode?", 'the card says "stop caveman" to end it', "normal mode of a list"):
        bad += [f"{words!r} switched caveman off"] * (not answer("--start", typed(words)))
    bad += ["'caveman mode on' did not bring it back"] * (not answer("--start", typed("normal mode", "caveman mode on")))
    bad += ["a compaction summary that quotes the words switched it off"] * (
        not answer("--start", typed("stop caveman", isCompactSummary=True)))
    bad += ["the prompt that says stop still got a line"] * bool(
        answer("--prompt", {"prompt": "stop caveman. why is it slow?"}))
    bad += ["a question after 'normal mode' got a line"] * bool(
        answer("--prompt", {**typed("normal mode"), "prompt": "why is it slow?"}))
    bad += ["'later' spoke after 'normal mode'"] * bool(answer("--later", typed("normal mode", "a", "b"), tmp / "st2"))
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
