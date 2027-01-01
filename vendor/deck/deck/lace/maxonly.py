"""maxonly: the commands that steer every session ask Max, instead of trusting the model to remember they are his.

deck SKILL.md tells the model: start, focus, park, wake, approve, drop, forget, tidy and project add steer every
session; "Deck does not block them, so the rule is yours to keep". A rule kept by attention fails in long contexts
(context rot) and costs a reply from Max when it slips. Here a model's call of one of them, as a shell command or as
an MCP tool (deck_start, deck_tool name=deck_wake ...), gets Claude Code's permission prompt: Max clicks yes or no.
Max's own terminal is not a hook, so his commands are untouched.
Escape: Max answers the prompt; config "lace_maxonly": {"allow": ["wake"]} lets the named ones through.
"""
import re

from . import setting

NAME = "maxonly"
ABOUT = "start, focus, park, wake, approve, drop, forget, tidy and project add from a session ask the user first"
VERBS = ["start", "focus", "park", "wake", "approve", "drop", "forget", "tidy", "project"]
RUNS_DECK = re.compile(r"(?:.*[\\/])?(?:deck(?:\.exe|\.cmd)?$|hookrun\.py$)", re.I)
PYTHON = re.compile(r"(?:.*[\\/])?(?:python[\d.]*|py)(?:\.exe)?$", re.I)


def _shell_verb(cmd: str, ps: bool, cwd: str, allowed: set) -> str:
    """The first steering verb that a deck command in this line runs, wherever it stands in the line."""
    from deck.sessions import freeze
    for words, _ in freeze._segments(cmd, cwd, ps):
        while words[:1] == ["xargs"] or len(words) > 1 and words[0].startswith("-"):  # what xargs starts
            words = words[1:]
        if words and PYTHON.match(words[0]):
            words = words[1:]
            while words and words[0].startswith("-") and words[0] != "-m":
                words = words[1:]
            words = words[1:] if words[:1] == ["-m"] else words
        if not words or not RUNS_DECK.match(words[0]):
            continue
        rest = [w for w in words[1:] if not w.startswith("--")]
        if rest and rest[0] in VERBS and rest[0] not in allowed and (rest[0] != "project" or rest[1:2] == ["add"]):
            return rest[0]
    return ""


def _verbs_allowed() -> set:
    a = setting(NAME, "allow") or []
    return {str(x) for x in a} if isinstance(a, list) else set()


def pre_tool(ev):
    verb = ""
    if ev.tool in ("Bash", "PowerShell"):
        if "deck" in ev.cmd.lower() or "hookrun" in ev.cmd:
            verb = _shell_verb(ev.cmd, ev.tool == "PowerShell", ev.cwd or ".", _verbs_allowed())
    elif ev.tool.startswith("mcp__") and "deck" in ev.tool:
        name = ev.tool.rsplit("__", 1)[-1]
        if name == "deck_tool":
            name = str(ev.inp.get("name") or "")
        m = re.fullmatch(r"deck_(" + "|".join(VERBS) + r")(?:_add)?", name)
        if m and (m.group(1) != "project" or name.endswith("_add")):
            verb = m.group(1)
    if not verb or verb in _verbs_allowed():
        return None
    return {"ask": f"`deck {verb}` steers every session; it is the user's to run. The user: allow or deny."}
