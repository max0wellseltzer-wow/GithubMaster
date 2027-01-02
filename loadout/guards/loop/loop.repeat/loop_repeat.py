"""loop.repeat: a third identical tool call, or a third round of the same few calls, with the same answers is refused.

    PreToolUse, PostToolUse, PostToolUseFailure, UserPromptSubmit hook:  python -S -B .claude/hooks/loop_repeat.py --hook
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
    PostToolUse       records a fingerprint of the answer the call got back (PostToolUseFailure: of the error),
                      timings blanked: "built in 3.1s" and "built in 3.4s" are one answer, and so are two results that
                      differ only in the harness's durationMs. Counts, statuses and countdowns are left as they are
    UserPromptSubmit  the person spoke: the row starts over (they may have asked for exactly this again)

Where no answer was recorded (no PostToolUse wired, or the call was refused before it ran), the answers count as
the same, so it refuses as plainly as Forge's loop piece. Counted per session and per agent: a subagent's row is its
own. A cycle of 2 to 4 different calls (A B A B, A B C A B C) is refused when it would start its third round and
both rounds so far got, call for call, the same answers; any other call in between, or one moving answer, breaks it,
and a call with no recorded answer proves nothing, so it is let through. Free: TodoWrite, TaskCreate, TaskUpdate, TaskList (bookkeeping, repeated by design). GHM_LOOP_AFTER in the
session's environment sets another AFTER (2 or more). Not caught: the same loop with one flag changed each time, a
cycle longer than 4, and an answer that changes only by a clock time or a random id.

Why: Forge (max0wellseltzer-wow/forge, forge/pieces/loop.py) refuses the third identical call in a row; GithubMaster
had no guard for a repeated call that neither edits nor fails. Forge's version also refuses a legitimate poll; this
one lets a poll through when the answers changed (hybrid, 2026-12-10). The cycle search follows the repeated-tail test of
vLLM (Apache-2.0, vllm/v1/core/sched/utils.py) and gemini-cli's loop detector, with the same-answers condition that
neither has.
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
RING = 16                                  # the newest calls of a row, each with its answer, searched for a cycle
PERIOD = 4                                 # the longest cycle looked for
CLOCKS = ("durationMs", "durationSeconds")  # fields the harness adds to a result: new on every call
TIMING = re.compile(                       # how long it took, said in the output: never news
    r"(?i)(\b(?:(?:built|passed|failed|finished|completed|compiled|done|succeeded) in|took|duration:|real|user|sys)\s*)"
    r"(?:\d+m)?\d+(?:\.\d+)?\s*(?:ms|µs|us|ns|s|secs?|seconds?|m|min|minutes?)\b|\(\d+(?:\.\d+)?\s?ms\)")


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


def calm(value):
    """A tool's answer with its timings blanked, so the same result a few milliseconds later is the same answer."""
    if isinstance(value, dict):
        return {k: calm(v) for k, v in value.items()}
    if isinstance(value, list):
        return [calm(v) for v in value]
    return TIMING.sub(r"\1#", value) if isinstance(value, str) else value


def answered(value) -> str:
    if isinstance(value, dict):
        value = {k: v for k, v in value.items() if k not in CLOCKS}
    return print_of(calm(value))


