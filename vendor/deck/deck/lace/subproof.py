"""subproof: doneproof and redlast for subagents, through Claude Code's SubagentStop hook.

What it removes: the subagent's unchecked "done". A session hands work to a subagent; the subagent edits code, says
"Done", and the parent believes it. The parent's own Stop checks never see the subagent's record. Here: doneproof
and redlast already keep a subagent's edits and runs apart from the parent's (tool events inside a subagent carry
agent_id; https://code.claude.com/docs/en/hooks: "the input carries the agent_id and agent_type"). When the subagent
stops, SubagentStop ("blocks the subagent from stopping", same page) runs the same two checks on its own record and
last message, and sends the subagent back once.

Needs agent_id on the SubagentStop input to tell whose record to read: without it, nothing is judged. That the
SubagentStop input carries agent_id and last_assistant_message is read from the hooks page's general statements,
not from a SubagentStop example: UNVERIFIED until it fires live (`deck lace fired`).
Install: Deck's hooks now include SubagentStop (`deck install` again, or the plugin) as a command hook.
"""
from . import doneproof, redlast

NAME = "subproof"
ABOUT = "a subagent that says done with its code unrun, or after a failed run, is sent back once (SubagentStop)"


def subagent_stop(ev):
    if not getattr(ev, "agent", ""):
        return None
    return doneproof.stop(ev) or redlast.stop(ev)


def post_tool(ev):
    """Keep the subagent's record even when doneproof and redlast are switched off (both writes are idempotent)."""
    if getattr(ev, "agent", ""):
        doneproof.post_tool(ev)
        redlast.post_tool(ev)
    return None


def post_fail(ev):
    if getattr(ev, "agent", ""):
        doneproof.post_fail(ev)
        redlast.post_fail(ev)
    return None
