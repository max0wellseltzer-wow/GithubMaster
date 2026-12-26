"""subagents.route: a helper asked for as general-purpose or Explore is sent back once, to the small helper types.

    PreToolUse hook on Agent (and Task, its older name). Installed by install.py beside it.
    python agent_route.py --selftest

subagents.lean measured the start of a helper: general-purpose 16,394 tokens, a lean reader 3,881; on one task
-85% per run, on wide reading -45%, the same answers. The lean types exist in a repo with subagents.lean, but a
session still reaches for general-purpose or Explore, or leaves subagent_type out. This hook refuses that call
once per session and type, naming the small types that are there. Any big helper call after that goes through:
the session decides when a task needs the web, MCP or another agent's skill, which the small types lack.

Silent (the call goes through) when:
  - the call names any other type, or is a fork, or runs remote
  - the repo (or ~/.claude) has none of apex-reader, apex-worker, lean-reader, lean-worker
  - the brief names the web or MCP (a URL, WebFetch, WebSearch, mcp__, "browser")
  - this session was already sent back for this type (git folder, subagents-route.json, last 500 keys;
    with no session id in the event, the key is the brief itself)
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BIG = {"", "general-purpose", "explore"}
READERS, WORKERS = ("apex-reader", "lean-reader"), ("apex-worker", "lean-worker")
NEEDS_MORE = ("http://", "https://", "webfetch", "websearch", "web search", "mcp__", "browser")
STATE, KEEP = "subagents-route.json", 500   # 16-char keys: ~10 KB at most; a session is not asked twice


def small_types(top: Path) -> list:
    """The small helper types this session can start: the repo's own, then the user's."""
    places = [Path(top) / ".claude" / "agents", Path(os.path.expanduser("~")) / ".claude" / "agents"]
    return [n for n in READERS + WORKERS if any((p / f"{n}.md").is_file() for p in places)]


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") not in ("Agent", "Task"):
        return None
    ask = ev.get("tool_input") if isinstance(ev.get("tool_input"), dict) else {}
    kind = str(ask.get("subagent_type") or "")
    if kind.lower() not in BIG or ask.get("isolation") == "remote":
        return None
    brief = f"{ask.get('description') or ''}\n{ask.get('prompt') or ''}"
    if any(word in brief.lower() for word in NEEDS_MORE):
        return None
    top = kit.root(ev)
    have = small_types(top)
    if not have:
        return None
    who = str(ev.get("session_id") or "") or brief
    key = hashlib.sha1(f"{kind.lower()}\n{who}".encode("utf-8", "replace")).hexdigest()[:16]
    sent = kit.load(top, STATE, default=[])
    sent = sent if isinstance(sent, list) else []
    if key in sent:
        return None
    kit.save(top, STATE, (sent + [key])[-KEEP:])
    reader = next((n for n in READERS if n in have), None)
    worker = next((n for n in WORKERS if n in have), None)
    pick = " or ".join(f'"{n}" ({what})' for n, what in ((reader, "read, search, summarise"),
                                                          (worker, "edit named files")) if n)
    return kit.deny(
        f"subagents.route: a {kind or 'general-purpose'} helper starts with every tool schema; lean-reader, with "
        f"the same four tools as apex-reader, started near 4k tokens (subagents.lean: -85% on one task, -45% on "
        f"wide reading, same answers; apex-* not measured alone). Send this call again with subagent_type {pick}. "
        f"If the task needs the web, MCP or another agent's skill, send it again as it is: this is asked once "
        f"per session and type.")


def selftest() -> int:
    bad = []
    top = kit.sandbox()
    home = os.environ.get("USERPROFILE"), os.environ.get("HOME")
    os.environ["USERPROFILE"] = os.environ["HOME"] = str(top / "nohome")   # the user's own agents stay out

    def call(kind=None, prompt="count the files that call merge(", **more):
        session = more.pop("session", "s1")
        ask = {"description": "count callers", "prompt": prompt, **more}
        if kind is not None:
            ask["subagent_type"] = kind
        return reply({"cwd": str(top), "session_id": session, "tool_name": "Agent", "tool_input": ask})

    try:
        bad += ["sent back with no small type in the repo"] * bool(call("general-purpose"))
        agents = top / ".claude" / "agents"
        agents.mkdir(parents=True)
        for n in ("apex-reader", "apex-worker"):
            (agents / f"{n}.md").write_text(f"---\nname: {n}\n---\n", encoding="utf-8")
        first = call("general-purpose", prompt="find every caller of load(")
        reason = first and first["hookSpecificOutput"]["permissionDecisionReason"]
        bad += ["general-purpose was not sent back"] * (not first)
        bad += ["the reason does not name apex-reader"] * (not reason or '"apex-reader"' not in reason)
        bad += ["the reason names lean-worker, which is not there"] * bool(reason and "lean-worker" in reason)
        bad += ["the same call sent again was refused"] * bool(call("general-purpose", prompt="find every caller of load("))
        bad += ["an edited brief in the same session was refused"] * bool(call("general-purpose", prompt="edited"))
        bad += ["another session was not sent back"] * (not call("general-purpose", prompt="x", session="s2"))
        bad += ["a call with no type was not sent back"] * (not call(prompt="list the tests", session="s3"))
        bad += ["Explore was not sent back"] * (not call("Explore", prompt="sweep the docs"))
        bad += ["explore in another case was sent back twice"] * bool(call("explore", prompt="sweep again"))
        for n in range(60):                                         # 60 other sessions later, s1 is not asked again
            call("general-purpose", prompt="p", session=f"other{n}")
        bad += ["a session was asked again after 60 others"] * bool(call("general-purpose", prompt="later"))
        bad += ["apex-reader was sent back"] * bool(call("apex-reader", prompt="a"))
        bad += ["a fork was sent back"] * bool(call("fork", prompt="b"))
        bad += ["a remote run was sent back"] * bool(call("general-purpose", prompt="c", isolation="remote"))
        bad += ["a web task was sent back"] * bool(call("general-purpose", prompt="read https://example.com/x"))
        bad += ["an MCP task was sent back"] * bool(call(prompt="use mcp__slack to post"))
        other = reply({"cwd": str(top), "tool_name": "Bash", "tool_input": {"command": "ls"}})
        bad += ["a Bash call was judged"] * bool(other)
        sent = kit.load(top, STATE, default=[])
        bad += ["the ledger is not a short list"] * (not isinstance(sent, list) or len(sent) > KEEP)
    finally:
        shutil.rmtree(top, ignore_errors=True)
        for name, value in zip(("USERPROFILE", "HOME"), home):
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    return kit.report("SUBAGENTS.ROUTE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
