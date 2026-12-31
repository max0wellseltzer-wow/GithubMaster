"""ghm-guide's parity cases: the events each port in guide.cpp is run on, beside its Python script. Written by hand.

parity.py imports CASES from here (same format as its own). Clock-bound state is set up so the answer does not hang
on the second the test runs: a timebox started minutes ago, a fixed README time, prompt-log times written fixed.
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from parity import git, plain, say

TERMS_STAMP = 1_700_000_000_123_456_789


def stop(**more) -> dict:
    return {"hook_event_name": "Stop", **more}


def start(source: str = "startup", **more) -> dict:
    return {"hook_event_name": "SessionStart", "source": source, **more}


def put(top: Path, name: str, text, *, stamp: int | None = None) -> None:
    path = top / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    if stamp:
        os.utime(path, ns=(stamp, stamp))


def commit(top: Path, message: str) -> None:
    git(top, "add", "-A")
    git(top, "commit", "-qm", message)


def state(top: Path, name: str, value) -> None:
    (top / ".git" / name).write_text(json.dumps(value), encoding="utf-8")


# ---- setups -------------------------------------------------------------------------------------------------
README = """# T

| Word | Means |
|---|---|
| `scope` | the folder a session may edit |
| **C++** | a language |
| wtf | what the fault |
|  | no word |
| a|b | split |
| scope | said twice |
| Café | coffee place |
| ---- | :--: |
| Straße | a street |
| ſhip | an old ship |
plain text ends the table
| ghost | not in a table |

| WORD | MEANS |
| savepoint | a commit to go back to |
| Name | Value |
| x | y |
"""


def readme(top: Path) -> None:
    put(top, "README.md", README, stamp=TERMS_STAMP)


def readme_changed(top: Path, stamp: int) -> None:
    put(top, "README.md", README.replace("a language", "a language, changed"), stamp=stamp)


def one_commit(top: Path) -> None:
    put(top, "kept.txt", "k")
    commit(top, "first")


def breathing(top: Path) -> None:
    one_commit(top)
    for n in range(3):
        put(top, f"new{n}.txt", "n")
    state(top, "breath-commit.json", {"old": {"head": "x", "turns": 3, "said": 0},
                                     "s5": "not a mark", "s6": {"turns": 1}})


def used(session: str) -> dict:
    return {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_input": {"command": "ls"}, "session_id": session}


def boxes(top: Path) -> None:
    now = time.time()
    state(top, "timebox-minutes.json", {
        "s8": {"start": now - 150, "minutes": 30, "prompts": 4},          # 27.5 left: "28 minutes left"
        "s9": {"start": now - 40.5 * 60, "minutes": 10, "prompts": 0},   # 30.5 over: "(30 over)"
        "s7": 5, "s6": {"start": 1.0, "prompts": 0}, "s5": {}})


def capsules(top: Path) -> None:
    state(top, "capsule-date.json", {"items": [
        {"date": "1999-01-01", "msg": "from before", "made": "1998-12-31", "done": False},
        {"date": "2001-01-01", "msg": "told already", "made": "2000-01-01", "done": True},
        {"date": "2999-01-01", "msg": "not yet", "made": "2000-01-01", "done": False}]})


def capsules_broken(top: Path) -> None:
    state(top, "capsule-date.json", {"items": [{"date": 5, "done": False}]})


def logged(top: Path) -> None:
    state(top, "prompts-log.json", {"items": [
        {"time": "2026-01-01 10:0%d" % n, "session": "session-%d-long-id" % n, "prompt": "prompt   %d\nwith lines" % n}
        for n in range(4)]})


def fixed_times(top: Path) -> None:
    """The hook writes the clock's minute; set each well-formed one to a fixed time so both sides show the same."""
    path = top / ".git" / "prompts-log.json"
    got = json.loads(path.read_text(encoding="utf-8"))
    for item in got["items"]:
        if re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", item["time"]):
            item["time"] = "2026-02-02 02:02"
    path.write_text(json.dumps(got), encoding="utf-8")


def since(top: Path) -> None:
    one_commit(top)


def arrivals(top: Path, commits: int, per: int, tag: str = "d") -> None:
    for n in range(commits):
        for k in range(per):
            put(top, f"{tag}{n}/f{k}.txt", f"{n} {k}")
        commit(top, f"change {tag}{n}: ünïcode subject")


def todos(top: Path) -> None:
    put(top, "old.py", "# TODO in the 11th commit back: not seen\n")
    commit(top, "old")
    marks = ["# TODO fix this", "x = 1  # FIXME later", "XXXX not one", "todo lower", "HACK: yes", "éTODO no",
             "é TODO yes", "TODOS no", "_XXX no", "  XXX   ", "bad \xff byte TODO", "++ TODO looks like a header",
             "#TODO" + " long" * 40]
    for n in range(10):
        lines = marks[n % len(marks)] + "\n" + (marks[(n + 5) % len(marks)] + "\n" if n % 2 else "")
        put(top, f"src/m{n}.py", lines.encode("utf-8", "surrogateescape").replace(b"\xc3\xbf", b"\xff"))
        commit(top, f"m{n}")
    put(top, "src/m3.py", "that one is done\n")               # gone from its file; a name with a space; a piece's own source
    put(top, "src/a b.md", "- TODO twice\n")
    put(top, "src/café.md", "  TODO an accent in the name\n")
    put(top, ".claude/hooks/p.py", "# TODO not this project's\n")
    commit(top, "m10")
    put(top, "src/a b.md", "\n")
    commit(top, "m11")
    put(top, "src/a b.md", "  - TODO twice\n")
    commit(top, "m12")


