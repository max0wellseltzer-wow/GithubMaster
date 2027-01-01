"""Subagent repeats: a subagent asked what an earlier subagent already answered, in other words, on the same code.

On the PC (14 days) 240 of 833 subagent prompts (29%) were reworded repeats, and Deck's meaning cache had 0
entries: subagents run through Claude Code's Agent tool, never through Deck's gateway. Here every finished subagent
call is kept (deck/brace/semcache.py, scope agent:<type>:<repo state>) and every new one is looked up.

The repo state is the git HEAD plus a hash of `git status`, so an edit, a commit or a checkout makes every older
answer miss: an answer about code that changed is never handed back.

    config "agent_cache": "shadow" (default)  look up and count would-be hits (deck router cache), change nothing
                          "on"                a hit refuses the call and gives the earlier answer instead
                          "off"               neither keep nor look up
Many repeats are the same skill prompt run on purpose; only "on" acts, and only Max turns it on.
"""
import hashlib
import os

from deck.brace import semcache
from deck.base import store

TOOLS = ("Agent", "Task")
MIN_CHARS = 40  # "go on" is not a question worth caching


def mode() -> str:
    m = str(store.config().get("agent_cache", "shadow")).lower()
    return m if m in ("on", "off", "shadow") else "shadow"


def _scope(inp: dict, cwd: str) -> str:
    from deck.remember import memory
    root = memory.repo_root(cwd) if cwd else ""
    if not root:
        return ""  # no git: no way to tell the code is unchanged, so no cache
    head = memory._git(root, "rev-parse", "HEAD")
    dirty = memory._git(root, "status", "--porcelain")
    state = hashlib.sha1(f"{head}\n{dirty}".encode("utf-8", "replace")).hexdigest()[:12]
    return f"agent:{inp.get('subagent_type') or 'general'}:{os.path.basename(root)}:{state}"


def _prompt(inp) -> str:
    return str((inp or {}).get("prompt") or "") if isinstance(inp, dict) else ""


def answer_text(resp) -> str:
    """The subagent's final text from a tool_response (a string, or {"content": [{"type": "text", ...}]})."""
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        c = resp.get("content")
        if isinstance(c, list):
            return "\n".join(str(x.get("text") or "") for x in c if isinstance(x, dict) and x.get("type") == "text")
        if isinstance(c, str):
            return c
    if isinstance(resp, list):
        return "\n".join(str(x.get("text") or "") for x in resp if isinstance(x, dict) and x.get("type") == "text")
    return ""


def before(tool: str, inp, cwd: str) -> str:
    """At PreToolUse: the refusal text when mode is on and an answer of the same meaning is kept, else ''."""
    m = mode()
    q = _prompt(inp)
    if m == "off" or tool not in TOOLS or len(q) < MIN_CHARS or "fresh" in q.lower().split():
        return ""
    scope = _scope(inp, cwd)
    if not scope:
        return ""
    got = semcache.get(q, scope)  # every lookup is one telemetry line: shadow mode is measured too
    if not got or m != "on":
        return ""
    return (f"deck: a subagent answered this ({got['score']:.0%} same meaning, same code, "
            f"{_ago(got.get('t', 0))} ago). Its answer follows; run the Agent again only if it does not fit "
            f"(add 'fresh' to the prompt).\n--- earlier answer ---\n{got['a'][:6000]}")


def after(tool: str, inp, resp, cwd: str) -> None:
    """At PostToolUse: keep the answer. Never raises."""
    if mode() == "off" or tool not in TOOLS:
        return
    q, a = _prompt(inp), answer_text(resp)
    if len(q) < MIN_CHARS or not a.strip():
        return
    try:
        scope = _scope(inp, cwd)
        if scope:
            semcache.put(q, a, scope, "agent")
    except OSError:
        pass


def _ago(t: float) -> str:
    import time
    s = max(0, time.time() - float(t or 0))
    return f"{s / 60:.0f} min" if s < 5400 else f"{s / 3600:.1f} h"
