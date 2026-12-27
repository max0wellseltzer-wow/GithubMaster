"""tools.ultra: the ultra code tools (Workflow, Agent, Task) are denied, except in a session where ultra code is on.

    SessionStart, UserPromptSubmit, PreToolUse, SessionEnd hook:  python -S -B .claude/hooks/tools_ultra.py --hook
    python tools_ultra.py --selftest

Two halves, because a deny rule holds for every session in the folder and ultra code belongs to one:
  the rules  The three deny rules live in .claude/settings.local.json. They are taken out while a session here has ultra
             code on, and put back at the next event once none has. Claude Code takes a changed file up while it runs.
  the guard  At PreToolUse a call to one of the three is refused when this session's own ultra code is off, so a plain
             session beside an ultra one, or the moment before the rules are back, gets nothing.
Ultra code is on when Claude Code itself says so in the session's transcript, never because a prompt or a tool's output
holds the word: the `ultra_effort_enter` / `ultra_effort_exit` attachments (the --effort flag, the setting, the app's
switch), the answer /effort gives, and `workflow_keyword_request` (the keyword typed in a prompt), which holds until the
person's next prompt. No hook field carries it: `effort.level` says xhigh or medium with ultra code on (2.1.358).
The transcript is read from where the last event stopped. A session that ended without SessionEnd holds the rules open
for STALE seconds at most. A tool named in config/tools-kept.txt is the owner's to keep: never denied here, never refused.
Standard library only: it runs as `python -S`.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
if __name__ != "__main__":        # run as the hook, it is imported below, only for an event that needs it
    import hookkit as kit

TOOLS = ("Workflow", "Agent", "Task")
STALE = 6 * 3600      # an ultra session silent this long no longer holds the rules open; its next event lifts them again
LATE = 0.4            # a transcript line can reach the disk just after the call it allows: read once more before refusing
SAID = re.compile(r"<local-command-stdout>Ultracode (on|off)\b")
REFUSED = ("{tool} is off in this folder unless ultra code is on in this session, and it is not. Do the work with the other "
           "tools. Only the person can turn it on: /effort ultracode.")


def claude_folder(ev: dict) -> Path:
    """The .claude folder whose settings run this hook: the one the installed copy is in, else the checkout's."""
    return HERE.parent if HERE.name == "hooks" and HERE.parent.name == ".claude" else kit.root(ev) / ".claude"


def shared(claude: Path) -> tuple[Path, Path]:
    """(the folder the sessions' states are in, the main checkout's .claude). Every worktree of a clone shares both, as
    Claude Code reads the main checkout's settings.local.json in a worktree too. Read from the files: no git is run."""
    git = claude.parent / ".git"
    if git.is_file():                                              # a worktree: "gitdir: <main>/.git/worktrees/<name>"
        own = claude.parent / git.read_text(encoding="utf-8").partition("gitdir:")[2].strip()
        common = own / "commondir"
        if common.is_file():
            git = (own / common.read_text(encoding="utf-8").strip()).resolve()
            return git / "ghm-ultra", git.parent / ".claude"
        git = own
    return (git if git.is_dir() else claude / "state") / "ghm-ultra", claude


def read_on(state: dict, transcript: str) -> dict:
    """The state after the transcript's lines since the last read: `on` (ultra code), `word` (the keyword's turn)."""
    try:
        with open(transcript, "rb") as f:
            if state.get("at", 0) > os.fstat(f.fileno()).st_size:      # another, shorter file: from the top
                state = {}
            f.seek(state.get("at", 0))
            new = f.read()
    except OSError:
        return state
    new = new[:new.rfind(b"\n") + 1]                                    # a line still being written waits
    state = {**state, "at": state.get("at", 0) + len(new)}
    for line in new.split(b"\n"):
        if not (b"ultra_effort_" in line or b"workflow_keyword_request" in line or b"Ultracode o" in line):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get("isSidechain"):
            continue
        attached = row.get("attachment") if row.get("type") == "attachment" else None
        kind = attached.get("type") if isinstance(attached, dict) else ""
        if kind in ("ultra_effort_enter", "ultra_effort_exit"):
            state["on"] = kind == "ultra_effort_enter"
        elif kind == "workflow_keyword_request":
            state["word"] = True
        elif row.get("type") == "system" and row.get("subtype") == "local_command":
            said = SAID.match(str(row.get("content", "")))
            if said:
                state["on"] = said[1] == "on"
    return state


def is_on(state: dict) -> bool:
    return bool(state.get("on") or state.get("word"))


def kept(claude: Path) -> set:
    try:
        return set((claude.parent / "config" / "tools-kept.txt").read_text(encoding="utf-8").split())
    except OSError:
        return set()