SAYS = ["how do I install it", "HOW TO fix", "footsteps", "setup the db", "set up the db", "set  up", "installation",
        "walk me through it", "Walk Me Through", "how do it", "\u201chow to\u201d quoted", "tell me the steps.",
        "ſteps please", "İnstall now", "steps_x", "stepsé", "steps\u2014now", "", "nothing here"]
PASTED = "\n".join(f"{n}. the next steps again, NOTHING WORKS, install line {n}" for n in range(30))      # over hookkit.ASK_LONG
PASTES = ["What do you make of this?\n\n" + PASTED + "\n\nThanks", "how to fix this again?\n\n" + PASTED, PASTED,
          "Look:\n```\n" + "how to install again\n" * 80 + "```\nIt runs", "one\n\nthe steps again\n\n" + "\u2022 x\n" * 700 + "\n\nlast",
          "\u0663) steps again\n" * 90, "1.steps again " * 100, "a\n\n" + "| steps |\n# again\n> wtf\n" * 80 + "\n\n  \n\nend", "\u00e9" * 1190 + " how to",
          "\u00e9" * 1194 + " how to again", "x\u2028- steps again\n" * 100]
MOODS = ["fix it", "it is still BROKEN", "doesnt work", "x", "WHY DOES THIS FAIL", "ALPHA BETA", "ALPHA BETA",
         "again!", "AGAİN", "ſame error", "it doesn't work", "nope", "x", "x", "regain", "WTF", "  ", "ÉTAT GRAVE NOW",
         "Ünïcode  Lower  CASE", "ünïcode lower case", "!!", "fine"]

