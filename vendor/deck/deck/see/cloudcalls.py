"""Cloud sessions seen by their own Deck calls.

A cloud session's turns are not written to its container's transcripts (found 2026-12-07: one 245-byte pr-link
line for a session of hundreds of turns), and it gets no Deck hooks, so the transcript meters (deck lace uptake,
census) cannot see it. What it does run is the `deck` command. So each `deck` call made inside a cloud session
(CLAUDE_CODE_REMOTE=true) appends one line to DECK_HOME/cloud_calls.jsonl: the time, the session id the harness
puts in the shell (CLAUDE_CODE_SESSION_ID), and the command's first word (two for the groups uptake counts so:
x, lace, memory...). No arguments are kept. uptake counts these sessions and commands; the shared state is not touched.

Standard library only, no Deck import: `deck x` calls this before anything else and must stay fast.
"""
import os
import re

FILE = "cloud_calls.jsonl"
GROUPS = ("x", "lace", "q", "router", "memory", "lib", "graph", "bank", "packs", "vault")  # as uptake.GROUPS
CAP = 2_000_000  # bytes; past it the older half is dropped


def path() -> str:
    home = os.environ.get("DECK_HOME") or os.path.join(os.path.expanduser("~"), ".deck")
    return os.path.join(home, FILE)


WORD = re.compile(r"[a-z][a-z0-9-]{0,30}")


def command(argv: list) -> str:
    """The command word, and for a group its sub-word when it comes straight after: never a flag's value, a quoted
    phrase or anything else typed. `deck graph --repo NAME find` is "graph"; a first word that is no command word
    is "(other)"."""
    if not argv:
        return "(none)"
    if not WORD.fullmatch(argv[0]):
        return "(other)"
    if argv[0] in GROUPS and len(argv) > 1 and WORD.fullmatch(argv[1]):
        return f"{argv[0]} {argv[1]}"
    return argv[0]


def note(argv: list) -> None:
    """One line for this call, when in a cloud session. Never raises."""
    if os.environ.get("CLAUDE_CODE_REMOTE") != "true" or os.environ.get("DECK_TEACHER_CHILD"):
        return
    try:
        import json  # here, not at the top: `deck x` imports this module first, and outside the cloud pays nothing
        import time
        p = path()
        os.makedirs(os.path.dirname(p), exist_ok=True)
        if os.path.isfile(p) and os.path.getsize(p) > CAP:
            with open(p, encoding="utf-8", errors="replace") as f:
                keep = f.readlines()
            with open(p, "w", encoding="utf-8") as f:
                f.writelines(keep[len(keep) // 2:])
        row = {"ts": round(time.time(), 1), "sid": os.environ.get("CLAUDE_CODE_SESSION_ID", ""),
               "cmd": command(argv)}
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except OSError:
        pass


def sessions(days: float = 14, now: float | None = None, p: str | None = None) -> dict:
    """{session id: {"first": ts, "last": ts, "cmds": {cmd: n}}} for calls in the last `days` days."""
    import json
    import time
    since = (time.time() if now is None else now) - days * 86400
    out: dict = {}
    try:
        f = open(p or path(), encoding="utf-8", errors="replace")
    except OSError:
        return out
    with f:
        for ln in f:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(r, dict) or r.get("ts", 0) < since:
                continue
            s = out.setdefault(str(r.get("sid") or "(no id)"), {"first": r["ts"], "last": r["ts"], "cmds": {}})
            s["last"] = max(s["last"], r["ts"])
            c = str(r.get("cmd") or "")
            s["cmds"][c] = s["cmds"].get(c, 0) + 1
    return out