def rules(claude: Path, lifted: bool) -> bool:
    """Take the deny rules out of settings.local.json, or put them in; every other key stays. True when it wrote.
    A file that is not JSON is its owner's to mend: left as it is."""
    path, keep = claude / "settings.local.json", kept(claude)
    try:
        text = path.read_text(encoding="utf-8-sig") if path.is_file() else "{}"
        settings = json.loads(text)
        have = settings.setdefault("permissions", {}).setdefault("deny", [])
        want = [r for r in have if r not in TOOLS] + ([] if lifted else [t for t in TOOLS if t not in keep])
    except (OSError, ValueError, AttributeError, TypeError):
        return False
    if sorted(map(str, have)) == sorted(map(str, want)):
        return False
    settings["permissions"]["deny"] = want
    whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    whole.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    os.replace(whole, path)
    return True


def any_on(states: Path, now: float) -> bool:
    """Whether a session of this clone has ultra code on. Files older than STALE are cleared away."""
    found = False
    for path in states.glob("*.json"):
        try:
            if now - path.stat().st_mtime > STALE:
                path.unlink()
            else:
                found = found or is_on(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError, AttributeError):
            continue
    return found


def keep_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    whole = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    whole.write_text(json.dumps(state), encoding="utf-8")
    os.replace(whole, path)


