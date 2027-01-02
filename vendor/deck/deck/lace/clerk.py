"""clerk: a task's steps tick themselves from evidence, so the session does not spend a call on `deck step-done N`.
What it removes: the bookkeeping calls deck SKILL.md asks for after each step (and the steps left unticked when a
session forgets). For the task the session works on, after a tool call:
  commit   `git commit` that succeeded with "step N" in its message ticks step N ("#N" is an issue, not a step).
  expect   an Edit or Write that creates the file a step `expect`s ticks that step.
  run      `deck run NAME` that exited 0 ticks the first open step whose `run` is NAME.
A step marked verify (it needs a second pair of eyes) is never ticked by the clerk. Each tick is recorded as
"clerk SID" and the session is told in one line.
Source: idea 1 of the offload doc (The Clerk); receipts over reports.
"""
import os
import re


NAME = "clerk"
ABOUT = "a task's steps tick themselves from evidence (a commit naming the step, its expected file, its string passing)"
COMMIT = re.compile(r"\bgit\b.*\bcommit\b", re.S)
MSG = re.compile(r"(?:-[a-zA-Z]*m|--message)[ =](?:\"([^\"]*)\"|'([^']*)'|(\S+))")
STEP = re.compile(r"\bsteps?\s*(\d{1,3})\b", re.I)
RUN = re.compile(r"\bdeck\s+run\s+([\w.-]+)")


def _task(sid: str):
    from deck.base import core
    s = core.state(max_age=30)
    return core.session_task(s, sid)


def _ok(ev) -> bool:
    r = ev.resp
    if isinstance(r, dict):
        if r.get("interrupted") or r.get("is_error"):
            return False
        code = r.get("exit_code", r.get("returncode", 0))
        return code in (0, None)
    return True


def picks(ev, task) -> list:
    """[(step number, why)] this call is evidence for."""
    steps = task.get("steps") or []
    open_ = {i: st for i, st in enumerate(steps, 1) if not st.get("done") and not st.get("verify")}
    out = []
    if ev.tool in ("Write", "Edit", "MultiEdit"):
        fp = os.path.normpath(str(ev.inp.get("file_path") or ""))
        for i, st in open_.items():
            want = st.get("expect")
            if want and (fp == os.path.normpath(os.path.join(ev.cwd or "", want)) or fp.endswith(os.sep + want.strip("/"))):
                out.append((i, f"its file {want} now exists"))
    elif ev.cmd and _ok(ev):
        if COMMIT.search(ev.cmd):
            for m in MSG.finditer(ev.cmd):
                text = next(g for g in m.groups() if g is not None)
                for n in STEP.findall(text):
                    if int(n) in open_:
                        out.append((int(n), "a commit names it"))
        m = RUN.search(ev.cmd)
        if m:
            i = next((i for i, st in open_.items() if st.get("run") == m.group(1)), 0)
            if i:
                out.append((i, f"its string {m.group(1)} passed"))
    return list(dict.fromkeys(out))


def _maybe(ev) -> bool:
    """Could this call be evidence at all? Answered without importing Deck (deck.base.core costs ~50 ms, and the hook
    fast path runs this on every tool call): a commit naming a step, a `deck run`, or an edit while some step
    expects a file."""
    if ev.cmd:
        return bool((COMMIT.search(ev.cmd) and STEP.search(ev.cmd)) or RUN.search(ev.cmd))
    try:
        from . import home
        with open(os.path.join(home(), "state.json"), "rb") as f:
            return b'"expect"' in f.read()
    except OSError:
        return False


def post_tool(ev):
    if ev.tool not in ("Write", "Edit", "MultiEdit", "Bash", "PowerShell") or not _maybe(ev):
        return None
    task = _task(ev.sid)
    if not task:
        return None
    got = picks(ev, task)
    if not got:
        return None
    from deck.base import core
    done, wrote = [], ev.tool in ("Write", "Edit", "MultiEdit")  # then the evidence is the expected file itself
    for n, why in got:
        if not wrote and core.step_lacks(core.state(), task["id"], n, ev.cwd or ""):
            continue  # a commit or a passing string names the step, but the file it expects is not there
        try:
            core.change("step_done", tid=task["id"], n=n, who=f"clerk {ev.sid[:8]}")
            done.append(f"step {n} ({why})")
        except (IndexError, ValueError) as e:  # a step gone or refused since the read: note it, tick the rest
            from . import _err
            _err(NAME, "post-tool", e)
    if not done:
        return None
    return {"context": f"DECK clerk: ticked {task['id']} " + ", ".join(done) + "; no deck step-done needed."}


def cli(args: list) -> int:
    print("clerk: ticks steps from commits (\"step N\"), expected files and passing strings; nothing to set")
    return 0
