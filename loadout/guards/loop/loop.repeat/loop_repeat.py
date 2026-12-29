"""loop.repeat: the third identical tool call in a row, after two that gave the same answer, is refused.

    PreToolUse, PostToolUse, UserPromptSubmit hook:  python -S -B .claude/hooks/loop_repeat.py --hook
    python loop_repeat.py --selftest

A session that calls the same tool with the same input again and again, getting the same answer back each time, is
in a loop: every round costs a turn, and the answer will not change by asking again. loop.cycle catches the edit
loop (a file put back into bytes it held before); breaker.trip catches a command failing the same way.
This catches the rest: any tool, success or failure, asked the same thing a third
time in a row.

    PreToolUse        counts the call: the same tool and input as the last call (whitespace aside: `make` and
                      ` make ` are one call) adds one, anything else starts at 1. At AFTER (3) it is refused,
                      unless the earlier answers in the row differed: a poll whose answer moves (CI status, a
                      log tail, a queue) is not a loop and goes through
    PostToolUse       records a fingerprint of the answer the call got back
    UserPromptSubmit  the person spoke: the row starts over (they may have asked for exactly this again)

Where no answer was recorded (no PostToolUse wired, or the call was refused before it ran), the answers count as
the same, so it refuses as plainly as Forge's loop piece. Counted per session and per agent: a subagent's row is its
own. Free: TodoWrite, TaskCreate, TaskUpdate, TaskList (bookkeeping, repeated by design). GHM_LOOP_AFTER in the
session's environment sets another AFTER (2 or more). Not caught: the same loop with one flag changed each time.

Why: Forge (max0wellseltzer-wow/forge, forge/pieces/loop.py) refuses the third identical call in a row; GithubMaster
had no guard for a repeated call that neither edits nor fails. Forge's version also refuses a legitimate poll; this
one lets a poll through when the answers changed (hybrid, 2026-12-10).
Cost every session: one hook process before and after each tool call and on each prompt; no tokens unless it
refuses, and then one refusal in place of another identical round.
Measured: not measured on the bench; every Forge loop example agrees (scratch replay, 2026-12-10).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]   # any kind: kits, guards, checks
import hookkit as kit  # noqa: E402

STATE = "loop-repeat.json"
FREE = {"TodoWrite", "TaskCreate", "TaskUpdate", "TaskList"}
KEEP = 16                                  # rows kept: one per session and agent


def after() -> int:
    try:
        return max(2, int(os.environ.get("GHM_LOOP_AFTER", "3")))
    except ValueError:
        return 3


def normal(value):
    """Whitespace-insensitive form of a tool input, so `make` and ` make ` are one call."""
    if isinstance(value, dict):
        return {k: normal(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normal(v) for v in value]
    return " ".join(re.sub(r"^\s*cd\s+\S+\s*&&\s*|\s2>&1|[\s;]+$", " ", value).split()) if isinstance(value, str) else value


def folder(value) -> str:
    """The folder a leading `cd X &&` goes to, or "": the same words there are another call than in another folder."""
    went = re.match(r"\s*cd\s+(\S+)\s*&&", str(value.get("command") or "")) if isinstance(value, dict) else None
    return went.group(1).rstrip("/") if went else ""


def print_of(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


def reply(ev: dict) -> dict | None:
    name = ev.get("hook_event_name")
    who = f"{ev.get('session_id') or ''}|{ev.get('agent_id') or ''}"
    top = kit.root(ev)
    state = kit.load(top, STATE)
    row = state.pop(who, {})
    answer = None
    if name == "UserPromptSubmit":
        row = row if not kit.prompt(ev).strip() else {}     # a machine-delivered notice is not the person
    elif ev.get("tool_name") in FREE or not isinstance(ev.get("tool_input"), dict):
        state[who] = row
        return None
    else:
        call = print_of([ev.get("tool_name"), normal({k: v for k, v in ev["tool_input"].items() if k != "description"})])   # a reworded description is the same call
        where = folder(ev["tool_input"])
        if name == "PreToolUse":
            if row.get("call") == call and where in ("", row.get("where") or where):
                row.update(count=row.get("count", 0) + 1, where=where or row.get("where") or "")
            else:
                row = {"call": call, "count": 1, "answers": [], "where": where}
            seen = row.get("answers", [])
            moved = len(set(seen)) > 1
            if row["count"] >= after() and not moved:
                answer = kit.deny(f"[loop.repeat] This exact {ev.get('tool_name')} call is number {row['count']} in "
                                  "a row, and the earlier ones got the same answer back. Asking again will not change "
                                  "it: read that answer, change something, try another way, or ask the person.")
        elif name == "PostToolUse" and row.get("call") == call:
            row.setdefault("answers", []).append(print_of(ev.get("tool_response")))
            row["answers"] = row["answers"][-after():]
    state[who] = row
    kit.save(top, STATE, dict(list(state.items())[-KEEP:]))
    return answer


def selftest() -> int:
    top = kit.sandbox()
    bad = []

    def pre(sid, command, tool="Bash", agent=None):
        got = reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool,
                     "tool_input": {"command": command}, **({"agent_id": agent} if agent else {})})
        return "deny" if got else None

    def post(sid, command, out, tool="Bash"):
        reply({"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool,
               "tool_input": {"command": command}, "tool_response": {"stdout": out}})

    # Forge's own examples: the third in a row is refused; whitespace is the same call; another call breaks the row
    bad += ["first call refused"] * (pre("t", "make") is not None)
    bad += ["second call refused"] * (pre("t", "make") is not None)
    bad += ["third identical call let through"] * (pre("t", "make") != "deny")
    bad += ["another call refused"] * (pre("t", "make test") is not None)
    d = lambda sid, text: reply({"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid, "tool_name": "Bash",  # noqa: E731
                                 "tool_input": {"command": "echo hi", "description": text}})
    bad += ["a reworded description made a new call"] * ([d("d", "run 1"), d("d", "run 2"), d("d", "run 3") is not None] != [None, None, True])
    bad += ["trailing space made a new call"] * ([pre("w", "make"), pre("w", "make  "), pre("w", " make")] != [None, None, "deny"])
    bad += ["a trailing ;, 2>&1 or cd prefix made a new call"] * ([pre("x", "make"), pre("x", "make;"), pre("x", "cd /a && make 2>&1")] != [None, None, "deny"])
    bad += ["a different command after cd was the same call"] * ([pre("y", "cd /a && make"), pre("y", "cd /a && make"), pre("y", "cd /a && make test")] != [None, None, None])
    for n, repo in enumerate("abcd"):                    # one command in each of several repos, each with the same short answer
        bad += [f"the same command in repo {n + 1} was refused as a repeat"] * (pre("r", f"cd /{repo} && git pull") is not None)
        post("r", f"cd /{repo} && git pull", "Already up to date.")
    # the hybrid: same answers is a loop, moving answers is a poll
    for i in range(2):
        pre("s", "gh run view 1")
        post("s", "gh run view 1", "in progress")
    bad += ["a loop with the same answers let through"] * (pre("s", "gh run view 1") != "deny")
    for i, out in enumerate(("queued", "in progress")):
        pre("p", "gh run view 2")
        post("p", "gh run view 2", out)
    bad += ["a poll whose answer moved was refused"] * (pre("p", "gh run view 2") is not None)
    # the person speaking starts the row over
    pre("u", "ls"), pre("u", "ls")
    reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "u", "prompt": "again"})
    bad += ["the row survived the person speaking"] * (pre("u", "ls") is not None)
    pre("v", "ls"), pre("v", "ls")
    reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": "v",
           "prompt": "<task-notification>job done</task-notification>"})
    bad += ["a task notification reset the row as if the person spoke"] * (pre("v", "ls") != "deny")
    # a subagent's row is its own; free tools never count
    pre("a", "pytest"), pre("a", "pytest")
    bad += ["a subagent's call joined the lead's row"] * (pre("a", "pytest", agent="sub1") is not None)
    bad += ["a free tool was refused"] * any(pre("f", "x", tool="TodoWrite") for _ in range(4))
    bad += ["a malformed event spoke"] * (reply({"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                 "tool_input": "x"}) is not None)
    os.environ["GHM_LOOP_AFTER"] = "2"
    bad += ["GHM_LOOP_AFTER=2 ignored"] * ([pre("e", "x"), pre("e", "x")] != [None, "deny"])
    os.environ["GHM_LOOP_AFTER"] = "junk"
    bad += ["a bad GHM_LOOP_AFTER broke the default"] * ([pre("j", "y"), pre("j", "y"), pre("j", "y")] != [None, None, "deny"])
    os.environ.pop("GHM_LOOP_AFTER", None)
    return kit.report("loop.repeat", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
