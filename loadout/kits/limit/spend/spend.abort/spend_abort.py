"""spend.abort: Denies a tool call past its per-tool-name limit in abort.json.

    PreToolUse hook (every tool):  python -S -B .claude/hooks/spend_abort.py --hook
    python spend_abort.py --selftest

.claude/abort.json maps a tool name to its call limit for one session, e.g. {"Bash": 300, "WebFetch": 60}; the
installer writes DEFAULTS when the file is absent. With no abort.json at all the calls that cost by themselves, web
calls and helpers, still have their default limit, and everything else is never touched. A helper is started by the
tool Agent; `Task`, its old name, in an older abort.json is read as Agent's limit. Calls are counted per tool name in
the git folder, reset when the session id changes. The call past the limit is denied with the count and the file to
edit; a tool with no entry is never touched (silent). Builds the core only: limits are call counts, not units or bytes.
Why: card 129, bred from budget.stop x the found Bright Data governor skill: abort thresholds per tool kind, so
one noisy tool cannot use the whole budget.
Cost every session: 0 at start; one hook run per tool call.
Measured: not measured. Dies if a task is blocked that finished within budget without it.
Carries the probe cap from spend.split (folded 2026-12-18), as an option: with {"probe": {"total": 500000, "share": 20}}
in abort.json, the prompts of Task/Agent calls (bytes/4 tokens) are summed per session and a spawn that would pass
share% of total is denied. Without a "probe" entry nothing changes.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CONF = Path(".claude") / "abort.json"
STATE = "spend-abort.json"


DEFAULTS = {"Bash": 40_000, "WebFetch": 8_000, "WebSearch": 8_000, "Agent": 4_000}     # very high on purpose (Max, 2026-12-26)
FORMER = {"Bash": 400, "WebFetch": 80, "WebSearch": 80, "Agent": 40}      # what the installer wrote before: replaced, being nobody's choice
PROBE_TOOLS = ("Task", "Agent")


def probe_check(top: Path, ev: dict, opt: dict) -> dict | None:
    """Adds this spawn's prompt tokens to the session's probe total; denies it when the total would pass its share."""
    try:
        cap = int(opt.get("total", 50_000_000)) * min(100, max(0, int(opt.get("share", 20)))) // 100
    except (TypeError, ValueError):
        return None
    state = kit.load(top, STATE)
    if state.get("sid") != ev.get("session_id"):
        state = {"sid": ev.get("session_id"), "n": {}}
    cost = len(json.dumps(ev.get("tool_input") or {}).encode("utf-8")) // 4
    used = state.get("probe", 0)
    if used + cost > cap:
        return kit.deny(f"spend.abort: spawns used {used} of {cap} probe tokens; this {ev.get('tool_name')} needs {cost}. "
                        f"Do it in the main thread or raise probe in .claude/abort.json.")
    state["probe"] = used + cost
    kit.save(top, STATE, state)
    return None


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "PreToolUse":
        return None
    top, tool = kit.root(ev), str(ev.get("tool_name") or "")
    tool = "Agent" if tool == "Task" else tool
    try:
        conf = json.loads((top / CONF).read_text(encoding="utf-8"))
        limit = conf.get(tool, conf.get("Task") if tool == "Agent" else None)     # a file written before the tool was renamed
    except FileNotFoundError:
        conf = {name: most for name, most in DEFAULTS.items() if name != "Bash"}
        limit = conf.get(tool)
    except (OSError, ValueError, AttributeError):
        return None
    if tool in PROBE_TOOLS and isinstance(conf.get("probe"), dict):
        refused = probe_check(top, ev, conf["probe"])
        if refused:
            return refused
    if not isinstance(limit, int) or isinstance(limit, bool):
        return None
    state = kit.load(top, STATE)
    if state.get("sid") != ev.get("session_id"):
        state = {"sid": ev.get("session_id"), "n": {}}
    n = state["n"].get(tool, 0)
    if n >= limit:
        return kit.deny(f"spend.abort: {tool} was called {n} times, its limit is {limit}. "
                        f"Raise it in .claude/abort.json if this is meant.")
    state["n"][tool] = n + 1
    kit.save(top, STATE, state)
    return None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda tool, sid="s": {"hook_event_name": "PreToolUse", "cwd": str(top), "session_id": sid, "tool_name": tool}
    bad = []
    kit.save(top, STATE, {"sid": "none", "n": {"Bash": DEFAULTS["Bash"], "Agent": DEFAULTS["Agent"] - 1}})
    bad += ["spoke with no abort.json"] * any(reply(ev(tool, "none")) is not None for tool in ("Bash", "Agent"))
    bad += ["with no abort.json a helper past the limit was started"] * ("deny" not in json.dumps(reply(ev("Agent", "none"))))
    (top / CONF).parent.mkdir(parents=True)
    (top / CONF).write_text(json.dumps({"Bash": 2}), encoding="utf-8")
    bad += ["refused under the limit"] * (reply(ev("Bash")) is not None or reply(ev("Bash")) is not None)
    third = reply(ev("Bash"))
    bad += ["third call allowed"] * (not third or "deny" not in json.dumps(third))
    for name in ("Task", "Agent"):                    # an abort.json of before the tool's new name, and one of now
        (top / CONF).write_text(json.dumps({"Bash": 2, name: 1}), encoding="utf-8")
        got = [reply(ev("Agent", name)) for _ in range(2)]
        bad += [f"a limit of 1 under {name} did not stop the second helper"] * (got[0] is not None or "deny" not in json.dumps(got[1]))
    (top / CONF).write_text(json.dumps({"Bash": 2}), encoding="utf-8")
    reply(ev("Bash")), reply(ev("Bash"))
    bad += ["a tool with no entry was touched"] * (reply(ev("Read")) is not None)
    bad += ["limit survived a new session"] * (reply(ev("Bash", "s2")) is not None)
    (top / CONF).write_text(json.dumps({"Task": 1}), encoding="utf-8")
    bad += ["the first helper was refused"] * (reply(ev("Agent", "a")) is not None)
    bad += ["a helper past an old file's Task limit was let through"] * (reply(ev("Agent", "a")) is None)
    (top / CONF).write_text(json.dumps({"Task": 1, "Agent": 2}), encoding="utf-8")
    bad += ["Agent's own limit was not the one used"] * ([bool(reply(ev("Agent", "b"))) for _ in range(3)] != [False, False, True])
    task = lambda n, sid="p": {**ev("Task", sid), "tool_input": {"prompt": "p" * n}}
    (top / CONF).write_text(json.dumps({"probe": {"total": 10000, "share": 20}}), encoding="utf-8")   # cap 2000 tokens
    bad += ["a small Task was refused"] * (reply(task(2000)) is not None)                            # 500 tokens
    bad += ["probe total not kept"] * (not 500 <= kit.load(top, STATE).get("probe", 0) < 520)
    over = reply(task(8000))                                                                          # 2000 more
    bad += ["a Task past the probe cap was allowed"] * (not over or "deny" not in json.dumps(over))
    bad += ["a new session kept the old probe total"] * (reply(task(2000, "p2")) is not None)
    bad += ["the probe cap touched a Read"] * (reply(ev("Read", "p2")) is not None)
    (top / CONF).write_text(json.dumps({"Bash": 2}), encoding="utf-8")
    bad += ["a Task was capped with no probe option"] * (reply(task(80000, "p3")) is not None)
    return kit.report("spend.abort", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
