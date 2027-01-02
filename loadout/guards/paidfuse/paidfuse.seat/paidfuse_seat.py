"""paidfuse.seat: paidfuse.fuse for calls that start at the same time: each paid Claude call takes a seat before it runs.

    PreToolUse (Bash and PowerShell) and UserPromptSubmit hook:  python -S -B .claude/hooks/paidfuse_seat.py
    python paidfuse_seat.py --selftest

paidfuse.fuse counts the paid calls already written in the transcript. Calls that sibling subagents start together are
not in each other's transcript, so all of them pass; where the transcript already holds the whole batch, all are
refused. Here the seats are a list in the git folder, read and written under a lock, one per tool call id: of any
number of calls that start at once, exactly those under the fuse run. Use it in place of paidfuse.fuse, not beside it.

    the fuse     GHM_PAIDFUSE_LIMIT, as in paidfuse.fuse: paid call number LIMIT since the person last spoke is
                 refused, so LIMIT - 1 run. Unset: no count, only the loop rule
    a seat       one per paid call in the command, given before it runs; the same tool call asked twice takes none anew.
                 A call that finished before this hook was installed is read from the transcript
    reset        the person's next message empties the seats; a machine-delivered notice does not
    loop         refused on sight, as paidfuse.fuse does

Not seen: what paidfuse.fuse does not see (a call made from a script file, another tool). A seat is not given back when
another hook refuses the call after this one allowed it: the fuse then blows early, never late. Where no lock can be
had within 2 s the count goes on without it. Cost: nothing at start; one hook run per shell call and per prompt.
A malformed event leaves the guard silent.

Seats held before a call runs: the idea of pydantic-ai's ToolCallReservation (MIT), _usage_reservations.py.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "paidfuse.fuse")] + [
    str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402
import paidfuse_fuse as fuse  # noqa: E402

STATE, KEEP, WAIT = "paidfuse-seats.json", 16, 2.0


def locked(top):
    """A file holding the operating system's lock on the seats until it is closed; unlocked after WAIT, or where
    the system has no lock to give."""
    handle = open(kit.home(top) / (STATE + ".seat"), "ab")
    try:
        if os.name == "nt":
            import msvcrt
            take = lambda: msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)        # noqa: E731
        else:
            import fcntl
            take = lambda: fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)          # noqa: E731
        until = time.monotonic() + WAIT
        while True:
            try:
                take()
                break
            except OSError:
                if time.monotonic() >= until:
                    break
                time.sleep(0.005)
    except ImportError:
        pass
    return handle


def finished(ev: dict) -> dict:
    """{tool call id: paid calls} for the shell calls since the person last spoke that ran and answered well."""
    asked, done = {}, {}
    for row in kit.transcript(ev):
        if kit.person_row(row):
            asked, done = {}, {}
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        for part in msg.get("content") if isinstance(msg.get("content"), list) else []:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and part.get("name") in fuse.SHELLS and isinstance(part.get("input"), dict):
                asked[str(part.get("id"))] = fuse.asked(str(part["input"].get("command", "")))
            elif part.get("type") == "tool_result" and not part.get("is_error"):
                done[str(part.get("tool_use_id"))] = asked.get(str(part.get("tool_use_id")), 0)
    return {call: count for call, count in done.items() if count}


def reply(ev: dict) -> dict | None:
    spoke = ev.get("hook_event_name") == "UserPromptSubmit"
    count = fuse.asked(kit.command(ev)) if ev.get("tool_name") in fuse.SHELLS else 0
    if spoke and not kit.prompt(ev).strip() or not spoke and not count:
        return None
    if count and fuse.looped(kit.code_of(kit.command(ev))):
        return kit.deny("This command starts paid Claude calls inside a loop, so nobody can see how many it will make. "
                        "Run one call, check its answer, then ask the person before a batch.")
    limit, session = fuse.limit(), str(ev.get("session_id") or "")
    if limit == float("inf"):
        return None
    top = kit.root(ev)
    before = {} if spoke else finished(ev)           # read outside the lock: a long transcript holds nobody up
    with locked(top):
        state = kit.load(top, STATE)
        seats = state.pop(session, {})
        if not isinstance(seats, dict) or spoke:
            seats = {}
        call = str(ev.get("tool_use_id") or f"{os.getpid()}-{time.time_ns()}")
        seats = {**before, **seats}
        seats.pop(call, None)
        nth = sum(n for n in seats.values() if isinstance(n, int)) + count
        if not spoke and nth < limit:
            seats[call] = count
        if seats:
            state[session] = seats
        kit.save(top, STATE, dict(list(state.items())[-KEEP:]))
    if not spoke and nth >= limit:
        return kit.deny(f"This would be paid Claude call number {nth} since the person last spoke (fuse at {limit}), "
                        "counting calls still running. Stop and tell them what the calls are for; their next message "
                        "resets it.")
    return None


def selftest() -> int:
    import json
    import subprocess

    top = kit.sandbox()
    saved = os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
    bad = []

    def event(ident, command='claude -p "x"', session="s", rows=None):
        ev = {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": session, "tool_name": "Bash",
              "tool_use_id": ident, "tool_input": {"command": command}}
        if rows is not None:
            (top / "t.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            ev["transcript_path"] = str(top / "t.jsonl")
        return ev

    def together(events) -> int:
        """How many of the events, each in its own process at once, are let through."""
        hooks = [subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve())], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE) for _ in events]
        for hook, ev in zip(hooks, events):
            hook.stdin.write(json.dumps(ev).encode("utf-8"))
            hook.stdin.close()
        said = [hook.stdout.read() for hook in hooks]
        for hook in hooks:
            hook.wait(60)
            hook.stdout.close()
        return sum(b'"deny"' not in out for out in said)

    def person(text="go on", session="s"):
        reply({"hook_event_name": "UserPromptSubmit", "cwd": str(top), "session_id": session, "prompt": text})

    bad += ["no fuse set, yet a call was refused"] * any(reply(event(str(i))) for i in range(5))
    bad += ["no fuse set, yet seats were written"] * (kit.home(top) / STATE).exists()
    os.environ["GHM_PAIDFUSE_LIMIT"] = "4"
    got = together([event(f"a{i}") for i in range(8)])
    bad += [f"8 at once at fuse 4: {got} ran, not 3"] * (got != 3)
    person("<task-notification>done</task-notification>")
    bad += ["a machine notice emptied the seats"] * (reply(event("n")) is None)
    bad += ["a call with its seat was refused when asked again"] * (sum(
        reply(event(f"a{i}")) is None for i in range(8)) != 3)
    person()
    got = together([event(f"b{i}") for i in range(8)])
    bad += [f"after the person spoke: {got} ran, not 3"] * (got != 3)
    use = lambda i: {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": i, "name": "Bash", "input": {"command": 'claude -p "x"'}}]}}
    result = lambda i, error=False: {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "content": "r", "is_error": error}]}}
    person()
    batch = [use(f"c{i}") for i in range(8)]
    got = together([event(f"c{i}", rows=batch) for i in range(8)])
    bad += [f"the whole batch already in the transcript: {got} ran, not 3"] * (got != 3)
    person()
    rows = [use("old1"), result("old1"), use("old2"), result("old2"), use("no"), result("no", True)]
    got = together([event(f"d{i}", rows=rows) for i in range(6)])
    bad += [f"2 calls finished before the first seat: {got} more ran, not 1"] * (got != 1)
    person()
    got = together([event(f"e{i}", 'claude -p "x"; claude -p "y"') for i in range(4)])
    bad += [f"two calls a line: {got} lines ran, not 1"] * (got != 1)
    bad += ["another session shared the seats"] * (reply(event("f", session="other")) is not None)
    bad += ["a loop let through"] * (reply(event("g", "while :; do claude -p x; done", session="loop")) is None)
    bad += ["a free command refused"] * (reply(event("h", "ls")) is not None)
    bad += ["a malformed event spoke"] * (reply({"tool_name": "Bash", "tool_input": "claude -p x"}) is not None)
    os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
    if saved is not None:
        os.environ["GHM_PAIDFUSE_LIMIT"] = saved
    return kit.report("paidfuse.seat", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