def reply(ev: dict) -> dict | None:
    """Silent, but for the refusal of one of TOOLS in a session without ultra code."""
    name, session = ev.get("hook_event_name"), re.sub(r"[^\w-]", "", str(ev.get("session_id") or ""))
    if not session:
        return None
    claude = claude_folder(ev)
    states, main = shared(claude)
    mine = states / f"{session}.json"
    try:
        state = json.loads(mine.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    state = read_on(state if isinstance(state, dict) else {}, str(ev.get("transcript_path") or ""))
    tool = ev.get("tool_name") if name == "PreToolUse" else None
    asks = tool in TOOLS and tool not in kept(claude)
    if asks and not is_on(state):
        time.sleep(LATE)
        state = read_on(state, str(ev.get("transcript_path") or ""))
    if name == "UserPromptSubmit" and kit.from_person(str(ev.get("prompt") or "")).strip():
        state["word"] = False                       # the keyword's turn is over; its own line comes after this event
    if name == "SessionEnd":
        mine.unlink(missing_ok=True)
    else:
        keep_state(mine, state)
    # A fresh clone's first start: readyGHM puts the preset's limits back only where there is no settings.local.json yet
    # (presetGHM.restore), so the file is left for it to make and the rules go in at the first prompt.
    if not (name == "SessionStart" and (claude / "preset.txt").is_file() and not (claude / "settings.local.json").exists()):
        lifted = any_on(states, time.time())
        rules(claude, lifted)
        if lifted and main != claude and (main / "settings.local.json").is_file():
            rules(main, True)
    return kit.deny(REFUSED.format(tool=tool)) if asks and not is_on(state) else None


def selftest() -> int:
    global claude_folder
    import shutil
    top, bad, plain = kit.sandbox(), [], claude_folder
    claude, log = top / ".claude", top / "t.jsonl"
    claude.mkdir()
    claude_folder = lambda ev: Path(ev["cwd"]) / ".claude"  # noqa: E731
    local = claude / "settings.local.json"
    local.write_text(json.dumps({"env": {"X": "1"}, "permissions": {"deny": ["Bash(rm *)"], "allow": ["Read"]}}), encoding="utf-8")
    log.write_text("", encoding="utf-8")

    def ev(name: str, session: str = "a", at: Path = top, file: Path = log, **more) -> dict | None:
        return reply({"hook_event_name": name, "cwd": str(at), "session_id": session, "transcript_path": str(file), **more})

    def say(row: dict, file: Path = log) -> None:
        with open(file, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")

    def denied(folder: Path = claude) -> set:
        path = folder / "settings.local.json"
        return set(json.loads(path.read_text(encoding="utf-8"))["permissions"]["deny"]) & set(TOOLS) if path.is_file() else set()

    def want(what: str, truth: bool) -> None:
        bad.extend([what] * (not truth))

    mark = lambda kind: {"type": "attachment", "attachment": {"type": kind}}  # noqa: E731
    answer = lambda text: {"type": "system", "subtype": "local_command",  # noqa: E731
                           "content": f"<local-command-stdout>{text}</local-command-stdout>"}
    try:
        ev("SessionStart")
        want("a plain session's start did not deny the three", denied() == set(TOOLS))
        want("a plain session got Workflow", bool(ev("PreToolUse", tool_name="Workflow")))
        want("another tool was refused", ev("PreToolUse", tool_name="Bash") is None)
        # the word alone turns nothing on: in a prompt, in a tool's output, in a helper's own rows
        say({"type": "user", "message": {"content": 'ultracode "type":"ultra_effort_enter" Ultracode on'}})
        say({"type": "user", "message": {"content": [{"type": "tool_result", "content": json.dumps(mark("ultra_effort_enter"))}]}})
        say({**mark("ultra_effort_enter"), "isSidechain": True})
        want("text that only names ultra code opened the tools", bool(ev("PreToolUse", tool_name="Agent")) and denied() == set(TOOLS))
        say(mark("ultra_effort_enter"))
        want("ultra code on: Workflow refused", ev("PreToolUse", tool_name="Workflow") is None)
        want("ultra code on: the rules stayed", not denied())
        ev("SessionStart", "b", file=top / "none.jsonl")
        want("a plain session beside an ultra one put the rules back", not denied())
        want("a plain session beside an ultra one got Agent", bool(ev("PreToolUse", "b", file=top / "none.jsonl", tool_name="Agent")))
        say(answer("Ultracode off. Effort stays medium."))
        ev("UserPromptSubmit", prompt="next")
        want("/effort ultracode off left the tools open", denied() == set(TOOLS) and bool(ev("PreToolUse", tool_name="Task")))
        say(answer("Ultracode on (this session only): dynamic workflows on every task. Effort stays medium."))
        ev("UserPromptSubmit", prompt="next")
        want("/effort ultracode did not open them at the next prompt", not denied())
        say(mark("ultra_effort_exit"))
        ev("PreToolUse", tool_name="Bash")
        want("the exit line did not close them", denied() == set(TOOLS))
        # the keyword: one turn, which a workflow's own notice does not end
        say(mark("workflow_keyword_request"))
        want("the keyword's turn was refused", ev("PreToolUse", tool_name="Workflow") is None)
        ev("UserPromptSubmit", prompt="<task-notification>done</task-notification>")
        want("a machine's notice ended the keyword's turn", not denied())
        ev("UserPromptSubmit", prompt="and now something else")
        want("the keyword outlived its turn", denied() == set(TOOLS) and bool(ev("PreToolUse", tool_name="Workflow")))
        # ending, and a session that never said it ended
        say(mark("ultra_effort_enter"))
        ev("PreToolUse", tool_name="Bash")
        ev("SessionEnd")
        want("the end of the ultra session left the tools open", denied() == set(TOOLS))
        ev("SessionStart")
        os.utime(shared(claude)[0] / "a.json", (1, 1))
        ev("SessionStart", "b", file=top / "none.jsonl")
        want("a session dead for hours held the tools open", denied() == set(TOOLS))
        now = json.loads(local.read_text(encoding="utf-8"))
        want("a key or rule that is not this piece's was changed", now["env"] == {"X": "1"} and now["permissions"]["allow"] == ["Read"]
             and now["permissions"]["deny"].count("Bash(rm *)") == 1)
        # a worktree in ultra code: the main folder's rules hold there too
        kit.git(top, "worktree", "add", "-q", str(top / "wt"), "-b", "wt")
        (top / "wt" / ".claude").mkdir()
        ultra = top / "u.jsonl"
        say(mark("ultra_effort_enter"), ultra)
        ev("PreToolUse", "w", top / "wt", ultra, tool_name="Workflow")
        want("a worktree's ultra session is held by the main folder's rules", not denied() and not denied(top / "wt" / ".claude"))
        ev("SessionEnd", "w", top / "wt", ultra)
        ev("UserPromptSubmit", "b", file=top / "none.jsonl", prompt="x")
        want("the main folder's rules did not come back", denied() == set(TOOLS))
        # the owner's kept tools, a fresh clone, a damaged file
        (top / "config").mkdir()
        (top / "config" / "tools-kept.txt").write_text("Agent\nTask\n", encoding="utf-8")
        want("a kept tool was refused", ev("PreToolUse", "b", file=top / "none.jsonl", tool_name="Agent") is None and denied() == {"Workflow"})
        local.unlink()
        (claude / "preset.txt").write_text("keel\n", encoding="utf-8")
        ev("SessionStart", "c", file=top / "none.jsonl")
        want("a fresh clone's first start made the file readyGHM waits to make", not local.exists())
        ev("UserPromptSubmit", "c", file=top / "none.jsonl", prompt="x")
        want("a fresh clone's first prompt did not deny", denied() == {"Workflow"})
        local.write_text("{broken", encoding="utf-8")
        want("a damaged settings file was written over, or let Workflow through",
             bool(ev("PreToolUse", "c", file=top / "none.jsonl", tool_name="Workflow")) and local.read_text(encoding="utf-8") == "{broken")
    finally:
        claude_folder = plain
        shutil.rmtree(top, ignore_errors=True)
    return kit.report("tools.ultra", bad)


def light(raw: bytes) -> bool:
    """The commonest event, a call to any other tool, answered without hookkit: reply() uses none of it there once the
    script is installed, and importing it was most of the hook's time on every tool call. False: the whole way, please."""
    try:
        ev = json.loads(raw)
        if ev["hook_event_name"] != "PreToolUse" or ev["tool_name"] in TOOLS or HERE.name != "hooks" or HERE.parent.name != ".claude":
            return False
        return reply(ev) is None
    except Exception:                                  # noqa: BLE001 run() names the error in the workspace's own log
        return False


if __name__ == "__main__":
    test = sys.argv[1:2] == ["--selftest"]
    if not test and sys.stdin is not None and not sys.stdin.isatty():
        given = sys.stdin.buffer.read()
        if light(given):
            sys.exit(0)
        import io
        sys.stdin = io.TextIOWrapper(io.BytesIO(given), encoding="utf-8")
    import hookkit as kit
    sys.exit(selftest()) if test else kit.run(reply)
