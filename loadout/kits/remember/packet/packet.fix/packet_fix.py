"""A resume starts from one fixed position, not a summary: the last commit, the next three moves, one command.

    UserPromptSubmit hook:  python -S -B .claude/hooks/packet_fix.py --hook   'next: a; b; c' and 'fix: <command>' are
                                                                              kept; 'next: done' clears both
    SessionStart hook:      python -S -B .claude/hooks/packet_fix.py --hook   startup|clear|resume: about ten lines, silent if none kept
    python packet_fix.py --selftest

State in the git folder (packet_fix.json), never tracked. The commit is read at resume, so it is always the real last one.
A `fix:` is kept only when it is a command: its first word is a program on this computer or a file of the repo, or a
flag follows it; "Fix: the search is slow" is an ordinary request and is left alone. When commits were made since the
packet was kept, the next start names them, gives the packet once more and drops it, so no later session is sent back
to finished work.
Core only: the moves and the command are what the session itself wrote with the two prompts; nothing is guessed from the
transcript, and "tests pass" is not tracked.
"""

from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME = "packet_fix.json"
PROSE = set("the a an it its this that these those my our your their any every some what why how when where so".split())
TALK = set("the is are it in and with when so".split())       # one of these anywhere outside quotes: a sentence


def is_command(top: Path, text: str) -> bool:
    """A command, not a request: `make it fast` and `find the bug` begin with programs too, so a word of prose next is a no."""
    words = [w for w in text.split() if not re.fullmatch(r"[A-Za-z_]\w*=\S*", w)]
    said = {w.lower().strip(",.;") for w in re.sub(r"\"[^\"]*\"|'[^']*'", "", text).split()}
    if not words or said & TALK or (len(words) > 1 and words[1].lower() in PROSE):
        return False
    return bool(shutil.which(words[0]) or (top / words[0]).is_file() or
                (re.fullmatch(r"[a-z][\w./-]*", words[0]) and any(re.match(r"--?[A-Za-z]", w) for w in words[1:])))


def reply(ev: dict) -> dict | None:
    top, state = kit.root(ev), None
    if ev.get("hook_event_name") == "UserPromptSubmit":
        want = kit.prompt(ev).strip()
        match = re.match(r"(next|fix):\s*(.+)", want, re.I | re.S)
        if not match:
            return None
        state = kit.load(top, NAME)
        if match.group(2).strip().lower().rstrip(".!") in ("done", "none", "clear"):
            kit.save(top, NAME, {})
            return kit.context("UserPromptSubmit", "[fix] cleared: the next session is given no moves and no command") if state else None
        if match.group(1).lower() == "fix" and not is_command(top, match.group(2)):
            return None
        state["at"] = kit.git(top, "rev-parse", "HEAD").strip()
        if match.group(1).lower() == "next":
            state["moves"] = [m.strip() for m in match.group(2).split(";") if m.strip()][:3]
        else:
            state["command"] = " ".join(match.group(2).split())[:200]
        kit.save(top, NAME, state)
        return kit.context("UserPromptSubmit", f"[fix] kept: {len(state.get('moves', []))} moves, command {'set' if state.get('command') else 'not set'}")
    state = kit.load(top, NAME)
    if not state.get("moves") and not state.get("command"):
        return None
    last = kit.git(top, "log", "-1", "--format=%h %s").strip() or "no commit"
    lines = [f"[fix] fixed at: {last}", "next three moves:"]
    lines += [f"  {i}. {m}" for i, m in enumerate(state.get("moves", []), 1)]
    if state.get("command"):
        lines.append(f"one command that takes the fix: {state['command']}")
    since = kit.git(top, "log", "--format=%s", f"{state['at']}..HEAD").splitlines() if state.get("at") else []
    if since or not state.get("at"):
        kit.save(top, NAME, {})
        lines.append(f"commits since these were kept: {'; '.join(s[:70] for s in since[:4]) or 'not known'}. Some moves may be done: check. "
                     "This is the last time they are given; `next: a; b` keeps new ones.")
    return kit.context("SessionStart", "\n".join(lines))


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke with nothing kept"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on plain prompt"] * (reply(ev("UserPromptSubmit", prompt="hello next week")) is not None)
    reply(ev("UserPromptSubmit", prompt="next: write test; run it; commit; and a fourth"))
    reply(ev("UserPromptSubmit", prompt="fix: pytest -q tests/test_a.py"))
    said = (reply(ev("SessionStart")) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["no commit"] * ("first" not in said)
    bad += ["moves"] * ("  3. commit" not in said or "fourth" in said.replace("commit; and a fourth", ""))
    bad += ["command"] * ("pytest -q tests/test_a.py" not in said)
    bad += ["too long"] * (len(said.splitlines()) > 10)
    say = lambda text: str(reply(ev("UserPromptSubmit", prompt=text)) or "")
    begin = lambda: str(reply(ev("SessionStart")) or "")
    for text in ("Fix: the search is slow, make it fast", "fix: make it fast", "Fix: find the bug in store.py", "fix: test_store fails on Mondays",
                 "Fix: handle --json in the exporter"):
        bad += [f"a request was kept as a command: {text}"] * bool(say(text))
    bad += ["an ordinary request replaced the kept command"] * ("pytest -q tests/test_a.py" not in begin())
    kit.git(top, "commit", "-q", "--no-verify", "--allow-empty", "-m", "wrote the test")
    late = begin()
    bad += ["after a newer commit the moves were given as if none was done"] * ("write test" not in late or "wrote the test" not in late or "may be done" not in late)
    bad += ["finished moves were given to every later session"] * bool(begin())
    say("next: one; two"), say("fix: git status")
    bad += ["`next: done` did not clear both"] * ("cleared" not in say("next: done") or bool(begin()))
    return kit.report("PACKET FIX", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
