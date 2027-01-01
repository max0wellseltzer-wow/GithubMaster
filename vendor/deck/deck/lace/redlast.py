"""redlast: a reply that claims done while the session's last run failed, and nothing has run clean since, goes back.

What it removes: "done" on top of a red run. doneproof catches an edit nobody ran; receipts catches the words
"tests pass" without a clean run. Between them: the session ran the code, the run failed, and the reply still says
"Done" or "Fixed" without the words "tests pass" (a failing script, a crashing one-liner, a red build). Here, by code:
a Bash/PowerShell call that Claude Code reports as failed (PostToolUseFailure) marks the session red with that
command; a later call that runs code or a check and succeeds clears it. At Stop, a completion claim (doneproof's
words, same hedges) while red sends the session back once with the failed command.

The opposite of doneproof on the same axis: doneproof is "no evidence", redlast is "evidence against".
Real control points: PostToolUseFailure fires when a tool call fails, and Stop `decision: "block"`
(https://code.claude.com/docs/en/hooks). Whether a non-zero Bash exit reaches PostToolUseFailure or PostToolUse
is not stated on the parts of that page read for this brace: UNVERIFIED; a failure delivered as PostToolUse is
missed (the brace stays quiet, it never blocks wrongly on it).

Escape: run it clean, say what still fails, or stop again (a repeat Stop goes through). Once per failed command.
"""
from . import common
from .doneproof import RUNS, claim

NAME = "redlast"
ABOUT = 'a "done" reply while the last code run failed and nothing has run clean since goes back once'
SHELLS = ("Bash", "PowerShell")


def post_fail(ev):
    if ev.tool in SHELLS and ev.cmd:
        s = common.sess_load(_key(ev), NAME)
        s["red"] = ev.cmd[:200]
        common.sess_save(_key(ev), NAME, s)
    return None


def post_tool(ev):
    cmd = ev.cmd
    if ev.tool in SHELLS and cmd and (common.CHECKS.search(cmd) or RUNS.search(cmd)):
        s = common.sess_load(_key(ev), NAME)
        if s.get("red"):
            s["red"] = ""
            common.sess_save(_key(ev), NAME, s)
    return None


def stop(ev):
    if ev.again:
        return None
    s = common.sess_load(_key(ev), NAME)
    red = s.get("red") or ""
    said = claim(ev.last_words)
    if not red or not said or red in (s.get("told") or []):
        return None
    s["told"] = (list(s.get("told") or []) + [red])[-20:]
    common.sess_save(_key(ev), NAME, s)
    return {"block": f'deck redlast: your reply says "{said}", but the last run failed (`{red[:100]}`) and nothing has '
                     "run clean since. Fix it and run it again, or say in the reply what still fails and why that is "
                     "acceptable."}


def _key(ev) -> str:
    """Per context: a subagent's calls carry agent_id, so its edits and runs are kept apart from the main session's."""
    return f"{ev.sid}~{ev.agent}" if getattr(ev, "agent", "") else ev.sid


def forget(sid: str) -> None:
    common.sess_save(sid, NAME, {})