CASES = {
    "guide_steps": ("kits/guide/guide/guide.steps/guide_steps.py", [], plain, lambda t: [
        *[say(s) for s in SAYS + PASTES], {"hook_event_name": "UserPromptSubmit"},
        {"hook_event_name": "UserPromptSubmit", "prompt": 5}], {}),
    "guide_terms": ("kits/guide/guide/guide.terms/guide_terms.py", [], readme, lambda t: [
        say("what is the scope here"), say("scopes and telescope"), say("C++ and CAFÉ"), say(""), say("   "),
        say("SCOPE c++ wtf café savepoint a"), say("STRASSE or straße"), say("ship ſhip SHIP"), say("ghost"),
        lambda: readme_changed(t, TERMS_STAMP), say("C++ again"),          # same time: the cache is used
        lambda: readme_changed(t, TERMS_STAMP + 1), say("C++ again"),      # new time: read again
        lambda: state(t, "guide-terms.json", {"mtime": TERMS_STAMP + 1, "terms": {"x": 1, "y": True, "": "z"}}),
        say("x y z"),
        lambda: state(t, "guide-terms.json", {"mtime": TERMS_STAMP + 1, "terms": ["x"]}), say("x"),
        lambda: state(t, "guide-terms.json", [1]), say("x")], {}),
    "guide_terms (no readme)": ("kits/guide/guide/guide.terms/guide_terms.py", [], plain, lambda t: [
        say("scope"), lambda: (t / "README.md").mkdir(), say("scope")], {}),
    "breath_commit": ("kits/limit/breath/breath.commit/breath_commit.py", [], breathing, lambda t: [
        *[stop() for _ in range(9)], stop(session_id="s2"), stop(session_id=""), stop(session_id="old"),
        stop(session_id="s5"), stop(session_id="s6"), lambda: commit(t, "save"), *[stop() for _ in range(9)],
        lambda: put(t, "late.txt", "l"), *[stop() for _ in range(9)]], {}),
    "breath_commit (no commits)": ("kits/limit/breath/breath.commit/breath_commit.py", [], plain, lambda t: [
        *[stop() for _ in range(9)], lambda: put(t, "a.txt", "a"), *[stop() for _ in range(9)]], {}),
    "timebox_minutes": ("kits/limit/timebox/timebox.minutes/timebox_minutes.py", [], boxes, lambda t: [
        say("hello"), say("timebox: 30"), *[say("go") for _ in range(5)], say("TIMEBOX: OFF"), say("go"),
        say("timebox: 15min"), say("  timebox:007 go"), say("timebox: off2"), say("timebox: off"),
        say("timebox: \u0663", "s4"), say("TİMEBOX: 2", "s3"), say("go", "s8"), say("go", "s9"), say("go", "s7"),
        say("go", "s6"), say("go", "s5"), say("timebox: 0", "s2"), say("go", "s2"),
        *[say(f"timebox: {a}", f"t{n}") for n, a in enumerate((
            "1h", "90m", "1h30", "1.5h", "2 hours", "45 minutes of cleanup", "20, then stop", "30 fix it", "soon", "1.5", "1h 30m",
            "2 HOURS 5 min.", "off.", "Off;", "it's \"no\" time at all, really", "\u0661h\u0663", "h", "1hx", "1h 5", "5 h", "00h07", "é"))],
        used("s9"), used("s9"), used("s8"),
        used("s7"), used("s6"), used("none"),
        say("go", "s9")], {}),
    "capsule_date": ("kits/remember/capsule/capsule.date/capsule_date.py", ["--hook"], capsules, lambda t: [
        say("capsule: 2000-01-02 old note"), say("capsule: 2999-01-01 future"), say("capsule: 2026-02-30 bad"),
        say("capsule: 0000-01-01 bad"), say("capsule: \u0662\u0660\u0662\u0666-01-01 arabic"),
        say("  capsule:2001-05-05   spaced  msg  \n"), say("capsule: 2004-02-29 leap\nsecond line"),
        say("Capsule: 2000-01-01 x"), say("capsule: 2000-01-01"), say("capsule: 2000-01-01x y"), say("hi"),
        start(), start("compact"), {"hook_event_name": "PreToolUse", "tool_name": "Bash"}], {}),
    "capsule_date (broken state)": ("kits/remember/capsule/capsule.date/capsule_date.py", ["--hook"],
                                    capsules_broken, lambda t: [start(), say("capsule: 2000-01-01 x"), say("hi")], {}),
    "prompts_log": ("kits/remember/prompts/prompts.log/prompts_log.py", ["--hook"], logged, lambda t: [
        start("compact"), start("startup"), say(""), say("  \n"), start("clear"),
        *[say(f"prompt {n}  é\tx", f"sess{n}-abcdefghij") for n in range(28)], say("é" * 600),
        {"hook_event_name": "UserPromptSubmit", "prompt": "no session", "session_id": ""},
        lambda: fixed_times(t), start("clear"), start("resume"),
        say("p", "\udfff"),                     # a lone surrogate kept as json.dumps writes it (fuzz, 2026-12-13)
        say("x\ud800\ud800y\ud800A", "z2")], {}),    # a high half alone: the \u after it is read on its own
    "watch_mood": ("kits/watch/watch/watch.mood/watch_mood.py", [], plain, lambda t: [
        *[say(m) for m in MOODS], *[say(p, f"p{n}") for n, p in enumerate(PASTES)], *[say("same error", f"m{n}") for n in range(22)], say("again", "m0"),
        say("again", ""), lambda: state(t, "watch-mood.json", {"s1": {"seen": "x", "gap": 3}}), say("hi"),
        lambda: state(t, "watch-mood.json", {"s1": {"seen": [], "gap": "3"}}), say("hi"),
        lambda: state(t, "watch-mood.json", {"s1": {"seen": [], "gap": 8.5}}), say("again"),
        lambda: state(t, "watch-mood.json", {"s1": {"seen": [], "gap": True}}), say("again"),
        *[{**say("", "z0"), "prompt": zero} for zero in (0, -0.0, 0.0)],   # str(0 or ""): no prompt (fuzz, 2026-12-13)
        {**say("", "z1"), "prompt": 7}], {}),
    "watch_since": ("kits/watch/watch/watch.since/watch_since.py", [], since, lambda t: [
        start(), stop(), start(), lambda: arrivals(t, 10, 2), start(), start(), stop(),
        lambda: arrivals(t, 1, 1, "e"), start(), lambda: state(t, "watch-since.json", {"head": "deadbeef"}), start(),
        lambda: state(t, "watch-since.json", {"head": 5}), start(),
        lambda: state(t, "watch-since.json", {"head": ""}), start()], {}),
    "watch_since (no commits)": ("kits/watch/watch/watch.since/watch_since.py", [], plain, lambda t: [
        start(), stop(), start()], {}),
    "watch_todos": ("kits/watch/watch/watch.todos/watch_todos.py", [], todos, lambda t: [start()], {}),
    "watch_todos (none)": ("kits/watch/watch/watch.todos/watch_todos.py", [], plain, lambda t: [
        start(), lambda: one_commit(t), start()], {}),
}


def selftest() -> int:
    """Every case here reaches its Python hook, and the hook answers each event (parity.check_cases)."""
    import parity
    return parity.check_cases(CASES, "CASES_GUIDE")


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if sys.argv[1:] == ["--selftest"]:
        if not sys.flags.utf8_mode:      # the cases hold non-ASCII text (commit messages, prompts); a C locale cannot pass it on
            import subprocess
            sys.exit(subprocess.run([sys.executable, "-B", "-X", "utf8", __file__, "--selftest"]).returncode)
        sys.exit(selftest())