def cycle(ring: list, call: str) -> int:
    """The length (2 to PERIOD) of the cycle `call` would carry on, or 0: the calls before it ran the same round,
    with the same answers, after() - 1 times (never fewer than 2). A call with no answer recorded proves nothing."""
    rounds = max(2, after() - 1)
    for period in range(2, PERIOD + 1):
        tail = ring[-period * rounds:]
        if (len(tail) == period * rounds and tail[0][0] == call and len({c for c, _ in tail}) > 1
                and all(step[1] and step == tail[i % period] for i, step in enumerate(tail))):
            return period
    return 0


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
        ring = row.get("ring", [])
        step = call + where                                 # the same words in another folder are another step
        if name == "PreToolUse":
            period = cycle(ring, step)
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
            elif period:
                answer = kit.deny(f"[loop.repeat] This {ev.get('tool_name')} call starts another round of the same "
                                  f"{period} calls, and each round so far got the same answers back (timings aside). "
                                  "Change something between rounds, try another way, or ask the person.")
            row["ring"] = ring if answer else (ring + [[step, ""]])[-RING:]     # a refused call never ran
        elif name in ("PostToolUse", "PostToolUseFailure") and not ev.get("is_interrupt"):
            got = answered(ev.get("tool_response", ev.get("error")))
            for last in reversed(ring):                     # parallel calls: the newest one still waiting
                if last[0] == step and not last[1]:
                    last[1] = got
                    break
            if row.get("call") == call:
                row["answers"] = (row.get("answers", []) + [got])[-after():]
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
    # a cycle: A B A B with the same answers is refused at the third round; one moving answer in it is not a cycle
    def ring(sid, commands, answers, fail=False):
        seen = []
        for c, out in zip(commands, answers):
            seen.append(pre(sid, c))
            if seen[-1] is None:
                reply({"hook_event_name": "PostToolUseFailure" if fail else "PostToolUse", "cwd": str(top), "session_id": sid,
                       "tool_name": "Bash", "tool_input": {"command": c},
                       **({"error": out} if fail else {"tool_response": {"stdout": out}})})
        return seen
    bad += ["A-B-A-B with the same answers went on"] * (ring("k2", ["cat x", "cat y"] * 3, ["1", "2"] * 3) != [None] * 4 + ["deny", None])
    bad += ["A-B-C with the same answers went on"] * (ring("k3", ["a", "b", "c"] * 3, ["1", "2", "3"] * 3)[:7] != [None] * 6 + ["deny"])
    bad += ["a failing build-test cycle went on"] * (ring("kf", ["make", "make test"] * 3, ["boom", "bang"] * 3, True)[4] != "deny")
    bad += ["a cycle whose answers moved was refused"] * any(ring("km", ["cat x", "ci"] * 4, [o for i in range(4) for o in ("1", f"step {i}")]))
    bad += ["a cycle with an edit inside was refused"] * any(ring("ke", ["t", "fix 1", "t", "fix 2", "t", "fix 3"], ["no", "ok"] * 3))
    bad += ["a cycle with no answers recorded was refused"] * any([pre("kn", c) for c in ["a", "b"] * 4])
    # a timing is not news: the same result a few milliseconds apart is the same answer, a moving count is not
    timed = lambda sid, outs: ring(sid, ["make"] * len(outs), outs)[-1]                               # noqa: E731
    for n, outs in enumerate((("built in 3.1s FAIL", "built in 3.4s FAIL", "x"), ("2 passed in 0.12s", "2 passed in 0.31s", "x"),
                              ("ok (5 ms)", "ok (7 ms)", "x"), ("real\t0m1.204s", "real\t0m1.377s", "x"), ("Duration: 812ms", "Duration: 790ms", "x"))):
        bad += [f"a changing timing passed for a new answer: {outs[0]!r}"] * (timed(f"tm{n}", outs) != "deny")
    for n, outs in enumerate((("3 errors in 5 files", "3 errors in 4 files", "x"), ("retry in 30s", "retry in 20s", "x"),
                              ("running, elapsed 1m", "running, elapsed 2m", "x"), ("done in 2 steps", "done in 3 steps", "x"))):
        bad += [f"news was blurred away: {outs[0]!r}"] * (timed(f"nw{n}", outs) is not None)
    for sid, ms in (("g1", (3, 9)), ("g2", (4, 4000))):
        for d_ms in ms:
            pre(sid, "*.py", tool="Glob")
            reply({"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": "Glob",
                   "tool_input": {"command": "*.py"}, "tool_response": {"filenames": ["a.py"], "durationMs": d_ms}})
        bad += ["the harness's own durationMs passed for a new answer"] * (pre(sid, "*.py", tool="Glob") != "deny")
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
